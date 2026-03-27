#!/bin/bash
# DayTrader Skill - Alpaca Trading Operations
# Usage: daytrader <command> [args]

set -e

# Configuration
ALPACA_KEY="${ALPACA_API_KEY:-PKGS2355H2R7GJTFFKD2H6UCR5}"
ALPACA_SECRET="${ALPACA_SECRET_KEY:-FjyBhQvsJU7zzga2x8bEEKpjACpwqMT1oah6czs5kLjL}"
ALPACA_URL="${ALPACA_BASE_URL:-https://paper-api.alpaca.markets}"
DATA_URL="https://data.alpaca.markets"

# State directory
STATE_DIR="${STATE_DIR:-$HOME/.openclaw/workspace/daytrader/state}"
mkdir -p "$STATE_DIR"

# Discord channel for notifications
DISCORD_CHANNEL="${DISCORD_CHANNEL:-1477961046093336678}"

# Circuit breaker thresholds (percentages of starting equity)
STARTING_EQUITY="${STARTING_EQUITY:-100}"
CB_YELLOW=5    # 5% loss = $95
CB_RED=10      # 10% loss = $90
CB_STOP=15     # 15% loss = $85

#######################################
# API Helpers
#######################################

alpaca_get() {
    curl -s -X GET "${ALPACA_URL}/v2/$1" \
        -H "APCA-API-KEY-ID: ${ALPACA_KEY}" \
        -H "APCA-API-SECRET-KEY: ${ALPACA_SECRET}"
}

alpaca_post() {
    curl -s -X POST "${ALPACA_URL}/v2/$1" \
        -H "APCA-API-KEY-ID: ${ALPACA_KEY}" \
        -H "APCA-API-SECRET-KEY: ${ALPACA_SECRET}" \
        -H "Content-Type: application/json" \
        -d "$2"
}

alpaca_delete() {
    curl -s -X DELETE "${ALPACA_URL}/v2/$1" \
        -H "APCA-API-KEY-ID: ${ALPACA_KEY}" \
        -H "APCA-API-SECRET-KEY: ${ALPACA_SECRET}"
}

data_get() {
    curl -s -X GET "${DATA_URL}/$1" \
        -H "APCA-API-KEY-ID: ${ALPACA_KEY}" \
        -H "APCA-API-SECRET-KEY: ${ALPACA_SECRET}"
}

#######################################
# Commands
#######################################

cmd_status() {
    echo "📊 Fetching account status..."
    local account=$(alpaca_get "account")
    local positions=$(alpaca_get "positions")
    local clock=$(alpaca_get "clock")
    
    local equity=$(echo "$account" | jq -r '.equity')
    local cash=$(echo "$account" | jq -r '.cash')
    local buying_power=$(echo "$account" | jq -r '.buying_power')
    local pattern_day_trader=$(echo "$account" | jq -r '.pattern_day_trader')
    
    # Calculate circuit breaker tier
    local tier="GREEN"
    local loss_pct=$(echo "scale=2; (($STARTING_EQUITY - $equity) / $STARTING_EQUITY) * 100" | bc)
    local loss_abs=$(echo "$loss_pct" | sed 's/-//')
    
    if (( $(echo "$loss_abs >= $CB_STOP" | bc -l) )); then
        tier="STOP"
    elif (( $(echo "$loss_abs >= $CB_RED" | bc -l) )); then
        tier="RED"
    elif (( $(echo "$loss_abs >= $CB_YELLOW" | bc -l) )); then
        tier="YELLOW"
    fi
    
    local is_open=$(echo "$clock" | jq -r '.is_open')
    local market_status="CLOSED"
    [ "$is_open" = "true" ] && market_status="OPEN"
    
    # Build JSON output
    jq -n \
        --argjson account "$(echo "$account" | jq '{equity, cash, buying_power, pattern_day_trader}')" \
        --argjson positions "$(echo "$positions" | jq '[.[] | {symbol, qty, market_value, unrealized_pl, unrealized_plpc}]')" \
        --argjson circuit_breaker "{\"tier\": \"$tier\", \"loss_pct\": $loss_pct, \"can_trade\": $( [ "$tier" = "GREEN" ] && echo 'true' || echo 'false' )}" \
        --argjson market "{\"stocks\": \"$market_status\", \"crypto\": \"OPEN\"}" \
        --arg timestamp "$(date -u +%Y-%m-%dT%H:%M:%SZ)" \
        '{timestamp: $timestamp, account: $account, positions: $positions, circuit_breaker: $circuit_breaker, market: $market}'
    
    # Save to state file
    echo "$output" > "$STATE_DIR/current_state.json"
}

cmd_positions() {
    echo "📈 Open Positions:"
    alpaca_get "positions" | jq -r '.[] | "\(.symbol) | \(.qty) @ \(.avg_entry_price) | \(.market_value) | PnL: \(.unrealized_pl) (\(.unrealized_plpc)%)"' | column -t -s "|"
}

