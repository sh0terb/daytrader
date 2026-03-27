#!/bin/bash
# DayTrader Quant Agent - Persistent Session Runner
# Fixed version with session recovery and proper Discord formatting

export PATH="/home/sh0ter/.nvm/versions/node/v22.22.0/bin:$PATH"
SESSION_ID="main"
LOCK_FILE="/tmp/quant-agent.lock"
LOCK_FD=200

# Use flock for atomic locking with stale lock detection
exec 200>"$LOCK_FILE"
if ! flock -n 200; then
    # Check if process is actually running
    PID=$(cat "$LOCK_FILE" 2>/dev/null)
    if [ -n "$PID" ] && ! kill -0 "$PID" 2>/dev/null; then
        echo "$(date '+%Y-%m-%d %H:%M:%S') [WARN] Stale lock, removing..."
        rm -f "$LOCK_FILE"
        exec 200>"$LOCK_FILE"
    else
        echo "$(date '+%Y-%m-%d %H:%M:%S') [SKIP] Quant already running"
        exit 0
    fi
fi

# Write PID to lock file
echo $$ > "$LOCK_FILE"

# Check session file size - reset if corrupted (>5MB)
SESSION_FILE="$HOME/.openclaw/agents/quant-agent/sessions/${SESSION_ID}.jsonl"
if [ -f "$SESSION_FILE" ]; then
    SIZE=$(du -m "$SESSION_FILE" 2>/dev/null | cut -f1)
    if [ "$SIZE" -gt 5 ]; then
        echo "$(date '+%Y-%m-%d %H:%M:%S') [WARN] Session corrupted (${SIZE}MB), resetting..."
        ARCHIVE_DIR="$HOME/.openclaw/agents/quant-agent/sessions/archive-$(date +%Y%m%d-%H%M%S)"
        mkdir -p "$ARCHIVE_DIR"
        mv "$SESSION_FILE" "$ARCHIVE_DIR/" 2>/dev/null
        rm -f "$HOME/.openclaw/agents/quant-agent/sessions/*.lock"
        echo '{"sessions":{}}' > "$HOME/.openclaw/agents/quant-agent/sessions/sessions.json"
    fi
fi

# Clean stale OpenClaw session locks before invoking agent
SESSION_LOCK="$HOME/.openclaw/agents/quant-agent/sessions/${SESSION_ID}.jsonl.lock"
if [ -f "$SESSION_LOCK" ]; then
    LOCK_PID=$(cat "$SESSION_LOCK" 2>/dev/null | python3 -c "import sys,json; print(json.load(sys.stdin).get('pid', ''))" 2>/dev/null)
    if [ -n "$LOCK_PID" ] && ! kill -0 "$LOCK_PID" 2>/dev/null; then
        echo "$(date '+%Y-%m-%d %H:%M:%S') [WARN] Stale session lock (pid=$LOCK_PID dead), removing..."
        rm -f "$SESSION_LOCK"
    fi
fi

echo "$(date '+%Y-%m-%d %H:%M:%S') [START] Quant agent starting"

cd /home/sh0ter/.openclaw/workspace/daytrader
source venv/bin/activate 2>/dev/null

# Identify dynamic market movers BEFORE momentum update
echo "$(date '+%Y-%m-%d %H:%M:%S') [SCAN] Discovering top market movers..."
python3 scripts/scan_movers.py 2>/dev/null
if [ $? -eq 0 ]; then
    echo "$(date '+%Y-%m-%d %H:%M:%S') [SCAN] Watchlist updated"
else
    echo "$(date '+%Y-%m-%d %H:%M:%S') [SCAN] Warning: Failed to update watchlist"
fi

# Update momentum data BEFORE Quant analyzes
echo "$(date '+%Y-%m-%d %H:%M:%S') [MOMENTUM] Updating price momentum data..."
python3 scripts/update_momentum.py 2>/dev/null
if [ $? -eq 0 ]; then
    echo "$(date '+%Y-%m-%d %H:%M:%S') [MOMENTUM] Momentum data updated"
else
    echo "$(date '+%Y-%m-%d %H:%M:%S') [MOMENTUM] Warning: Failed to update momentum data"
fi

MSG="Read your EXACT HEARTBEAT.md located at /home/sh0ter/.openclaw/agents/quant-agent/agent/HEARTBEAT.md and execute it.
State is pre-populated in the /home/sh0ter/.openclaw/workspace/daytrader/state/ directory.
Execute the full checklist. Post to Discord. Done."

/home/sh0ter/.nvm/versions/node/v22.22.0/bin/openclaw agent \
    --agent quant-agent \
    --session-id "$SESSION_ID" \
    --timeout 180 \
    --message "$MSG"

EXIT_CODE=$?
echo "$(date '+%Y-%m-%d %H:%M:%S') [END] Quant agent finished (exit: $EXIT_CODE)"