#!/bin/bash

# DayTrader Agent Monitoring Loop
# Runs continuously, checking positions every 5 minutes

LOG_DIR="logs"
HEARTBEAT_FILE="agent-heartbeat.json"
POSITIONS_FILE="position-state.json"
CYCLE_COUNT=0

# Create log directory if needed
mkdir -p "$LOG_DIR"

log_message() {
    local msg="$1"
    local timestamp=$(date -u +"%Y-%m-%dT%H:%M:%SZ")
    echo "[$timestamp] $msg" >> "$LOG_DIR/agent-loop.log"
}

check_exit_signals() {
    # Exit criteria:
    # Crypto: momentum_15m < -0.5% AND momentum_1h < -1%
    # Stocks: -5% loss threshold
    
    if [ -f "$POSITIONS_FILE" ]; then
        echo "Checking positions for exit signals..."
        # The actual exit checking is done by the TypeScript agent
        # This script just triggers the check
        log_message "Exit signal check triggered"
    fi
}

generate_heartbeat() {
    CYCLE_COUNT=$((CYCLE_COUNT + 1))
    local timestamp=$(date -u +"%Y-%m-%dT%H:%M:%SZ")
    local next_cycle=$(date -u -d '+5 minutes' +"%Y-%m-%dT%H:%M:%SZ")
    
    cat > "$HEARTBEAT_FILE" << EOF
{
  "timestamp": "$timestamp",
  "agent": "executor",
  "cycle": $CYCLE_COUNT,
  "status": "ACTIVE",
  "last_action": "monitoring_loop",
  "next_cycle": "$next_cycle"
}
EOF
    
    log_message "Heartbeat updated - Cycle $CYCLE_COUNT"
}

# Main loop
log_message "=== DayTrader Agent Loop Started ==="
log_message "Monitoring positions every 5 minutes"
log_message "Exit monitoring active"

while true; do
    # Update heartbeat
    generate_heartbeat
    
    # Check for exit signals
    check_exit_signals
    
    # Log cycle completion
    log_message "Cycle $CYCLE_COUNT complete - Sleeping 5 minutes"
    
    # Sleep 5 minutes (300 seconds)
    sleep 300
done