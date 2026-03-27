#!/bin/bash
# DayTrader Executor - Direct Alpaca API Execution
# Runs every 3 minutes to check and execute signals

export PATH="/home/sh0ter/.nvm/versions/node/v22.22.0/bin:$PATH"
LOCK_FILE="/tmp/signal-executor.lock"
LOCK_FD=200

# Prevent concurrent runs
exec 200>"$LOCK_FILE"
if ! flock -n 200; then
    echo "$(date '+%Y-%m-%d %H:%M:%S') [SKIP] Signal executor already running"
    exit 0
fi

cd /home/sh0ter/.openclaw/workspace/daytrader
source venv/bin/activate

echo "$(date '+%Y-%m-%d %H:%M:%S') [START] Signal executor checking for pending signals"

echo "$(date '+%Y-%m-%d %H:%M:%S') [MERGE] Merging signals from state files"
python3 scripts/merge_signals.py 2>&1 | while read -r line; do
    echo "$(date '+%Y-%m-%d %H:%M:%S') [MERGE] $line"
done

# Run signal executor in one-shot mode
python3 scripts/signal_executor.py --execute 2>&1 | while read -r line; do
    echo "$(date '+%Y-%m-%d %H:%M:%S') $line"
done

EXIT_CODE=$?
echo "$(date '+%Y-%m-%d %H:%M:%S') [END] Signal executor finished (exit: $EXIT_CODE)"