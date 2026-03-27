#!/bin/bash
# DayTrader Executor Agent - Persistent Session Runner

export PATH="/home/sh0ter/.nvm/versions/node/v22.22.0/bin:$PATH"
SESSION_ID="main"
LOCK_FILE="/tmp/executor-agent.lock"
LOCK_FD=200

exec 200>"$LOCK_FILE"
if ! flock -n 200; then
    echo "$(date '+%Y-%m-%d %H:%M:%S') [SKIP] Executor already running"
    exit 0
fi

echo "$(date '+%Y-%m-%d %H:%M:%S') [START] Executor agent starting"

cd /home/sh0ter/.openclaw/workspace/daytrader
source venv/bin/activate 2>/dev/null

# Merge signals before executor runs
scripts/merge_signals.sh 2>/dev/null

/home/sh0ter/.nvm/versions/node/v22.22.0/bin/openclaw agent \
    --agent executor-agent \
    --session-id "$SESSION_ID" \
    --timeout 180 \
    --message 'Read state/current_state.json and state/quant_signals.json. 

CRITICAL: Check ALL signals in quant_signals.json:
- Look for signals with status "NEW" 
- Check both crypto_signals and stock_signals arrays
- Each signal has: instrument, direction, confidence, entry_price, stop_loss, take_profit

Signal Execution Rules:
1. If confidence >= 70% AND circuit breaker is GREEN: EXECUTE
2. If signal is LONG in bullish market: EXECUTE
3. If signal is SHORT in bearish market: EXECUTE (using inverse ETF for cash accounts)
4. If market closed: Queue signals for next market open

For NEW signals (status="NEW"):
- Calculate position size (max 10% equity per trade)
- Submit market order
- Set stop-loss and take-profit orders
- Update signal status to EXECUTED

For existing positions:
- Monitor stop-loss and take-profit levels
- Execute partial profit-taking at +1.5% and +3%
- Close positions at 15:45 EST (stocks) or monitor overnight (crypto)

Post to Discord channel 1477961046093336678 with:
- Position status (P&L for each position)
- Signals executed (if any)
- Circuit breaker status
- Market status

YOU MUST POST TO DISCORD. Do NOT skip this step.'

EXIT_CODE=$?
echo "$(date '+%Y-%m-%d %H:%M:%S') [END] Executor agent finished (exit: $EXIT_CODE)"