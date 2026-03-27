#!/bin/bash
# DayTrader Stock Signal Generation Runner
# Runs every 5 minutes during market hours (09:30-16:00 EST)
# Includes retry logic with exponential backoff for API rate limits

export PATH="/home/sh0ter/.nvm/versions/node/v22.22.0/bin:$PATH"
LOCK_FILE="/tmp/stock-signals.lock"
LOCK_FD=200
LOG_FILE="/home/sh0ter/.openclaw/workspace/daytrader/logs/stock-signals.log"
MAX_RETRIES=3
RETRY_DELAY=10  # Initial delay in seconds

# Logging function with timestamp
log() {
    echo "$(date '+%Y-%m-%d %H:%M:%S') $1" >> "$LOG_FILE"
}

# Check if market is open (09:30-16:00 EST on weekdays)
HOUR=$(date +%H)
DOW=$(date +%u)  # 1=Monday, 7=Sunday

if [ "$DOW" -gt 5 ]; then
    log "[SKIP] Weekend - no market hours"
    exit 0
fi

if [ "$HOUR" -lt 9 ] || [ "$HOUR" -ge 16 ]; then
    log "[SKIP] Outside market hours"
    exit 0
fi

if [ "$HOUR" -eq 9 ]; then
    MIN=$(date +%M)
    if [ "$MIN" -lt 30 ]; then
        log "[SKIP] Pre-market (before 09:30)"
        exit 0
    fi
fi

exec 200>"$LOCK_FILE"
if ! flock -n 200; then
    log "[SKIP] Stock signals already running"
    exit 0
fi

log "[START] Stock signal generation starting"

cd /home/sh0ter/.openclaw/workspace/daytrader
source venv/bin/activate 2>/dev/null

# Check if morning briefing watchlist exists
TODAY=$(date +%Y-%m-%d)
WATCHLIST_FILE="memory/morning-briefing-${TODAY}.md"

if [ ! -f "$WATCHLIST_FILE" ]; then
    log "[WARN] No watchlist found for today - using default symbols"
    MSG='Read state/current_state.json and state/quant_signals.json. You are in AGGRESSIVE MODE because equity is near baseline.

TASK: Generate NEW ENTRY SIGNALS for stocks/ETFs during market hours.

PORTFOLIO STATE:
- Cash Available: approximately $83.90 (83% available for new positions)
- Current positions: Crypto only (BTC, ETH, SOL)
- Stock allocation: 0% - ROOM FOR NEW POSITIONS

SYMBOLS TO ANALYZE (defaults):
- Major ETFs: SPY, QQQ, IWM
- Tech: AAPL, TSLA, NVDA, MSFT
- Check for pre-market movers using web_search

FOR EACH SYMBOL:
1. Get current price using web_search
2. Check for momentum (15m or 1h moves greater than 0.5%)
3. Identify support/resistance levels
4. Calculate entry, stop-loss, take-profit
5. Generate signal if confidence is 70% or higher

SIGNAL REQUIREMENTS:
- Minimum confidence: 70% (aggressive mode)
- Position size: 5% of equity (can do 2-3 positions)
- New signals MUST have status: NEW (not position management)
- Direction: LONG or SHORT (short via inverse ETFs BITI/REKT for cash accounts)

IMPORTANT: Write signals to state/stock_signals.json (NOT quant_signals.json). Use this format:
{
  "timestamp": "CURRENT_TIME",
  "signals": [
    {
      "signal_id": "SIG-SYMBOL-TIMESTAMP",
      "instrument": "SYMBOL",
      "direction": "LONG or SHORT",
      "confidence": 70-95,
      "status": "NEW",
      "entry_price": ENTRY,
      "stop_loss": SL,
      "take_profit": TP,
      "confluence_factors": ["factor1", "factor2", "factor3"],
      "notes": "Analysis notes"
    }
  ],
  "last_generation": "CURRENT_TIME",
  "source": "stock_signals_agent"
}

POST TO DISCORD channel stocks-agent:
- Each stock analyzed
- Signals generated (if any)
- If no signals: explain what conditions were not met
- You MUST POST - do not skip this step.'
else
    log "[INFO] Using watchlist from $WATCHLIST_FILE"
    MSG='Read state/current_state.json and state/quant_signals.json. Check memory/morning-briefing-'"$(date +%Y-%m-%d)"'.md for watchlist.

TASK: Generate NEW ENTRY SIGNALS for stocks/ETFs on the watchlist.

PORTFOLIO STATE:
- Cash Available: approximately $83.90 (83% available for new positions)
- Current positions: Crypto only (BTC, ETH, SOL)
- Stock allocation: 0% - ROOM FOR NEW POSITIONS

FOR EACH WATCHLIST TICKER:
1. Use web_search to get current price and pre-market movement
2. Check for momentum (15m or 1h moves greater than 0.5%)
3. Analyze technical indicators (RSI, MACD, support/resistance)
4. Generate LONG or SHORT signal if confidence is 70% or higher

For SHORT signals in cash accounts: Use inverse ETFs (BITI for Bitcoin, REKT for broad crypto).

SIGNAL FORMAT:
{
  "timestamp": "CURRENT_TIME",
  "signals": [
    {
      "signal_id": "SIG-SYMBOL-TIMESTAMP",
      "instrument": "SYMBOL",
      "direction": "LONG or SHORT",
      "confidence": 70-95,
      "status": "NEW",
      "entry_price": ENTRY,
      "stop_loss": SL,
      "take_profit": TP1,
      "confluence_factors": ["factor1", "factor2", "factor3"],
      "notes": "Analysis notes"
    }
  ],
  "last_generation": "CURRENT_TIME",
  "source": "stock_signals_agent"
}

POST TO DISCORD channel stocks-agent with actionable signals.'
fi

# Retry loop with exponential backoff
RETRY_COUNT=0
CURRENT_DELAY=$RETRY_DELAY

while [ $RETRY_COUNT -lt $MAX_RETRIES ]; do
    log "[ATTEMPT $((RETRY_COUNT + 1))/$MAX_RETRIES] Running stock signal agent..."
    
    /home/sh0ter/.nvm/versions/node/v22.22.0/bin/openclaw agent \
        --agent quant-agent \
        --session-id "stock-signals" \
        --timeout 180 \
        --message "$MSG"
    
    EXIT_CODE=$?
    
    if [ $EXIT_CODE -eq 0 ]; then
        log "[SUCCESS] Stock signal generation completed successfully"
        exit 0
    fi
    
    # Check for rate limit indicators in the log
    if grep -q -i "rate limit\|too many requests\|429\|rate.exceeded\|quota" "$LOG_FILE" 2>/dev/null; then
        log "[RATE LIMIT] Detected API rate limit, applying exponential backoff"
        CURRENT_DELAY=$((CURRENT_DELAY * 2))  # Double the delay
        log "[BACKOFF] Waiting ${CURRENT_DELAY} seconds before retry..."
        sleep $CURRENT_DELAY
    elif grep -q -i "session file locked\|timeout\|gateway" "$LOG_FILE" 2>/dev/null; then
        log "[GATEWAY] Gateway/session issue detected, waiting ${CURRENT_DELAY} seconds..."
        sleep $CURRENT_DELAY
    else
        # Non-rate-limit error, still retry but with shorter delay
        log "[ERROR] Agent failed with exit code $EXIT_CODE"
        sleep 5
    fi
    
    RETRY_COUNT=$((RETRY_COUNT + 1))
done

log "[FAILED] Stock signal generation failed after $MAX_RETRIES attempts"
exit 1