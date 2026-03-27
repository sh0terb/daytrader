#!/bin/bash
# on-demand-status.sh - Query agent status on demand
# Part of IMPL-010: Implement On-Demand Status Command
#
# Usage: ./on-demand-status.sh [agent] [format]
# Formats: summary, detailed, tasks, workload
#
# Triggers:
#   - "agent status"
#   - "show agent status"
#   - "what are the agents doing"
#   - "agent workload"

set -e

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
WORKSPACE="${SCRIPT_DIR}/../.."
AGENT_STATUS_FILE="${WORKSPACE}/memory/agent-status.json"
AGENT_CAPS_FILE="${WORKSPACE}/memory/agent-capabilities.json"
TASKS_FILE="${WORKSPACE}/tasks/tasks.md"

# Status emoji mapping
declare -A STATUS_EMOJI
STATUS_EMOJI["active"]="🟢"
STATUS_EMOJI["idle"]="🟡"
STATUS_EMOJI["busy"]="🟠"
STATUS_EMOJI["error"]="🔴"
STATUS_EMOJI["offline"]="⚫"

# Show summary of all agents
show_summary() {
    echo "## 🤖 Agent Status"
    echo ""
    
    if [[ ! -f "${AGENT_STATUS_FILE}" ]]; then
        echo "⚠️ Status file not found"
        return 1
    fi
    
    for agent in $(jq -r '.agents | keys[]' "${AGENT_STATUS_FILE}"); do
        local status=$(jq -r ".agents[\"${agent}\"].status" "${AGENT_STATUS_FILE}")
        local tasks=$(jq -r ".agents[\"${agent}\"].currentTasks | length" "${AGENT_STATUS_FILE}")
        local emoji="${STATUS_EMOJI[$status]:-⚪}"
        
        echo "${emoji} **${agent}**: ${status} (${tasks} tasks)"
    done
}

# Show detailed status for one agent
show_detailed() {
    local agent="$1"
    
    if [[ ! -f "${AGENT_STATUS_FILE}" ]]; then
        echo "⚠️ Status file not found"
        return 1
    fi
    
    if ! jq -e ".agents[\"${agent}\"]" "${AGENT_STATUS_FILE}" > /dev/null 2>&1; then
        echo "⚠️ Agent '${agent}' not found. Available agents:"
        jq -r '.agents | keys[]' "${AGENT_STATUS_FILE}"
        return 1
    fi
    
    local status=$(jq -r ".agents[\"${agent}\"].status" "${AGENT_STATUS_FILE}")
    local workload=$(jq -r ".agents[\"${agent}\"].workload" "${AGENT_STATUS_FILE}")
    local role=$(jq -r ".agents[\"${agent}\"].role" "${AGENT_STATUS_FILE}")
    local model=$(jq -r ".agents[\"${agent}\"].model" "${AGENT_STATUS_FILE}")
    local tasks=$(jq -r ".agents[\"${agent}\"].currentTasks" "${AGENT_STATUS_FILE}")
    local last_heartbeat=$(jq -r ".agents[\"${agent}\"].lastHeartbeat // \"never\"" "${AGENT_STATUS_FILE}")
    local emoji="${STATUS_EMOJI[$status]:-⚪}"
    
    echo "## ${emoji} ${agent}"
    echo ""
    echo "**Role:** ${role}"
    echo "**Status:** ${status}"
    echo "**Model:** ${model}"
    echo "**Workload:** ${workload}"
    echo "**Last Heartbeat:** ${last_heartbeat}"
    echo ""
    echo "**Current Tasks:**"
    if [[ "${tasks}" == "[]" ]]; then
        echo "  No active tasks"
    else
        echo "${tasks}" | jq -r '.[]' | while read task; do
            echo "  • ${task}"
        done
    fi
    
    # Show capabilities if available
    if [[ -f "${AGENT_CAPS_FILE}" ]]; then
        local caps=$(jq -r ".agents[\"${agent}\"].capabilities | map(.name) | join(\", \")" "${AGENT_CAPS_FILE}" 2>/dev/null)
        if [[ -n "${caps}" ]]; then
            echo ""
            echo "**Capabilities:** ${caps}"
        fi
    fi
}

# Show tasks for all agents
show_tasks() {
    echo "## 📋 Agent Tasks"
    echo ""
    
    if [[ ! -f "${AGENT_STATUS_FILE}" ]]; then
        echo "⚠️ Status file not found"
        return 1
    fi
    
    for agent in $(jq -r '.agents | keys[]' "${AGENT_STATUS_FILE}"); do
        local status=$(jq -r ".agents[\"${agent}\"].status" "${AGENT_STATUS_FILE}")
        local tasks=$(jq -r ".agents[\"${agent}\"].currentTasks" "${AGENT_STATUS_FILE}")
        local emoji="${STATUS_EMOJI[$status]:-⚪}"
        
        echo "${emoji} **${agent}:**"
        if [[ "${tasks}" == "[]" || "${tasks}" == "null" ]]; then
            echo "  No active tasks"
        else
            echo "${tasks}" | jq -r '.[]' | while read task; do
                echo "  • ${task}"
            done
        fi
        echo ""
    done
}

# Show workload for all agents
show_workload() {
    echo "## 📊 Agent Workload"
    echo ""
    
    if [[ ! -f "${AGENT_STATUS_FILE}" ]]; then
        echo "⚠️ Status file not found"
        return 1
    fi
    
    echo "| Agent | Status | Workload | Tasks |"
    echo "|-------|--------|----------|-------|"
    
    for agent in $(jq -r '.agents | keys[]' "${AGENT_STATUS_FILE}"); do
        local status=$(jq -r ".agents[\"${agent}\"].status" "${AGENT_STATUS_FILE}")
        local workload=$(jq -r ".agents[\"${agent}\"].workload" "${AGENT_STATUS_FILE}")
        local tasks=$(jq -r ".agents[\"${agent}\"].currentTasks | length" "${AGENT_STATUS_FILE}")
        local emoji="${STATUS_EMOJI[$status]:-⚪}"
        
        echo "| ${emoji} ${agent} | ${status} | ${workload} | ${tasks} |"
    done
    
    echo ""
    
    # Workload bar visualization
    echo "**Workload Distribution:**"
    for agent in $(jq -r '.agents | keys[]' "${AGENT_STATUS_FILE}"); do
        local workload=$(jq -r ".agents[\"${agent}\"].workload" "${AGENT_STATUS_FILE}")
        local filled=$(echo "${workload} * 10" | bc | cut -d. -f1)
        local empty=$((10 - filled))
        
        echo -n "${agent}: ["
        for i in $(seq 1 ${filled}); do echo -n "█"; done
        for i in $(seq 1 ${empty}); do echo -n "░"; done
        echo "] ${workload}"
    done
}

# Main execution
main() {
    local agent="${1:-summary}"
    local format="${2:-summary}"
    
    # Check if first arg is a format keyword
    case "${agent}" in
        summary|--summary)
            show_summary
            ;;
        tasks|--tasks)
            show_tasks
            ;;
        workload|--workload)
            show_workload
            ;;
        detailed|--detailed)
            show_detailed "${format}"
            ;;
        *)
            # Assume it's an agent name
            show_detailed "${agent}"
            ;;
    esac
}

main "$@"