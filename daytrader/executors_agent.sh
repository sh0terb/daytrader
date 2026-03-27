#!/bin/bash

# Executors Agent - monitors and analyzes executor logs

LOG_DIR="/home/sh0ter/.openclaw/workspace/daytrader/logs"
EXECUTOR_LOG="$LOG_DIR/executor.log"
ANALYSIS_LOG="$LOG_DIR/executor_analysis.log"

# Create logs directory if it doesn't exist
mkdir -p "$LOG_DIR"

# Function to analyze executor logs
analyze_executors() {
    echo "[$(date '+%Y-%m-%d %H:%M:%S')] Executors agent processing: $EXECUTOR_LOG" >> "$ANALYSIS_LOG"
    
    # Check if executor log exists and has content
    if [ -f "$EXECUTOR_LOG" ] && [ -s "$EXECUTOR_LOG" ]; then
        # Use OpenClaw agent to analyze the log
        /usr/local/bin/openclaw agent --session-id agent:geoffrey:main -m "Analyze the following executor log for errors, performance issues, and anomalies. Provide a concise summary with specific recommendations:\n\n$(tail -50 "$EXECUTOR_LOG")" >> "$ANALYSIS_LOG" 2>&1
        echo "" >> "$ANALYSIS_LOG"
    else
        echo "[$(date '+%Y-%m-%d %H:%M:%S')] No executor log found or log is empty" >> "$ANALYSIS_LOG"
    fi
}

# Initial analysis
echo "[$(date '+%Y-%m-%d %H:%M:%S')] Executors agent started" >> "$ANALYSIS_LOG"
analyze_executors

# Monitor the log file for changes (similar to tail -f but with analysis)
while true; do
    # Check if log file has been modified in the last 10 seconds
    if [ -f "$EXECUTOR_LOG" ]; then
        CURRENT_SIZE=$(stat -c%s "$EXECUTOR_LOG" 2>/dev/null || echo 0)
        
        # Store initial size if not already stored
        if [ ! -f /tmp/executor_log_size.txt ]; then
            echo "$CURRENT_SIZE" > /tmp/executor_log_size.txt
        fi
        
        PREVIOUS_SIZE=$(cat /tmp/executor_log_size.txt)
        
        # If size has changed, analyze the new content
        if [ "$CURRENT_SIZE" -ne "$PREVIOUS_SIZE" ]; then
            echo "$CURRENT_SIZE" > /tmp/executor_log_size.txt
            analyze_executors
        fi
    fi
    
    # Wait before checking again
    sleep 10
done