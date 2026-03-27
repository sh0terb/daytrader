#!/bin/bash
# failure-recovery.sh - Detect agent failures and recover tasks
# Part of IMPL-027, IMPL-028, IMPL-029: Failure Detection & Recovery
#
# Usage: ./failure-recovery.sh check [--threshold-minutes N]
#        ./failure-recovery.sh recover <agent>
#        ./failure-recovery.sh status

set -e

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
WORKSPACE="${SCRIPT_DIR}/../.."
AGENT_STATUS="${WORKSPACE}/memory/agent-status.json"
AGENT_COMMS="${WORKSPACE}/memory/agent-comms.json"
AGENT_COMMS_DB="${WORKSPACE}/memory/agent-comms.db"
TASKS_FILE="${WORKSPACE}/tasks/tasks.md"

# Default threshold in minutes
DEFAULT_THRESHOLD=5

# Check for stale agents
check_stale() {
    local threshold="${1:-${DEFAULT_THRESHOLD}}"
    local now=$(date +%s)
    local alerts=""
    local failed_agents=""
    
    echo "## Checking for stale agents (threshold: ${threshold} min)"
    echo ""
    
    for agent in $(jq -r '.agents | keys[]' "${AGENT_STATUS}"); do
        local last_heartbeat=$(jq -r ".agents[\"${agent}\"].lastHeartbeat // \"1970-01-01T00:00:00Z\"" "${AGENT_STATUS}")
        local status=$(jq -r ".agents[\"${agent}\"].status" "${AGENT_STATUS}")
        
        # Skip idle agents
        if [[ "${status}" == "idle" ]]; then
            continue
        fi
        
        # Convert to epoch
        local heartbeat_epoch=$(date -d "${last_heartbeat}" +%s 2>/dev/null || echo 0)
        local diff=$(( (now - heartbeat_epoch) / 60 ))
        
        if [[ ${diff} -gt ${threshold} ]]; then
            alerts+="⚠️ ${agent}: No heartbeat for ${diff} minutes (status: ${status})\n"
            
            # Mark as potentially failed
            if [[ ${diff} -gt $((threshold * 2)) ]]; then
                alerts+="🔴 ${agent}: Marked as failed\n"
                failed_agents+="${agent} "
            fi
        else
            echo "✅ ${agent}: Heartbeat ${diff} min ago"
        fi
    done
    
    if [[ -n "${alerts}" ]]; then
        echo ""
        echo -e "${alerts}"
        
        # Update status for failed agents
        for agent in ${failed_agents}; do
            update_agent_status "${agent}" "error"
        done
        
        return 1
    fi
    
    return 0
}

# Update agent status
update_agent_status() {
    local agent="$1"
    local status="$2"
    
    local temp_file=$(mktemp)
    jq ".agents[\"${agent}\"].status = \"${status}\" | .lastUpdated = \"$(date -Iseconds)\"" \
        "${AGENT_STATUS}" > "${temp_file}"
    mv "${temp_file}" "${AGENT_STATUS}"
    
    echo "Updated ${agent} status to ${status}"
}

# Recover tasks from failed agent
recover_agent() {
    local failed_agent="$1"
    
    echo "## Recovering tasks from ${failed_agent}"
    echo ""
    
    # Get tasks assigned to failed agent
    local tasks=$(jq -r ".agents[\"${failed_agent}\"].currentTasks[]" "${AGENT_STATUS}" 2>/dev/null || echo "")
    
    if [[ -z "${tasks}" ]]; then
        echo "No tasks to recover"
        return 0
    fi
    
    for task_id in ${tasks}; do
        echo "Recovering ${task_id}..."
        
        # Get latest checkpoint
        local checkpoint=$("${SCRIPT_DIR}/checkpoint-manager.sh" latest "${task_id}" 2>/dev/null || echo "")
        
        # Find backup agent
        local backup_agent=$(find_backup_agent "${failed_agent}")
        
        echo "  Checkpoint: $(echo "${checkpoint}" | jq -r '.checkpointId // "none"')"
        echo "  Reassigning to: ${backup_agent}"
        
        # Reassign task
        "${SCRIPT_DIR}/task-assignment-updater.sh" "${failed_agent}" "${task_id}" unassign 2>/dev/null || true
        "${SCRIPT_DIR}/task-assignment-updater.sh" "${backup_agent}" "${task_id}" assign
        
        # Log recovery message
        log_recovery_message "${task_id}" "${failed_agent}" "${backup_agent}" "${checkpoint}"
    done
    
    # Mark failed agent as idle
    update_agent_status "${failed_agent}" "idle"
    
    echo ""
    echo "✅ Recovery complete"
}