cmd_orders() {
    echo "📋 Open Orders:"
    alpaca_get "orders?status=open" | jq -r '.[] | "\(.id[:8]) | \(.symbol) | \(.side) | \(.qty) @ $$(.limit_price // .type)"' 2>/dev/null || echo "No open orders"
}

cmd_clock() {
    local clock=$(alpaca_get "clock")
    local is_open=$(echo "$clock" | jq -r '.is_open')
    local next_open=$(echo "$clock" | jq -r '.next_open')
    local next_close=$(echo "$clock" | jq -r '.next_close')
    
    echo "🕐 Market Clock:"
    echo "  Status: $([ "$is_open" = "true" ] && echo "🟢 OPEN" || echo "🔴 CLOSED")"
    echo "  Next Open: $next_open"
    echo "  Next Close: $next_close"
}

cmd_buy() {
    local symbol="$1"
    local amount="$2"
    local limit="$3"
    
    # Normalize symbol (remove / for crypto)
    local api_symbol="${symbol//\//}"
    
    # Determine if crypto (for time_in_force)
    local is_crypto=false
    [[ "$symbol" == *"/"* || "$symbol" == *"USD" || "$symbol" == *"USDT" ]] && is_crypto=true
    
    local tif="day"
    [ "$is_crypto" = true ] && tif="gtc"
    
    # Build order
    local order_json
    if [ -n "$limit" ]; then
        order_json="{\"symbol\":\"$api_symbol\",\"notional\":\"$amount\",\"side\":\"buy\",\"type\":\"limit\",\"limit_price\":\"$limit\",\"time_in_force\":\"$tif\"}"
    else
        order_json="{\"symbol\":\"$api_symbol\",\"notional\":\"$amount\",\"side\":\"buy\",\"type\":\"market\",\"time_in_force\":\"$tif\"}"
    fi
    
    echo "📤 Placing buy order: $symbol $${amount}$([ -n "$limit" ] && echo " @ $$limit")"
    
    local result=$(alpaca_post "orders" "$order_json")
    
    if echo "$result" | jq -e '.id' > /dev/null 2>&1; then
        echo "✅ Order placed successfully"
        echo "$result" | jq '{id: .id, symbol: .symbol, qty: .qty, type: .type, status: .status, created_at: .created_at}'
    else
        echo "❌ Order failed: $(echo "$result" | jq -r '.message // .')"
    fi
}

cmd_sell() {
    local symbol="$1"
    local amount="$2"
    
    # Normalize symbol
    local api_symbol="${symbol//\//}"
    
    # Check for --all flag
    if [ "$amount" = "--all" ] || [ "$amount" = "all" ]; then
        echo "📤 Closing entire position: $symbol"
        local result=$(alpaca_delete "positions/$api_symbol")
        
        if echo "$result" | jq -e '.id' > /dev/null 2>&1; then
            echo "✅ Position closed"
            echo "$result" | jq '{symbol: .symbol, qty: .qty, avg_price: .avg_entry_price}'
        else
            echo "❌ Close failed: $(echo "$result" | jq -r '.message // .')"
        fi
        return
    fi
    
    # Check for percentage
    if [[ "$amount" == *"%"* ]]; then
        local pct="${amount//\%/}"
        local pos=$(alpaca_get "positions/$api_symbol")
        local qty=$(echo "$pos" | jq -r '.qty')
        local sell_qty=$(echo "scale=8; $qty * $pct / 100" | bc)
        amount="$sell_qty"
    fi
    
    # Determine time in force
    local is_crypto=false
    [[ "$symbol" == *"/"* || "$symbol" == *"USD" || "$symbol" == *"USDT" ]] && is_crypto=true
    local tif="day"
    [ "$is_crypto" = true ] && tif="gtc"
    
    local limit="$3"
    local order_json
    
    if [ -n "$limit" ]; then
        order_json="{\"symbol\":\"$api_symbol\",\"qty\":\"$amount\",\"side\":\"sell\",\"type\":\"limit\",\"limit_price\":\"$limit\",\"time_in_force\":\"$tif\"}"
    else
        order_json="{\"symbol\":\"$api_symbol\",\"qty\":\"$amount\",\"side\":\"sell\",\"type\":\"market\",\"time_in_force\":\"$tif\"}"
    fi
    
    echo "📤 Placing sell order: $symbol $amount$([ -n "$limit" ] && echo " @ $$limit")"
    
    local result=$(alpaca_post "orders" "$order_json")
    
    if echo "$result" | jq -e '.id' > /dev/null 2>&1; then
        echo "✅ Order placed successfully"
        echo "$result" | jq '{id: .id, symbol: .symbol, qty: .qty, status: .status}'
    else
        echo "❌ Order failed: $(echo "$result" | jq -r '.message // .')"
    fi
}

