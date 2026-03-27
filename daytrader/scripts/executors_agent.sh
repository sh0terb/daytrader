#!/bin/bash

# Executors Agent - Monitors executor.log and processes trading signals

LOG_FILE="/home/sh0ter/.openclaw/workspace/daytrader/logs/executor.log"
SESSION_ID="executor"
CHECK_INTERVAL=30

SCRIPT_DIR="/home/sh0ter/.openclaw/workspace/daytrader/scripts"
WORKSPACE_DIR="/home/sh0ter/.openclaw/workspace/daytrader"

echo "[$(date '+%Y-%m-%d %H:%M:%S')] Executors agent started, monitoring: $LOG_FILE"

last_size=0

while true; do
    if [ -f "$LOG_FILE" ]; then
        current_size=$(stat -c%s "$LOG_FILE" 2>/dev/null || echo 0)
        
        if [ "$current_size" -gt "$last_size" ]; then
            echo "[$(date '+%Y-%m-%d %H:%M:%S')] executor.log changed ($last_size -> $current_size bytes), processing..."
            
            # Use openclaw to analyze executor logs and make trading decisions
            /home/sh0ter/.nvm/versions/node/v22.22.0/bin/openclaw agent \
                --agent executor-agent \
                --session-id "$SESSION_ID" \
                --timeout 180 \
                -m "You are the Executor Agent. Your role is to:
1. Monitor the executor.log for trading signals and execution requests
2. Analyze trading opportunities based on the signals
3. Execute trades through the available trading scripts when conditions are met
4. Log all actions and maintain execution state

Current log file: $LOG_FILE

Process any pending trading signals and execute appropriate actions."
            
            last_size=$current_size
        fi
    else
        echo "[$(date '+%Y-%m-%d %H:%M:%S')] WARNING: $LOG_FILE not found"
    fi
    
    sleep $CHECK_INTERVAL
done