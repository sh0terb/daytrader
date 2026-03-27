#!/bin/bash

# Orders Agent - Monitors order.log and manages order lifecycle

LOG_FILE="$1"
if [ -z "$LOG_FILE" ]; then
    echo "ERROR: No log file specified"
    exit 1
fi

SCRIPT_DIR="/home/sh0ter/.openclaw/workspace/daytrader/scripts"
WORKSPACE_DIR="/home/sh0ter/.openclaw/workspace/daytrader"

# Process the log file and manage orders
echo "[$(date '+%Y-%m-%d %H:%M:%S')] Orders agent processing: $LOG_FILE"

# Use openclaw to analyze order logs and manage order lifecycle
openclaw agent --local -m "Process order logs and manage order lifecycle" --prompt "
You are the Orders Agent. Your role is to:
1. Monitor the order.log for order status updates and fills
2. Track order lifecycle from submission to completion
3. Handle order modifications, cancellations, and partial fills
4. Update position management based on order fills
5. Alert on order issues or unusual activity

Current log file: $LOG_FILE

Review order status, track fills, and manage the order lifecycle.
" --workdir "$WORKSPACE_DIR"