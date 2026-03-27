#!/bin/bash
# discord-status-formatter.sh - Format agent status for Discord
# Part of IMPL-008: Create Discord Status Formatter
#
# Usage: ./discord-status-formatter.sh [agent] [format]
# Formats: summary, detailed, compact
#
# Example:
#   ./discord-status-formatter.sh --summary
#   ./discord-status-formatter.sh geoffrey detailed

set -e

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
WORKSPACE="${SCRIPT_DIR}/../.."
AGENT_STATUS_FILE="${WORKSPACE}/memory/agent-status.json"

# Status emoji mapping
declare -A STATUS_EMOJI
STATUS_EMOJI["active"]="🟢"
STATUS_EMOJI["idle"]="🟡"
STATUS_EMOJI["busy"]="🟠"
STATUS_EMOJI["error"]="🔴"
STATUS_EMOJI["offline"]="⚫"
STATUS_EMOJI["pending_assignment"]="🔵"

# Format summary for all agents
format_summary() {
    echo "## 🤖 Agent Status Summary"
    echo "**Updated:** $(date '+%Y-%m-%d %H:%M UTC')"
    echo ""
    
    if [[ ! -f "${AGENT_STATUS_FILE}" ]]; then
        echo "⚠️ Status file not found"
        return 1
    fi
    
    for agent in $(jq -r '.agents | keys[]' "${AGENT_STATUS_FILE}"); do
        local status=$(jq -r ".agents[\"${agent}\"].status" "${AGENT_STATUS_FILE}")
        local workload=$(jq -r ".agents[\"${agent}\"].workload" "${AGENT_STATUS_FILE}")
        local tasks=$(jq -r ".agents[\"${agent}\"].currentTasks | length" "${AGENT_STATUS_FILE}")
        local emoji="${STATUS_EMOJI[$status]:-⚪}"
        
        echo "${emoji} **${agent}**: ${status} | ${tasks} tasks | workload: ${workload}"
    done
}

# Format detailed status for one agent
format_detailed() {
    local agent="$1"
    
    if [[ ! -f "${AGENT_STATUS_FILE}" ]]; then
        echo "⚠️ Status file not found"
        return 1
    fi
    
    if ! jq -e ".agents[\"${agent}\"]" "${AGENT_STATUS_FILE}" > /dev/null 2>&1; then
        echo "⚠️ Agent ${agent} not found"
        return 1
    fi
    
    local status=$(jq -r ".agents[\"${agent}\"].status" "${AGENT_STATUS_FILE}")
    local workload=$(jq -r ".agents[\"${agent}\"].workload" "${AGENT_STATUS_FILE}")
    local role=$(jq -r ".agents[\"${agent}\"].role" "${AGENT_STATUS_FILE}")
    local model=$(jq -r ".agents[\"${agent}\"].model" "${AGENT_STATUS_FILE}")
    local tasks=$(jq -r ".agents[\"${agent}\"].currentTasks" "${AGENT_STATUS_FILE}")
    local last_heartbeat=$(jq -r ".agents[\"${agent}\"].lastHeartbeat // \"never\"" "${AGENT_STATUS_FILE}")
    local capabilities=$(jq -r ".agents[\"${agent}\"].capabilities | join(\", \")" "${AGENT_STATUS_FILE}")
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
    echo "\`\`\`json"
    echo "${tasks}"
    echo "\`\`\`"
    echo ""
    echo "**Capabilities:** ${capabilities}"
}

# Format compact (single line per agent)
format_compact() {
    if [[ ! -f "${AGENT_STATUS_FILE}" ]]; then
        echo "⚠️ Status file not found"
        return 1
    fi
    
    for agent in $(jq -r '.agents | keys[]' "${AGENT_STATUS_FILE}"); do
        local status=$(jq -r ".agents[\"${agent}\"].status" "${AGENT_STATUS_FILE}")
        local tasks=$(jq -r ".agents[\"${agent}\"].currentTasks | length" "${AGENT_STATUS_FILE}")
        local emoji="${STATUS_EMOJI[$status]:-⚪}"
        
        echo "${emoji} ${agent}: ${status} (${tasks} tasks)"
    done
}

# Format for hourly summary
format_hourly() {
    echo "## ⏰ Hourly Agent Summary"
    echo "**Time:** $(date '+%Y-%m-%d %H:%M UTC')"
    echo ""
    
    if [[ ! -f "${AGENT_STATUS_FILE}" ]]; then
        echo "⚠️ Status file not found"
        return 1
    fi
    
    local active_count=0
    local idle_count=0
    local total_tasks=0
    
    for agent in $(jq -r '.agents | keys[]' "${AGENT_STATUS_FILE}"); do
        local status=$(jq -r ".agents[\"${agent}\"].status" "${AGENT_STATUS_FILE}")
        local tasks=$(jq -r ".agents[\"${agent}\"].currentTasks | length" "${AGENT_STATUS_FILE}")
        local emoji="${STATUS_EMOJI[$status]:-⚪}"
        
        echo "${emoji} ${agent}: ${status} (${tasks} tasks)"
        
        case "${status}" in
            active|busy) ((active_count++)) ;;
            idle) ((idle_count++)) ;;
        esac
        ((total_tasks += tasks))
    done
    
    echo ""
    echo "---"
    echo "📊 **Stats:** ${active_count} active | ${idle_count} idle | ${total_tasks} total tasks"
}

# Main execution
main() {
    local agent="${1:---summary}"
    local format="${2:-summary}"
    
    case "${agent}" in
        --summary)
            format_summary
            ;;
        --hourly)
            format_hourly
            ;;
        --compact)
            format_compact
            ;;
        *)
            case "${format}" in
                detailed)
                    format_detailed "${agent}"
                    ;;
                compact)
                    format_compact
                    ;;
                *)
                    format_detailed "${agent}"
                    ;;
            esac
            ;;
    esac
}

main "$@"