cmd_cancel() {
    local order_id="$1"
    
    if [ -z "$order_id" ] || [ "$order_id" = "--all" ]; then
        echo "🗑️ Cancelling all open orders..."
        alpaca_delete "orders"
        echo "✅ All orders cancelled"
    else
        echo "🗑️ Cancelling order $order_id..."
        alpaca_delete "orders/$order_id"
        echo "✅ Order cancelled"
    fi
}

cmd_quote() {
    local symbol="$1"
    
    # Determine if crypto
    local is_crypto=false
    [[ "$symbol" == *"/"* || "$symbol" == *"USD" || "$symbol" == *"USDT" || "$symbol" == "BTC"* || "$symbol" == "ETH"* || "$symbol" == "SOL"* || "$symbol" == "DOGE"* ]] && is_crypto=true

    if [ "$is_crypto" = true ]; then
        # Normalize for Crypto Data API (expects symbol like BTC/USD)
        local api_symbol="$symbol"
        [[ "$symbol" != *"/"* ]] && [[ "$symbol" == *"USD" ]] && api_symbol="${symbol%USD}/USD"
        
        echo "💰 Crypto Quote for $api_symbol:"
        # Crypto API uses v1beta3 and different params
        data_get "v1beta3/crypto/us/latest/quotes?symbols=$api_symbol" | \
            jq --arg sym "$api_symbol" '.quotes[$sym] | {bid: .bp, ask: .ap, bid_size: .bs, ask_size: .as, timestamp: .t}'
    else
        symbol="${symbol//\//}"
        echo "💰 Stock Quote for $symbol:"
        data_get "v2/stocks/$symbol/quotes/latest" | \
            jq '.quote | {bid: .bp, ask: .ap, bid_size: .bs, ask_size: .as, timestamp: .t}'
    fi
}

cmd_chain() {
    local underlying="$1"
    
    echo "📊 Options chain for $underlying:"
    alpaca_get "options/contracts?underlying_symbols=$underlying&limit=20" | \
        jq '.option_contracts[] | {symbol, strike_price, expiration_date, type, tradable}' | \
        head -60
}

cmd_search() {
    local query="$1"
    
    echo "🔍 Searching for: $query"
    alpaca_get "assets?status=active" | jq --arg q "$query" '.[] | select(.name | test($q; "i") or .symbol | test($q; "i")) | {symbol, name, class, tradable}' | head -20
}

cmd_circuit() {
    local account=$(alpaca_get "account")
    local equity=$(echo "$account" | jq -r '.equity')
    
    echo "⚡ Circuit Breaker Status:"
    echo "  Starting Equity: \$$STARTING_EQUITY"
    echo "  Current Equity: \$$equity"
    echo "  PnL: $(echo "scale=2; $equity - $STARTING_EQUITY" | bc)"
    
    local loss_pct=$(echo "scale=2; (($STARTING_EQUITY - $equity) / $STARTING_EQUITY) * 100" | bc)
    local loss_abs=$(echo "$loss_pct" | sed 's/-//')
    
    echo "  Loss %: $loss_abs%"
    echo ""
    
    if (( $(echo "$loss_abs >= $CB_STOP" | bc -l) )); then
        echo "  🛑 TIER: STOP - Trading halted, manual reset required"
    elif (( $(echo "$loss_abs >= $CB_RED" | bc -l) )); then
        echo "  🔴 TIER: RED - 2 hour halt, safe entries only"
    elif (( $(echo "$loss_abs >= $CB_YELLOW" | bc -l) )); then
        echo "  🟡 TIER: YELLOW - 50% position sizes, 80% confidence minimum"
    else
        echo "  🟢 TIER: GREEN - Normal trading"
    fi
}

cmd_sync() {
    echo "🔄 Syncing state..."
    cmd_status > /dev/null
    echo "✅ State synced to $STATE_DIR/current_state.json"
}

#######################################
# Main
#######################################

command="$1"
shift || true

case "$command" in
    status|positions|orders|clock|circuit|sync)
        "cmd_$command" "$@"
        ;;
    buy)
        cmd_buy "$@"
        ;;
    sell)
        cmd_sell "$@"
        ;;
    cancel)
        cmd_cancel "$@"
        ;;
    quote)
        cmd_quote "$@"
        ;;
    chain)
        cmd_chain "$@"
        ;;
    search)
        cmd_search "$@"
        ;;
    *)
        echo "DayTrader Skill - Alpaca Trading Operations"
        echo ""
        echo "Commands:"
        echo "  status    - Account status and positions"
        echo "  positions - List open positions"
        echo "  orders    - List open orders"
        echo "  clock     - Market status"
        echo "  circuit   - Circuit breaker status"
        echo ""
        echo "  buy <symbol> <amount> [--limit <price>]  - Buy"
        echo "  sell <symbol> <amount|--all> [--limit]    - Sell"
        echo "  cancel [<order_id>|--all]                 - Cancel orders"
        echo ""
        echo "  quote <symbol>  - Get price quote"
        echo "  chain <underlying> - Options chain"
        echo "  search <query>  - Search assets"
        echo "  sync            - Sync state files"
        ;;
esac