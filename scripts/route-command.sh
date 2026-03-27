#!/bin/bash
# route-command.sh - Handle explicit "route to X" command
# Part of IMPL-018: Implement Explicit "Route to X" Command Handler
#
# Usage: ./route-command.sh <task-id> <target-agent> [<reason>]
#
# Example:
#   ./route-command.sh TASK-001 tech-agent
#   ./route-command.sh IMPL-001 tech-agent "better fit for this task"
#
# Triggers:
#   - "route to <agent>"
#   - "reroute to <agent>"
#   - "assign to <agent>"
#   - "give this to <agent>"

set -e

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
WORKSPACE="${SCRIPT_DIR}/../.."
TASKS_FILE="${WORKSPACE}/tasks/tasks.md"
AGENT_STATUS="${WORKSPACE}/memory/agent-status.json"
AGENT_COMMS="${WORKSPACE}/memory/agent-comms.json"
ROUTING_CORRECTIONS="${WORKSPACE}/memory/routing-corrections.json"

# Route task to specific agent
route_task() {
    local task_id="$1"
    local target_agent="$2"
    local reason="${3:-User requested reassignment}"
    
    # Validate agent exists
    if ! jq -e ".agents[\"${target_agent}\"]" "${AGENT_STATUS}" > /dev/null 2>&1; then
        echo "❌ Error: Agent '${target_agent}' not found"
        echo "Available agents: $(jq -r '.agents | keys[]' "${AGENT_STATUS}")"
        return 1
    fi
    
    # Check workload
    local workload=$(jq -r ".agents[\"${target_agent}\"].workload" "${AGENT_STATUS}")
    if (( $(echo "${workload} >= 0.8" | bc -l) )); then
        echo "⚠️ Warning: ${target_agent} is at capacity (workload: ${workload})"
        echo "Consider routing to a different agent or wait."
    fi
    
    # Get current assignment (if any)
    local current_agent=""
    for agent in $(jq -r '.agents | keys[]' "${AGENT_STATUS}"); do
        local tasks=$(jq -r ".agents[\"${agent}\"].currentTasks[]" "${AGENT_STATUS}" 2>/dev/null)
        if echo "${tasks}" | grep -q "${task_id}"; then
            current_agent="${agent}"
            break
        fi
    done
    
    # Update agent-status.json
    echo "📋 Routing ${task_id} to ${target_agent}..."
    
    # Remove from current agent
    if [[ -n "${current_agent}" ]]; then
        "${SCRIPT_DIR}/task-assignment-updater.sh" "${current_agent}" "${task_id}" unassign
    fi
    
    # Assign to target agent
    "${SCRIPT_DIR}/task-assignment-updater.sh" "${target_agent}" "${task_id}" assign
    
    # Log to agent-comms
    log_handoff "${task_id}" "${current_agent}" "${target_agent}" "${reason}"
    
    # Log correction for learning
    log_correction "${task_id}" "${target_agent}" "${reason}"
    
    echo ""
    echo "✅ Successfully routed ${task_id} to ${target_agent}"
}

# Log handoff to agent-comms.json
log_handoff() {
    local task_id="$1"
    local from_agent="$2"
    local to_agent="$3"
    local reason="$4"
    
    local temp_file=$(mktemp)
    
    local message=$(cat <<EOF
{
  "id": "MSG-$(date +%Y)-$(printf '%04d' $(jq '.messages | length' "${AGENT_COMMS}" 2>/dev/null || echo 0))",
  "from": "${from_agent:-user}",
  "to": "${to_agent}",
  "type": "task_handoff",
  "priority": "high",
  "taskIds": ["${task_id}"],
  "context": "${reason}",
  "timestamp": "$(date -Iseconds)",
  "status": "delivered"
}
EOF
)
    
    jq ".messages += [${message}] | .lastUpdated = \"$(date -Iseconds)\"" \
        "${AGENT_COMMS}" > "${temp_file}"
    mv "${temp_file}" "${AGENT_COMMS}"
}

# Log correction for learning
log_correction() {
    local task_id="$1"
    local target_agent="$2"
    local reason="$3"
    
    local temp_file=$(mktemp)
    
    local correction=$(cat <<EOF
{
  "taskId": "${task_id}",
  "routedTo": "${target_agent}",
  "correctionType": "explicit",
  "reason": "${reason}",
  "timestamp": "$(date -Iseconds)",
  "source": "user_command"
}
EOF
)
    
    jq ".corrections += [${correction}] | .lastUpdated = \"$(date -Iseconds)\"" \
        "${ROUTING_CORRECTIONS}" > "${temp_file}"
    mv "${temp_file}" "${ROUTING_CORRECTIONS}"
    
    # Adjust weights
    adjust_weights "${target_agent}"
}

# Adjust learned weights based on correction
adjust_weights() {
    local target_agent="$1"
    
    # Increase weight for this agent's keywords by weightAdjustmentRate
    local adjustment=$(jq -r '.metadata.weightAdjustmentRate' "${ROUTING_CORRECTIONS}")
    local min_weight=$(jq -r '.metadata.minWeight' "${ROUTING_CORRECTIONS}")
    local max_weight=$(jq -r '.metadata.maxWeight' "${ROUTING_CORRECTIONS}")
    
    local temp_file=$(mktemp)
    
    # Get keywords for this agent
    for keyword in $(jq -r ".learnedWeights[\"${target_agent}\"] | keys[]" "${ROUTING_CORRECTIONS}" 2>/dev/null); do
        local current=$(jq -r ".learnedWeights[\"${target_agent}\"][\"${keyword}\"]" "${ROUTING_CORRECTIONS}")
        local new_weight=$(echo "${current} + ${adjustment}" | bc)
        
        # Clamp to max
        if (( $(echo "${new_weight} > ${max_weight}" | bc -l) )); then
            new_weight=${max_weight}
        fi
        
        jq ".learnedWeights[\"${target_agent}\"][\"${keyword}\"] = ${new_weight}" \
            "${ROUTING_CORRECTIONS}" > "${temp_file}"
        mv "${temp_file}" "${ROUTING_CORRECTIONS}"
    done
    
    echo "📈 Updated learned weights for ${target_agent}"
}

# Main execution
main() {
    local task_id="${1:-}"
    local target_agent="${2:-}"
    local reason="${3:-User requested reassignment}"
    
    if [[ -z "${task_id}" || -z "${target_agent}" ]]; then
        echo "Usage: $0 <task-id> <target-agent> [<reason>]"
        echo ""
        echo "Example:"
        echo "  $0 TASK-001 tech-agent"
        echo "  $0 IMPL-001 tech-agent \"better fit for this task\""
        echo ""
        echo "Available agents:"
        jq -r '.agents | keys[]' "${AGENT_STATUS}" 2>/dev/null | while read agent; do
            local workload=$(jq -r ".agents[\"${agent}\"].workload" "${AGENT_STATUS}")
            echo "  - ${agent} (workload: ${workload})"
        done
        exit 1
    fi
    
    route_task "${task_id}" "${target_agent}" "${reason}"
}

main "$@"