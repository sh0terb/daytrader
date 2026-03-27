#!/bin/bash

# DayTrader AI - Agent Stop Script
# Stops all running agents

set -e

WORKSPACE_DIR="/home/sh0ter/.openclaw/workspace/daytrader"
LOGS_DIR="$WORKSPACE_DIR/logs"

echo "🛑 Stopping DayTrader AI Agents..."
echo "====================================="

stopped_count=0

for agent in executor quant researcher; do
    pid_file="$LOGS_DIR/${agent}.pid"
    if [ -f "$pid_file" ]; then
        pid=$(cat "$pid_file")
        if ps -p "$pid" > /dev/null 2>&1; then
            echo "Stopping $agent agent (PID: $pid)"
            kill "$pid" 2>/dev/null || true
            rm -f "$pid_file"
            ((stopped_count++))
        else
            echo "$agent agent not running (stale PID file)"
            rm -f "$pid_file"
        fi
    else
        echo "No PID file for $agent agent"
    fi
done

echo ""
echo "====================================="
if [ $stopped_count -gt 0 ]; then
    echo "✅ Stopped $stopped_count agent(s)"
else
    echo "ℹ️  No running agents found"
fi
echo ""
echo "Note: Log files are preserved in $LOGS_DIR/"