#!/bin/bash

# Get the directory where this script is located
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
WORKSPACE_DIR="$(dirname "$SCRIPT_DIR")"
LOGS_DIR="$WORKSPACE_DIR/logs"
PID_DIR="$WORKSPACE_DIR/pids"

# Create logs and pids directories if they don't exist
mkdir -p "$LOGS_DIR"
mkdir -p "$PID_DIR"

# Function to start an agent with error handling
start_agent() {
    local agent_name=$1
    local log_file=$2
    local pid_file="$PID_DIR/${agent_name}.pid"
    local agent_log="$LOGS_DIR/${agent_name}.log"
    
    echo "Starting $agent_name agent..."
    
    # Check if already running
    if [ -f "$pid_file" ]; then
        local pid=$(cat "$pid_file")
        if ps -p "$pid" > /dev/null 2>&1; then
            echo "$agent_name is already running (PID: $pid)"
            return 0
        else
            echo "Removing stale PID file for $agent_name"
            rm -f "$pid_file"
        fi
    fi
    
    # Start the agent in the background with nohup
    # Use openclaw agent --local for direct model access
    nohup bash -c "
        while true; do
            if [ -f '$log_file' ]; then
                # Process existing log file
                $SCRIPT_DIR/${agent_name}_agent.sh '$log_file' 2>&1 | tee -a '$agent_log'
            fi
            # Wait before checking again
            sleep 30
        done
    " > /dev/null 2>&1 &
    
    local agent_pid=$!
    echo $agent_pid > "$pid_file"
    echo "$agent_name started with PID: $agent_pid"
    sleep 2
    
    # Verify it's still running
    if ps -p "$agent_pid" > /dev/null 2>&1; then
        echo "$agent_name is running successfully"
        return 0
    else
        echo "ERROR: $agent_name failed to start. Check logs: $agent_log"
        rm -f "$pid_file"
        return 1
    fi
}

# Export variables for agent scripts
export WORKSPACE_DIR
export SCRIPT_DIR

# Start each agent
echo "=== Starting Trading Log Monitor Agents ==="
echo "Workspace: $WORKSPACE_DIR"
echo "Logs directory: $LOGS_DIR"
echo "PID directory: $PID_DIR"
echo ""

# Start executors agent
start_agent "executors" "$WORKSPACE_DIR/logs/executor.log"

# Start orders agent  
start_agent "orders" "$WORKSPACE_DIR/logs/order.log"

# Start accounts agent
start_agent "accounts" "$WORKSPACE_DIR/logs/account.log"

echo ""
echo "=== Agent Status ==="
ps aux | grep -E "(executors_agent|orders_agent|accounts_agent)" | grep -v grep
echo ""
echo "Check logs in $LOGS_DIR for agent activity"
echo "Check PID files in $PID_DIR for process IDs"