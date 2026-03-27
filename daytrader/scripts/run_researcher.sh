#!/bin/bash
# DayTrader Researcher Agent - Persistent Session Runner

export PATH="/home/sh0ter/.nvm/versions/node/v22.22.0/bin:$PATH"
SESSION_ID="main"
LOCK_FILE="/tmp/researcher-agent.lock"
LOCK_FD=200

exec 200>"$LOCK_FILE"
if ! flock -n 200; then
    echo "$(date '+%Y-%m-%d %H:%M:%S') [SKIP] Researcher already running"
    exit 0
fi

# Check session file size - reset if corrupted (>5MB)
SESSION_FILE="$HOME/.openclaw/agents/researcher-agent/sessions/${SESSION_ID}.jsonl"
if [ -f "$SESSION_FILE" ]; then
    SIZE=$(du -m "$SESSION_FILE" 2>/dev/null | cut -f1)
    if [ "${SIZE:-0}" -gt 5 ]; then
        echo "$(date '+%Y-%m-%d %H:%M:%S') [WARN] Session corrupted/large (${SIZE}MB), resetting..."
        ARCHIVE_DIR="$HOME/.openclaw/agents/researcher-agent/sessions/archive-$(date +%Y%m%d-%H%M%S)"
        mkdir -p "$ARCHIVE_DIR"
        mv "$SESSION_FILE" "$ARCHIVE_DIR/" 2>/dev/null
        rm -f "$HOME/.openclaw/agents/researcher-agent/sessions/*.lock"
        echo '{"sessions":{}}' > "$HOME/.openclaw/agents/researcher-agent/sessions/sessions.json"
    fi
fi

# Clean stale OpenClaw session locks before invoking agent
SESSION_LOCK="$HOME/.openclaw/agents/researcher-agent/sessions/${SESSION_ID}.jsonl.lock"
if [ -f "$SESSION_LOCK" ]; then
    LOCK_PID=$(cat "$SESSION_LOCK" 2>/dev/null | python3 -c "import sys,json; print(json.load(sys.stdin).get('pid', ''))" 2>/dev/null)
    if [ -n "$LOCK_PID" ] && ! kill -0 "$LOCK_PID" 2>/dev/null; then
        echo "$(date '+%Y-%m-%d %H:%M:%S') [WARN] Stale session lock (pid=$LOCK_PID dead), removing..."
        rm -f "$SESSION_LOCK"
    fi
fi

echo "$(date '+%Y-%m-%d %H:%M:%S') [START] Researcher agent starting"

cd /home/sh0ter/.openclaw/workspace/daytrader
source venv/bin/activate 2>/dev/null

# Fetch news from free APIs BEFORE Researcher analyzes
echo "$(date '+%Y-%m-%d %H:%M:%S') [NEWS] Fetching latest market news..."
python3 scripts/fetch_news.py 2>/dev/null
if [ $? -eq 0 ]; then
    echo "$(date '+%Y-%m-%d %H:%M:%S') [NEWS] News feed updated"
else
    echo "$(date '+%Y-%m-%d %H:%M:%S') [NEWS] Warning: Failed to update news feed"
fi

MSG='Read state/current_state.json for all crypto and stock prices (these are PRE-FETCHED via API, do NOT use web_search).
Read state/news_feed.json for the latest headlines and trending coins (do NOT use web_search).

Then use the message tool with action=send channel=discord target=stocks-agent to post your report:
- Post prices with 24h changes and market status.
- Summarize the top news headlines or trending coins if notable.
YOU MUST POST TO DISCORD.'

/home/sh0ter/.nvm/versions/node/v22.22.0/bin/openclaw agent \
    --agent researcher-agent \
    --session-id "$SESSION_ID" \
    --timeout 120 \
    --message "$MSG"

EXIT_CODE=$?
echo "$(date '+%Y-%m-%d %H:%M:%S') [END] Researcher agent finished (exit: $EXIT_CODE)"