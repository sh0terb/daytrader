#!/bin/bash
# heartbeat-update.sh - Update agent status on heartbeat
# Part of IMPL-007: Implement Heartbeat Status Update
#
# Usage: ./heartbeat-update.sh <agent> [status]
# Status: active, idle, busy, error
#
# Example:
#   ./heartbeat-update.sh geoffrey active
#   ./heartbeat-update.sh tech-agent busy

set -e

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
WORKSPACE="${SCRIPT_DIR}/../.."
AGENT_STATUS_FILE="${WORKSPACE}/memory/agent-status.json"

# Update agent heartbeat
update_heartbeat() {
    local agent="$1"
    local status="${2:-active}"
    
    if [[ ! -f "${AGENT_STATUS_FILE}" ]]; then
        echo "Error: agent-status.json not found"
        return 1
    fi
    
    # Check if agent exists
    if ! jq -e ".agents[\"${agent}\"]" "${AGENT_STATUS_FILE}" > /dev/null 2>&1; then
        echo "Error: Agent ${agent} not found in agent-status.json"
        return 1
    fi
    
    # Update heartbeat and status
    local temp_file=$(mktemp)
    jq ".agents[\"${agent}\"].lastHeartbeat = \"$(date -Iseconds)\" | \
       .agents[\"${agent}\"].status = \"${status}\" | \
       .lastUpdated = \"$(date -Iseconds)\"" \
        "${AGENT_STATUS_FILE}" > "${temp_file}"
    mv "${temp_file}" "${AGENT_STATUS_FILE}"
    
    local current_task
    current_task=$(jq -r ".agents[\"${agent}\"].currentTasks[0] // \"none\"" "${AGENT_STATUS_FILE}")
    local workload
    workload=$(jq -r ".agents[\"${agent}\"].workload" "${AGENT_STATUS_FILE}")
    
    echo "Heartbeat updated for ${agent}: status=${status}, task=${current_task}, workload=${workload}"
}

# Check for stale agents (no heartbeat in X minutes)
check_stale_agents() {
    local threshold_minutes="${1:-5}"
    local now=$(date +%s)
    local alerts=""
    
    if [[ ! -f "${AGENT_STATUS_FILE}" ]]; then
        echo "Error: agent-status.json not found"
        return 1
    fi
    
    # Check each agent
    for agent in $(jq -r '.agents | keys[]' "${AGENT_STATUS_FILE}"); do
        local last_heartbeat
        last_heartbeat=$(jq -r ".agents[\"${agent}\"].lastHeartbeat // \"1970-01-01T00:00:00Z\"" "${AGENT_STATUS_FILE}")
        
        # Convert to epoch
        local heartbeat_epoch=$(date -d "${last_heartbeat}" +%s 2>/dev/null || echo 0)
        local diff=$(( (now - heartbeat_epoch) / 60 ))
        
        if [[ ${diff} -gt ${threshold_minutes} ]]; then
            alerts+="⚠️ ${agent}: No heartbeat for ${diff} minutes\n"
            
            # Update status to offline if no heartbeat for 2x threshold
            if [[ ${diff} -gt $((threshold_minutes * 2)) ]]; then
                local temp_file=$(mktemp)
                jq ".agents[\"${agent}\"].status = \"offline\"" "${AGENT_STATUS_FILE}" > "${temp_file}"
                mv "${temp_file}" "${AGENT_STATUS_FILE}"
                alerts+="🔴 ${agent}: Marked as offline\n"
            fi
        fi
    done
    
    if [[ -n "${alerts}" ]]; then
        echo -e "${alerts}"
        return 1
    else
        echo "All agents healthy"
        return 0
    fi
}

# Main execution
main() {
    local agent="${1}"
    local status="${2:-active}"
    
    if [[ -z "${agent}" ]]; then
        echo "Usage: $0 <agent> [status]"
        echo "       $0 --check-stale [minutes]"
        echo "Status: active, idle, busy, error, offline"
        exit 1
    fi
    
    if [[ "${agent}" == "--check-stale" ]]; then
        check_stale_agents "${status:-5}"
    else
        update_heartbeat "${agent}" "${status}"
    fi
}

main "$@"