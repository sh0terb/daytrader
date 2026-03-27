#!/bin/bash

# Accounts Agent - Monitors account.log and manages account/risk parameters

LOG_FILE="$1"
if [ -z "$LOG_FILE" ]; then
    echo "ERROR: No log file specified"
    exit 1
fi

SCRIPT_DIR="/home/sh0ter/.openclaw/workspace/daytrader/scripts"
WORKSPACE_DIR="/home/sh0ter/.openclaw/workspace/daytrader"

# Process the log file and manage account parameters
echo "[$(date '+%Y-%m-%d %H:%M:%S')] Accounts agent processing: $LOG_FILE"

# Use openclaw to analyze account logs and manage risk/account parameters
openclaw agent --local -m "Process account logs and manage risk" --prompt "
You are the Accounts Agent. Your role is to:
1. Monitor the account.log for account balance, P&L, and risk metrics
2. Track buying power, margin usage, and position exposure
3. Enforce risk limits and trading constraints
4. Adjust position sizes based on account performance
5. Alert on risk breaches or unusual account activity
6. Maintain account health and compliance with trading rules

Current log file: $LOG_FILE

Review account status, monitor risk metrics, and ensure compliance with trading rules.
" --workdir "$WORKSPACE_DIR"