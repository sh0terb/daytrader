#!/bin/bash

# DayTrader AI - Agent Startup Script
# Starts all three agents: executor, quant, and researcher

set -e

# Configuration
WORKSPACE_DIR="/home/sh0ter/.openclaw/workspace/daytrader"
AGENTS_DIR="$WORKSPACE_DIR/agents"
LOGS_DIR="$WORKSPACE_DIR/logs"

# Create logs directory if it doesn't exist
mkdir -p "$LOGS_DIR"

echo "🚀 Starting DayTrader AI Agents..."
echo "====================================="
echo "Workspace: $WORKSPACE_DIR"
echo "Logs directory: $LOGS_DIR"
echo ""

# Function to start an agent
start_agent() {
    local agent_name=$1
    local config_file="$AGENTS_DIR/${agent_name}-agent.json"
    local tools_file="$AGENTS_DIR/${agent_name}_tools.json"
    local log_file="$LOGS_DIR/${agent_name}.log"
    
    if [ ! -f "$config_file" ]; then
        echo "❌ Error: Agent config not found: $config_file"
        return 1
    fi
    
    if [ ! -f "$tools_file" ]; then
        echo "❌ Error: Tools config not found: $tools_file"
        return 1
    fi
    
    echo "Starting $agent_name agent..."
    
    # Start the agent in background with logging
    # Note: This assumes openclaw has a way to start agents from config files
    # You may need to adjust this command based on your actual openclaw setup
    nohup openclaw agent --config "$config_file" --tools "$tools_file" > "$log_file" 2>&1 &
    
    local pid=$!
    echo "✅ $agent_name agent started (PID: $pid)"
    echo "   Log file: $log_file"
    
    # Store PID for later reference
    echo "$pid" > "$LOGS_DIR/${agent_name}.pid"
}

# Stop any existing agents
echo "Stopping any existing agents..."
for agent in executor quant researcher; do
    pid_file="$LOGS_DIR/${agent}.pid"
    if [ -f "$pid_file" ]; then
        pid=$(cat "$pid_file")
        if ps -p "$pid" > /dev/null 2>&1; then
            echo "Stopping existing $agent agent (PID: $pid)"
            kill "$pid" 2>/dev/null || true
            sleep 2
        fi
        rm -f "$pid_file"
    fi
done

echo ""

# Start all agents
start_agent "executor"
start_agent "quant"
start_agent "researcher"

echo ""
echo "====================================="
echo "✨ All agents started successfully!"
echo ""
echo "To check agent status:"
echo "  tail -f $LOGS_DIR/executor.log"
echo "  tail -f $LOGS_DIR/quant.log"
echo "  tail -f $LOGS_DIR/researcher.log"
echo ""
echo "To stop all agents:"
echo "  ./stop_agents.sh"
echo ""
echo "Agent PIDs:"
ls -1 "$LOGS_DIR"/*.pid 2>/dev/null | while read pid_file; do
    agent_name=$(basename "$pid_file" .pid)
    pid=$(cat "$pid_file")
    echo "  $agent_name: $pid"
done

echo ""
echo "🎯 System is ready for trading!"