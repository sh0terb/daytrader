#!/bin/bash
# Market Monitor Script - Runs continuously
# Sends alerts to Discord via webhook or file output

LOG_FILE="/tmp/market_monitor.log"
STATE_FILE="/tmp/market_state.json"

log() {
    echo "[$(date '+%Y-%m-%d %H:%M:%S')] $1" >> "$LOG_FILE"
}

# Initialize state
echo '{"initialized": true, "timestamp": "'$(date -Iseconds)'"}' > "$STATE_FILE"

log "Market monitor started"

# Main monitoring loop
while true; do
    TIMESTAMP=$(date '+%Y-%m-%d %H:%M:%S')
    
    # Fetch market data
    SP500=$(curl -s "https://query1.finance.yahoo.com/v8/finance/chart/%5EGSPC?interval=1d&range=1d" 2>/dev/null)
    NASDAQ=$(curl -s "https://query1.finance.yahoo.com/v8/finance/chart/%5EIXIC?interval=1d&range=1d" 2>/dev/null)
    BTC=$(curl -s "https://query1.finance.yahoo.com/v8/finance/chart/BTC-USD?interval=1d&range=1d" 2>/dev/null)
    ETH=$(curl -s "https://query1.finance.yahoo.com/v8/finance/chart/ETH-USD?interval=1d&range=1d" 2>/dev/null)
    
    # Extract prices
    SP500_PRICE=$(echo "$SP500" | jq -r '.chart.result[0].meta.regularMarketPrice // "N/A"' 2>/dev/null)
    SP500_PREV=$(echo "$SP500" | jq -r '.chart.result[0].meta.previousClose // "N/A"' 2>/dev/null)
    
    NASDAQ_PRICE=$(echo "$NASDAQ" | jq -r '.chart.result[0].meta.regularMarketPrice // "N/A"' 2>/dev/null)
    NASDAQ_PREV=$(echo "$NASDAQ" | jq -r '.chart.result[0].meta.previousClose // "N/A"' 2>/dev/null)
    
    BTC_PRICE=$(echo "$BTC" | jq -r '.chart.result[0].meta.regularMarketPrice // "N/A"' 2>/dev/null)
    BTC_PREV=$(echo "$BTC" | jq -r '.chart.result[0].meta.previousClose // "N/A"' 2>/dev/null)
    
    ETH_PRICE=$(echo "$ETH" | jq -r '.chart.result[0].meta.regularMarketPrice // "N/A"' 2>/dev/null)
    ETH_PREV=$(echo "$ETH" | jq -r '.chart.result[0].meta.previousClose // "N/A"' 2>/dev/null)
    
    # Calculate changes
    if [[ "$SP500_PRICE" != "N/A" && "$SP500_PREV" != "N/A" ]]; then
        SP500_CHANGE=$(echo "scale=2; ($SP500_PRICE - $SP500_PREV) / $SP500_PREV * 100" | bc 2>/dev/null)
    else
        SP500_CHANGE="N/A"
    fi
    
    if [[ "$NASDAQ_PRICE" != "N/A" && "$NASDAQ_PREV" != "N/A" ]]; then
        NASDAQ_CHANGE=$(echo "scale=2; ($NASDAQ_PRICE - $NASDAQ_PREV) / $NASDAQ_PREV * 100" | bc 2>/dev/null)
    else
        NASDAQ_CHANGE="N/A"
    fi
    
    if [[ "$BTC_PRICE" != "N/A" && "$BTC_PREV" != "N/A" ]]; then
        BTC_CHANGE=$(echo "scale=2; ($BTC_PRICE - $BTC_PREV) / $BTC_PREV * 100" | bc 2>/dev/null)
    else
        BTC_CHANGE="N/A"
    fi
    
    if [[ "$ETH_PRICE" != "N/A" && "$ETH_PREV" != "N/A" ]]; then
        ETH_CHANGE=$(echo "scale=2; ($ETH_PRICE - $ETH_PREV) / $ETH_PREV * 100" | bc 2>/dev/null)
    else
        ETH_CHANGE="N/A"
    fi
    
    # Build state JSON
    STATE=$(cat <<EOF
{
  "timestamp": "$TIMESTAMP",
  "markets": {
    "sp500": {"price": $SP500_PRICE, "change_pct": $SP500_CHANGE},
    "nasdaq": {"price": $NASDAQ_PRICE, "change_pct": $NASDAQ_CHANGE},
    "btc": {"price": $BTC_PRICE, "change_pct": $BTC_CHANGE},
    "eth": {"price": $ETH_PRICE, "change_pct": $ETH_CHANGE}
  }
}
EOF
)
    
    echo "$STATE" > "$STATE_FILE"
    
    log "Updated: S&P500=$SP500_PRICE ($SP500_CHANGE%), NASDAQ=$NASDAQ_PRICE ($NASDAQ_CHANGE%), BTC=$BTC_PRICE ($BTC_CHANGE%), ETH=$ETH_PRICE ($ETH_CHANGE%)"
    
    # Check for alerts (>2% movement)
    ALERT_MSG=""
    if [[ "$SP500_CHANGE" != "N/A" ]]; then
        SP500_ABS=$(echo "$SP500_CHANGE" | sed 's/-//')
        if (( $(echo "$SP500_ABS > 2" | bc -l) )); then
            ALERT_MSG="${ALERT_MSG}⚠️ S&P500 moved $SP500_CHANGE%\n"
        fi
    fi
    
    if [[ "$BTC_CHANGE" != "N/A" ]]; then
        BTC_ABS=$(echo "$BTC_CHANGE" | sed 's/-//')
        if (( $(echo "$BTC_ABS > 3" | bc -l) )); then
            ALERT_MSG="${ALERT_MSG}⚠️ BTC moved $BTC_CHANGE%\n"
        fi
    fi
    
    if [[ -n "$ALERT_MSG" ]]; then
        echo -e "$ALERT_MSG" > /tmp/market_alert.txt
        log "Alert detected!"
    fi
    
    # Wait before next check
    sleep 300  # 5 minutes
done