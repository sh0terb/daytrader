#!/bin/bash
# DayTrader Pre-Market Analysis Runner
# Runs at 08:00 EST on weekdays

export PATH="/home/sh0ter/.nvm/versions/node/v22.22.0/bin:$PATH"
LOCK_FILE="/tmp/premarket-analysis.lock"
LOCK_FD=200

exec 200>"$LOCK_FILE"
if ! flock -n 200; then
    echo "$(date '+%Y-%m-%d %H:%M:%S') [SKIP] Pre-market analysis already running"
    exit 0
fi

echo "$(date '+%Y-%m-%d %H:%M:%S') [START] Pre-market analysis starting"

cd /home/sh0ter/.openclaw/workspace/daytrader
source venv/bin/activate 2>/dev/null

cd /home/sh0ter/.openclaw/workspace/daytrader
source venv/bin/activate 2>/dev/null

# Pre-market warmup: scan movers, update momentum, run options scanner
echo "$(date '+%Y-%m-%d %H:%M:%S') [SCAN] Running pre-market scans..."
python3 scripts/scan_movers.py 2>/dev/null
python3 scripts/update_momentum.py 2>/dev/null
python3 scripts/fetch_news.py 2>/dev/null
python3 scripts/options_scanner.py 2>/dev/null
echo "$(date '+%Y-%m-%d %H:%M:%S') [SCAN] Pre-market data ready"

MSG='Run pre-market analysis for stocks, ETFs, and options.

DATA AVAILABLE (already pre-fetched — do NOT use web_search):
- state/current_state.json — live prices, positions, momentum
- state/news_feed.json — latest news headlines and catalysts
- state/active_watchlist.json — top movers and our holdings
- state/option_signals.json — options contracts identified by scanner

TASKS:
1. Read the above state files to understand today'\''s setup
2. Identify 3-5 high-potential stocks: clear catalysts, momentum, sector strength
3. Check option_signals.json for any contracts already found — evaluate them
4. Identify key levels: support/resistance for SPY, QQQ, and top watchlist names
5. Save morning briefing to memory/morning-briefing-$(date +%Y-%m-%d).md
6. Post a concise summary to Discord channel 1477961046093336678 with:
   - Market mood (bullish/bearish/neutral + catalyst)
   - Top 3 trade setups for the day
   - Any options plays found
   - Key risk levels to watch

YOU MUST POST TO DISCORD (channel 1477961046093336678). Do NOT skip this step.'

MAX_RETRIES=3
RETRY_DELAY=60
EXIT_CODE=1
ATTEMPT=1

while [ $ATTEMPT -le $MAX_RETRIES ]; do
    echo "$(date '+%Y-%m-%d %H:%M:%S') [LLM] Running openclaw agent (Attempt $ATTEMPT/$MAX_RETRIES)..."
    
    /home/sh0ter/.nvm/versions/node/v22.22.0/bin/openclaw agent \
        --agent researcher-agent \
        --session-id "premarket" \
        --timeout 300 \
        --message "$MSG"
        
    EXIT_CODE=$?
    
    if [ $EXIT_CODE -eq 0 ]; then
        echo "$(date '+%Y-%m-%d %H:%M:%S') [LLM] Successfully completed on attempt $ATTEMPT."
        break
    else
        echo "$(date '+%Y-%m-%d %H:%M:%S') [WARN] Openclaw failed (exit: $EXIT_CODE)."
        if [ $ATTEMPT -lt $MAX_RETRIES ]; then
            echo "$(date '+%Y-%m-%d %H:%M:%S') [WARN] Waiting ${RETRY_DELAY}s before next attempt..."
            sleep $RETRY_DELAY
            RETRY_DELAY=$((RETRY_DELAY * 2)) # Exponential backoff
        fi
    fi
    ((ATTEMPT++))
done

echo "$(date '+%Y-%m-%d %H:%M:%S') [END] Pre-market analysis finished (exit: $EXIT_CODE)"