# Find backup agent
find_backup_agent() {
    local failed_agent="$1"
    local best_agent="geoffrey"
    local lowest_workload=1.0
    
    # Check if failed agent has a backup defined
    local backup=$(jq -r ".agents[\"${failed_agent}\"].backup // \"\"" "${AGENT_STATUS}" 2>/dev/null)
    if [[ -n "${backup}" ]]; then
        local backup_workload=$(jq -r ".agents[\"${backup}\"].workload" "${AGENT_STATUS}" 2>/dev/null || echo "0")
        if (( $(echo "${backup_workload} < 0.8" | bc -l) )); then
            echo "${backup}"
            return
        fi
    fi
    
    # Find agent with lowest workload
    for agent in geoffrey tech-agent ops-agent legal-agent focus-agent; do
        if [[ "${agent}" == "${failed_agent}" ]]; then
            continue
        fi
        
        local workload=$(jq -r ".agents[\"${agent}\"].workload" "${AGENT_STATUS}" 2>/dev/null || echo "0")
        
        if (( $(echo "${workload} < ${lowest_workload}" | bc -l) )); then
            lowest_workload=${workload}
            best_agent=${agent}
        fi
    done
    
    echo "${best_agent}"
}

# Log recovery message
log_recovery_message() {
    local task_id="$1"
    local from_agent="$2"
    local to_agent="$3"
    local checkpoint="$4"
    
    # Log to SQLite if available
    if [[ -f "${AGENT_COMMS_DB}" ]]; then
        local checkpoint_id=$(echo "${checkpoint}" | jq -r '.checkpointId // "none"')
        
        sqlite3 "${AGENT_COMMS_DB}" <<EOF
INSERT INTO messages (id, from_agent, to_agent, type, priority, task_ids, context, timestamp, status)
VALUES (
    'MSG-$(date +%Y)-$(printf "%04d" $(sqlite3 "${AGENT_COMMS_DB}" "SELECT COUNT(*) FROM messages" 2>/dev/null || echo 0))',
    '${from_agent}',
    '${to_agent}',
    'task_handoff',
    'critical',
    '["${task_id}"]',
    '{"type": "recovery", "checkpoint": "${checkpoint_id}"}',
    '$(date -Iseconds)',
    'delivered'
);
EOF
    fi
    
    # Also log to JSON
    local temp_file=$(mktemp)
    local message=$(cat <<EOF
{
  "id": "MSG-$(date +%Y)-$(printf '%04d' $(jq '.messages | length' "${AGENT_COMMS}" 2>/dev/null || echo 0))",
  "from": "${from_agent}",
  "to": "${to_agent}",
  "type": "recovery",
  "priority": "critical",
  "taskIds": ["${task_id}"],
  "context": "Recovered from failed agent",
  "timestamp": "$(date -Iseconds)",
  "status": "delivered"
}
EOF
)
    jq ".messages += [${message}] | .lastUpdated = \"$(date -Iseconds)\"" \
        "${AGENT_COMMS}" > "${temp_file}"
    mv "${temp_file}" "${AGENT_COMMS}"
}

# Show recovery status
show_status() {
    echo "## Agent Recovery Status"
    echo ""
    
    for agent in $(jq -r '.agents | keys[]' "${AGENT_STATUS}"); do
        local status=$(jq -r ".agents[\"${agent}\"].status" "${AGENT_STATUS}")
        local workload=$(jq -r ".agents[\"${agent}\"].workload" "${AGENT_STATUS}")
        local last_heartbeat=$(jq -r ".agents[\"${agent}\"].lastHeartbeat // \"never\"" "${AGENT_STATUS}")
        local tasks=$(jq ".agents[\"${agent}\"].currentTasks | length" "${AGENT_STATUS}")
        
        local emoji="🟢"
        case "${status}" in
            idle) emoji="🟡" ;;
            busy) emoji="🟠" ;;
            error) emoji="🔴" ;;
            offline) emoji="⚫" ;;
        esac
        
        echo "${emoji} ${agent}: ${status} | ${tasks} tasks | workload: ${workload}"
        echo "   Last heartbeat: ${last_heartbeat}"
    done
}

# Main execution
main() {
    local action="${1:-}"
    
    case "${action}" in
        check)
            check_stale "${3:-${DEFAULT_THRESHOLD}}"
            ;;
        recover)
            recover_agent "${2}"
            ;;
        status)
            show_status
            ;;
        *)
            echo "Usage: $0 <action> [args]"
            echo ""
            echo "Actions:"
            echo "  check [--threshold-minutes N]  Check for stale agents"
            echo "  recover <agent>  Recover tasks from failed agent"
            echo "  status  Show recovery status"
            ;;
    esac
}

main "$@"