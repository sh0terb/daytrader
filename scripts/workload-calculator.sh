#!/bin/bash
# workload-calculator.sh - Calculate agent workload from active tasks
# Part of IMPL-005: Implement Workload Calculation
#
# Usage: ./workload-calculator.sh <agent-name>
# Output: JSON with workload calculation

set -e

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
WORKSPACE="${SCRIPT_DIR}/../../.."
TASKS_FILE="${WORKSPACE}/tasks/tasks.md"
AGENT_STATUS_FILE="${WORKSPACE}/memory/agent-status.json"
AGENT_CAPS_FILE="${WORKSPACE}/memory/agent-capabilities.json"

# Default workload values per task priority
declare -A PRIORITY_WEIGHTS
PRIORITY_WEIGHTS["critical"]=0.4
PRIORITY_WEIGHTS["high"]=0.3
PRIORITY_WEIGHTS["medium"]=0.2
PRIORITY_WEIGHTS["low"]=0.1
PRIORITY_WEIGHTS["p0"]=0.4
PRIORITY_WEIGHTS["p1"]=0.3
PRIORITY_WEIGHTS["p2"]=0.2
PRIORITY_WEIGHTS["p3"]=0.1

# Task status multipliers
declare -A STATUS_MULTIPLIERS
STATUS_MULTIPLIERS["todo"]=1.0
STATUS_MULTIPLIERS["in_progress"]=0.7
STATUS_MULTIPLIERS["blocked"]=0.5
STATUS_MULTIPLIERS["done"]=0.0

# Calculate workload for an agent
calculate_workload() {
    local agent="$1"
    local total_workload=0.0
    local task_count=0
    
    # Parse tasks.md for tasks assigned to this agent
    # This is a simplified version - full implementation would use proper parsing
    
    # Get current tasks from agent-status.json
    if [[ -f "${AGENT_STATUS_FILE}" ]]; then
        local current_tasks
        current_tasks=$(jq -r ".agents[\"${agent}\"].currentTasks // []" "${AGENT_STATUS_FILE}" 2>/dev/null || echo "[]")
        
        # Count active tasks
        task_count=$(echo "${current_tasks}" | jq 'length' 2>/dev/null || echo 0)
        
        # For each task, add estimated workload
        # Simplified: each task = 0.3 workload
        for i in $(seq 0 $((task_count - 1))); do
            local task_id
            task_id=$(echo "${current_tasks}" | jq -r ".[$i]" 2>/dev/null)
            
            # Get task priority from tasks.md (simplified)
            local priority="medium"  # default
            
            # Add workload based on task count (simplified calculation)
            total_workload=$(echo "${total_workload} + 0.25" | bc)
        done
    fi
    
    # Cap at 1.0
    if (( $(echo "${total_workload} > 1.0" | bc -l) )); then
        total_workload=1.0
    fi
    
    echo "${total_workload}"
}

# Update agent-status.json with new workload
update_workload() {
    local agent="$1"
    local workload="$2"
    
    if [[ -f "${AGENT_STATUS_FILE}" ]]; then
        local temp_file=$(mktemp)
        jq ".agents[\"${agent}\"].workload = ${workload} | .agents[\"${agent}\"].lastHeartbeat = \"$(date -Iseconds)\"" \
            "${AGENT_STATUS_FILE}" > "${temp_file}"
        mv "${temp_file}" "${AGENT_STATUS_FILE}"
    fi
}

# Main execution
main() {
    local agent="${1:-geoffrey}"
    
    if [[ -z "${agent}" ]]; then
        echo "Usage: $0 <agent-name>"
        exit 1
    fi
    
    local workload
    workload=$(calculate_workload "${agent}")
    
    # Output JSON
    echo "{\"agent\": \"${agent}\", \"workload\": ${workload}, \"timestamp\": \"$(date -Iseconds)\"}"
    
    # Optionally update agent-status.json
    if [[ "${2}" == "--update" ]]; then
        update_workload "${agent}" "${workload}"
        echo "Updated ${AGENT_STATUS_FILE}"
    fi
}

main "$@"