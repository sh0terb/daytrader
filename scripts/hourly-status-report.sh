#!/bin/bash
# hourly-status-report.sh - Generate and send hourly status summary to Discord
# Part of IMPL-009: Implement Hourly Status Summary
#
# Usage: ./hourly-status-report.sh [--dry-run]
#
# Cron: 0 * * * * /path/to/hourly-status-report.sh
#
# Discord channel: #bot-status (1465473118546890783)

set -e

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
WORKSPACE="${SCRIPT_DIR}/../.."
AGENT_STATUS_FILE="${WORKSPACE}/memory/agent-status.json"
DISCORD_CHANNEL="1465473118546890783"  # #bot-status

# Source the formatter
source "${SCRIPT_DIR}/discord-status-formatter.sh" 2>/dev/null || true

# Generate hourly summary
generate_summary() {
    local timestamp=$(date '+%Y-%m-%d %H:%M UTC')
    
    echo "## ⏰ Hourly Agent Summary"
    echo "**Time:** ${timestamp}"
    echo ""
    
    if [[ ! -f "${AGENT_STATUS_FILE}" ]]; then
        echo "⚠️ Status file not found"
        return 1
    fi
    
    local active_count=0
    local idle_count=0
    local busy_count=0
    local total_tasks=0
    
    # Status emoji mapping
    declare -A STATUS_EMOJI
    STATUS_EMOJI["active"]="🟢"
    STATUS_EMOJI["idle"]="🟡"
    STATUS_EMOJI["busy"]="🟠"
    STATUS_EMOJI["error"]="🔴"
    STATUS_EMOJI["offline"]="⚫"
    
    for agent in $(jq -r '.agents | keys[]' "${AGENT_STATUS_FILE}"); do
        local status=$(jq -r ".agents[\"${agent}\"].status" "${AGENT_STATUS_FILE}")
        local workload=$(jq -r ".agents[\"${agent}\"].workload" "${AGENT_STATUS_FILE}")
        local tasks=$(jq -r ".agents[\"${agent}\"].currentTasks | length" "${AGENT_STATUS_FILE}")
        local role=$(jq -r ".agents[\"${agent}\"].role" "${AGENT_STATUS_FILE}")
        local emoji="${STATUS_EMOJI[$status]:-⚪}"
        
        # Get first task if any
        local current_task="none"
        if [[ "${tasks}" -gt 0 ]]; then
            current_task=$(jq -r ".agents[\"${agent}\"].currentTasks[0]" "${AGENT_STATUS_FILE}")
        fi
        
        echo "${emoji} **${agent}** (${role})"
        echo "   Status: ${status} | Tasks: ${tasks} | Workload: ${workload}"
        if [[ "${current_task}" != "none" ]]; then
            echo "   Current: ${current_task}"
        fi
        echo ""
        
        case "${status}" in
            active) ((active_count++)) ;;
            busy) ((busy_count++)) ;;
            idle) ((idle_count++)) ;;
        esac
        ((total_tasks += tasks))
    done
    
    echo "---"
    echo "📊 **Summary:** ${active_count} active | ${busy_count} busy | ${idle_count} idle | ${total_tasks} total tasks"
}

# Send to Discord via message tool
send_to_discord() {
    local message="$1"
    
    # Use openclaw message tool if available
    if command -v openclaw &> /dev/null; then
        openclaw discord send --channel "${DISCORD_CHANNEL}" --message "${message}" 2>/dev/null && return 0
    fi
    
    # Fallback: output for manual sending
    echo "=== DISCORD MESSAGE ==="
    echo "Channel: #bot-status (${DISCORD_CHANNEL})"
    echo ""
    echo "${message}"
    echo "=== END MESSAGE ==="
}

# Main execution
main() {
    local dry_run=false
    
    if [[ "$1" == "--dry-run" ]]; then
        dry_run=true
    fi
    
    local summary
    summary=$(generate_summary)
    
    if [[ "${dry_run}" == "true" ]]; then
        echo "${summary}"
    else
        send_to_discord "${summary}"
    fi
}

main "$@"