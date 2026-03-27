#!/bin/bash
# DayTrader State Sync - Fetch live positions from Alpaca
# Run this before agents to ensure state is current

cd /home/sh0ter/.openclaw/workspace/daytrader

# Load API credentials
API_KEY=$(grep "^ALPACA_API_KEY=" .env | cut -d= -f2)
API_SECRET=$(grep "^ALPACA_SECRET_KEY=" .env | cut -d= -f2)

# Fetch account and positions
ACCOUNT=$(curl -s "https://paper-api.alpaca.markets/v2/account" \
  -H "APCA-API-KEY-ID: $API_KEY" \
  -H "APCA-API-SECRET-KEY: $API_SECRET")

POSITIONS=$(curl -s "https://paper-api.alpaca.markets/v2/positions" \
  -H "APCA-API-KEY-ID: $API_KEY" \
  -H "APCA-API-SECRET-KEY: $API_SECRET")

CURRENT_TIME=$(date -u +"%Y-%m-%dT%H:%M:%SZ")
EQUITY=$(echo "$ACCOUNT" | jq -r '.equity')
CASH=$(echo "$ACCOUNT" | jq -r '.cash')
POS_COUNT=$(echo "$POSITIONS" | jq 'length')
POS_SYMBOLS=$(echo "$POSITIONS" | jq -r '.[].symbol' | tr '\n' ' ')

# Build state file using jq with positions passed as raw string
jq -n \
  --arg time "$CURRENT_TIME" \
  --arg equity "$EQUITY" \
  --arg cash "$CASH" \
  --rawfile positions <(echo "$POSITIONS") \
  '($positions | fromjson) as $pos |
  {
    timestamp: $time,
    last_heartbeat: $time,
    source: "alpaca_paper_api",
    account: {
      equity: ($equity | tonumber),
      cash: ($cash | tonumber),
      buying_power: ($cash | tonumber)
    },
    positions: (
      reduce $pos[] as $p ({}; . + {($p.symbol): {
        symbol: $p.symbol,
        quantity: ($p.qty | tonumber),
        entry_price: ($p.avg_entry_price | tonumber),
        current_price: ($p.current_price | tonumber),
        market_value: ($p.market_value | tonumber),
        unrealized_pnl: ($p.unrealized_pl | tonumber),
        unrealized_pnl_pct: (($p.unrealized_plpc | tonumber * 100 * 100 | round) / 100)
      }})
    ),
    prices: {},
    price_changes_24h: {},
    circuit_breaker: {tier: "green", current_equity: ($equity | tonumber), can_trade: true},
    market_status: {status: "CLOSED"}
  }' > state/current_state.json

echo "$(date '+%Y-%m-%d %H:%M:%S') [SYNC] State updated: Equity=$EQUITY, Positions=$POS_COUNT ($POS_SYMBOLS)"