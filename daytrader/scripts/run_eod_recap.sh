#!/bin/bash
# DayTrader End-of-Day Recap Runner
# Runs at 16:05 EST on weekdays (after market close)

export PATH="/home/sh0ter/.nvm/versions/node/v22.22.0/bin:$PATH"
LOCK_FILE="/tmp/eod-recap.lock"
LOCK_FD=200

exec 200>"$LOCK_FILE"
if ! flock -n 200; then
    echo "$(date '+%Y-%m-%d %H:%M:%S') [SKIP] End-of-day recap already running"
    exit 0
fi

echo "$(date '+%Y-%m-%d %H:%M:%S') [START] End-of-day recap starting"

cd /home/sh0ter/.openclaw/workspace/daytrader
source venv/bin/activate 2>/dev/null

MSG='Generate the end-of-day trading recap for today.

1. Read the current state from state/current_state.json
2. Get all trades executed today from the trades database
3. Calculate daily P&L:
   - Realized P&L from closed positions
   - Unrealized P&L from open positions
   - Total portfolio change
4. Summarize:
   - Number of trades
   - Win/loss ratio
   - Best trade
   - Worst trade
   - Current positions
   - Circuit breaker status
5. Compare to daily targets (5% profit target, 5% loss limit)
6. Generate lessons learned and recommendations for tomorrow
7. Save recap to memory/eod-recap-$(date +%Y-%m-%d).md
8. Post the recap to Discord channel stocks-agent.

YOU MUST POST TO DISCORD. Do NOT skip this step.'

/home/sh0ter/.nvm/versions/node/v22.22.0/bin/openclaw agent \
    --agent researcher-agent \
    --session-id "eod-recap-$(date +%Y%m%d)" \
    --timeout 300 \
    --message "$MSG"

EXIT_CODE=$?
echo "$(date '+%Y-%m-%d %H:%M:%S') [END] End-of-day recap finished (exit: $EXIT_CODE)"