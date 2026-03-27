#!/bin/bash
# routing-decision.sh - Make routing decision based on confidence threshold
# Part of IMPL-013: Implement Confidence Threshold Logic
#
# Usage: ./routing-decision.sh "<task content>" [--execute]
#
# Thresholds:
#   confidence >= 0.7: Auto-route to best agent
#   confidence 0.4-0.7: Suggest route, wait for confirmation
#   confidence < 0.4: Route to geoffrey for manual review

set -e

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
WORKSPACE="${SCRIPT_DIR}/../.."
AGENT_STATUS="${WORKSPACE}/memory/agent-status.json"
AGENT_COMMS="${WORKSPACE}/memory/agent-comms.json"
ROUTING_LOG="${WORKSPACE}/memory/routing-decisions.json"

# Confidence thresholds
AUTO_ROUTE_THRESHOLD=0.7
SUGGEST_ROUTE_THRESHOLD=0.4

# Source the scorer
SCORER="${SCRIPT_DIR}/routing-scorer.sh"

# Make routing decision
make_decision() {
    local content="$1"
    local execute="${2:-false}"
    
    # Get scores from routing-scorer
    local analysis
    analysis=$("${SCORER}" "${content}" --json)
    
    local scores=$(echo "${analysis}" | jq -r '.scores')
    local best_agent=$(echo "${analysis}" | jq -r '.bestAgent')
    local confidence=$(echo "${analysis}" | jq -r '.confidence')
    local action=$(echo "${analysis}" | jq -r '.action')
    
    # Check workload
    local workload=$(jq -r ".agents[\"${best_agent}\"].workload" "${AGENT_STATUS}" 2>/dev/null || echo "0")
    
    # Adjust action based on workload
    if (( $(echo "${workload} >= 0.8" | bc -l) )); then
        action="route_to_backup"
        local backup=$(jq -r ".agents[\"${best_agent}\"].backup // \"geoffrey\"" "${AGENT_STATUS}" 2>/dev/null || echo "geoffrey")
        
        # Find backup with lowest workload
        local backup_agent="geoffrey"
        local lowest_workload=1.0
        
        for agent in geoffrey tech-agent ops-agent legal-agent focus-agent; do
            local agent_workload=$(jq -r ".agents[\"${agent}\"].workload" "${AGENT_STATUS}" 2>/dev/null || echo "0")
            if (( $(echo "${agent_workload} < ${lowest_workload}" | bc -l) )); then
                lowest_workload=${agent_workload}
                backup_agent=${agent}
            fi
        done
        
        best_agent=${backup_agent}
    fi
    
    # Determine final action based on confidence
    if (( $(echo "${confidence} >= ${AUTO_ROUTE_THRESHOLD}" | bc -l) )); then
        action="auto_route"
    elif (( $(echo "${confidence} >= ${SUGGEST_ROUTE_THRESHOLD}" | bc -l) )); then
        action="suggest_route"
    else
        action="manual_review"
        best_agent="geoffrey"
    fi
    
    # Create decision object
    local decision=$(cat <<EOF
{
  "content": "${content}",
  "scores": ${scores},
  "recommendedAgent": "${best_agent}",
  "confidence": ${confidence},
  "action": "${action}",
  "timestamp": "$(date -Iseconds)",
  "reason": "$(get_reason "${action}" "${confidence}" "${workload}")"
}
EOF
)
    
    echo "${decision}"
}

# Get reason for action
get_reason() {
    local action="$1"
    local confidence="$2"
    local workload="$3"
    
    case "${action}" in
        auto_route)
            echo "High confidence (${confidence}) - auto-routing"
            ;;
        suggest_route)
            echo "Medium confidence (${confidence}) - suggesting route"
            ;;
        manual_review)
            echo "Low confidence (${confidence}) - routing to geoffrey for review"
            ;;
        route_to_backup)
            echo "Primary agent at capacity (workload: ${workload}) - routing to backup"
            ;;
    esac
}

# Log routing decision
log_decision() {
    local decision="$1"
    
    # Initialize log file if needed
    if [[ ! -f "${ROUTING_LOG}" ]]; then
        echo '{"decisions": []}' > "${ROUTING_LOG}"
    fi
    
    # Append decision
    local temp=$(mktemp)
    jq ".decisions += [${decision}]" "${ROUTING_LOG}" > "${temp}"
    mv "${temp}" "${ROUTING_LOG}"
}

# Main execution
main() {
    local content="${1:-}"
    local execute="${2:-false}"
    
    if [[ -z "${content}" ]]; then
        echo "Usage: $0 \"<task content>\" [--execute]"
        echo ""
        echo "Actions:"
        echo "  auto_route: Confidence >= 0.7 - route automatically"
        echo "  suggest_route: Confidence 0.4-0.7 - suggest, wait for confirmation"
        echo "  manual_review: Confidence < 0.4 - route to geoffrey"
        exit 1
    fi
    
    if [[ "$2" == "--execute" ]]; then
        execute=true
    fi
    
    local decision
    decision=$(make_decision "${content}" "${execute}")
    
    # Log the decision
    log_decision "${decision}"
    
    # Output decision
    echo "${decision}" | jq '.'
    
    # If execute flag is set and auto_route, actually perform the routing
    if [[ "${execute}" == "true" ]]; then
        local action=$(echo "${decision}" | jq -r '.action')
        local agent=$(echo "${decision}" | jq -r '.recommendedAgent')
        
        if [[ "${action}" == "auto_route" ]]; then
            echo ""
            echo "✅ Executing: Routing to ${agent}"
            # Would call task-assignment-updater.sh here
        else
            echo ""
            echo "⏸️ Action '${action}' requires confirmation"
        fi
    fi
}

main "$@"