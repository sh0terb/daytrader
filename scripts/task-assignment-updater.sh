#!/bin/bash
# task-assignment-updater.sh - Update agent-status.json when tasks are assigned
# Part of IMPL-006: Update Agent-Status on Assignment
#
# Usage: ./task-assignment-updater.sh <agent> <task-id> <action>
# Actions: assign, unassign, complete
#
# Example:
#   ./task-assignment-updater.sh tech-agent IMPL-001 assign
#   ./task-assignment-updater.sh geoffrey IMPL-003 complete

set -e

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
WORKSPACE="${SCRIPT_DIR}/../.."
AGENT_STATUS_FILE="${WORKSPACE}/memory/agent-status.json"
AGENT_COMMS_FILE="${WORKSPACE}/memory/agent-comms.json"

# Workload increment per task
TASK_WORKLOAD_INCREMENT=0.25

# Assign a task to an agent
assign_task() {
    local agent="$1"
    local task_id="$2"
    
    if [[ ! -f "${AGENT_STATUS_FILE}" ]]; then
        echo "Error: agent-status.json not found"
        return 1
    fi
    
    # Get current tasks
    local current_tasks
    current_tasks=$(jq -r ".agents[\"${agent}\"].currentTasks // []" "${AGENT_STATUS_FILE}")
    
    # Add new task if not already present
    if echo "${current_tasks}" | jq -e "index(\"${task_id}\")" > /dev/null 2>&1; then
        echo "Task ${task_id} already assigned to ${agent}"
        return 0
    fi
    
    # Add task to array
    local updated_tasks
    updated_tasks=$(echo "${current_tasks}" | jq ". + [\"${task_id}\"]")
    
    # Calculate new workload
    local current_workload
    current_workload=$(jq -r ".agents[\"${agent}\"].workload // 0" "${AGENT_STATUS_FILE}")
    local new_workload
    new_workload=$(echo "${current_workload} + ${TASK_WORKLOAD_INCREMENT}" | bc)
    
    # Cap at 1.0
    if (( $(echo "${new_workload} > 1.0" | bc -l) )); then
        new_workload=1.0
    fi
    
    # Update agent-status.json
    local temp_file=$(mktemp)
    jq ".agents[\"${agent}\"].currentTasks = ${updated_tasks} | \
       .agents[\"${agent}\"].workload = ${new_workload} | \
       .agents[\"${agent}\"].status = \"active\" | \
       .agents[\"${agent}\"].lastHeartbeat = \"$(date -Iseconds)\"" \
        "${AGENT_STATUS_FILE}" > "${temp_file}"
    mv "${temp_file}" "${AGENT_STATUS_FILE}"
    
    echo "Assigned ${task_id} to ${agent}. New workload: ${new_workload}"
}

# Unassign a task from an agent
unassign_task() {
    local agent="$1"
    local task_id="$2"
    
    if [[ ! -f "${AGENT_STATUS_FILE}" ]]; then
        echo "Error: agent-status.json not found"
        return 1
    fi
    
    # Get current tasks
    local current_tasks
    current_tasks=$(jq -r ".agents[\"${agent}\"].currentTasks // []" "${AGENT_STATUS_FILE}")
    
    # Remove task from array
    local updated_tasks
    updated_tasks=$(echo "${current_tasks}" | jq "del(.[] | select(. == \"${task_id}\"))")
    
    # Calculate new workload
    local current_workload
    current_workload=$(jq -r ".agents[\"${agent}\"].workload // 0" "${AGENT_STATUS_FILE}")
    local new_workload
    new_workload=$(echo "${current_workload} - ${TASK_WORKLOAD_INCREMENT}" | bc)
    
    # Floor at 0.0
    if (( $(echo "${new_workload} < 0.0" | bc -l) )); then
        new_workload=0.0
    fi
    
    # Determine new status
    local task_count
    task_count=$(echo "${updated_tasks}" | jq 'length')
    local new_status="idle"
    if [[ "${task_count}" -gt 0 ]]; then
        new_status="active"
    fi
    
    # Update agent-status.json
    local temp_file=$(mktemp)
    jq ".agents[\"${agent}\"].currentTasks = ${updated_tasks} | \
       .agents[\"${agent}\"].workload = ${new_workload} | \
       .agents[\"${agent}\"].status = \"${new_status}\" | \
       .agents[\"${agent}\"].lastHeartbeat = \"$(date -Iseconds)\"" \
        "${AGENT_STATUS_FILE}" > "${temp_file}"
    mv "${temp_file}" "${AGENT_STATUS_FILE}"
    
    echo "Unassigned ${task_id} from ${agent}. New workload: ${new_workload}"
}

# Complete a task (unassign and log)
complete_task() {
    local agent="$1"
    local task_id="$2"
    
    # Unassign the task
    unassign_task "${agent}" "${task_id}"
    
    # Log completion to agent-comms.json (optional)
    if [[ -f "${AGENT_COMMS_FILE}" ]]; then
        local temp_file=$(mktemp)
        local completion_msg=$(cat <<EOF
{
  "id": "MSG-$(date +%Y)-$(printf '%04d' $(jq '.messages | length' "${AGENT_COMMS_FILE}" 2>/dev/null || echo 0))",
  "from": "${agent}",
  "to": "geoffrey",
  "type": "status_update",
  "priority": "medium",
  "taskIds": ["${task_id}"],
  "context": "Task completed",
  "timestamp": "$(date -Iseconds)",
  "status": "delivered"
}
EOF
)
        jq ".messages += [${completion_msg}] | .lastUpdated = \"$(date -Iseconds)\"" \
            "${AGENT_COMMS_FILE}" > "${temp_file}"
        mv "${temp_file}" "${AGENT_COMMS_FILE}"
    fi
    
    echo "Completed ${task_id} by ${agent}"
}

# Main execution
main() {
    local agent="${1}"
    local task_id="${2}"
    local action="${3:-assign}"
    
    if [[ -z "${agent}" || -z "${task_id}" ]]; then
        echo "Usage: $0 <agent> <task-id> <action>"
        echo "Actions: assign, unassign, complete"
        exit 1
    fi
    
    case "${action}" in
        assign)
            assign_task "${agent}" "${task_id}"
            ;;
        unassign)
            unassign_task "${agent}" "${task_id}"
            ;;
        complete)
            complete_task "${agent}" "${task_id}"
            ;;
        *)
            echo "Unknown action: ${action}"
            echo "Valid actions: assign, unassign, complete"
            exit 1
            ;;
    esac
}

main "$@"