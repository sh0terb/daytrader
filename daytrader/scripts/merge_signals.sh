#!/bin/bash
# Signal Merger - Combines crypto and stock signals before executor runs
# Run this before executor reads signals

cd /home/sh0ter/.openclaw/workspace/daytrader
source venv/bin/activate 2>/dev/null

python3 scripts/merge_signals.py
EXIT_CODE=$?

if [ $EXIT_CODE -eq 0 ]; then
    echo "$(date '+%Y-%m-%d %H:%M:%S') [OK] Signals merged successfully"
else
    echo "$(date '+%Y-%m-%d %H:%M:%S') [ERR] Signal merge failed (exit: $EXIT_CODE)"
fi

exit $EXIT_CODE