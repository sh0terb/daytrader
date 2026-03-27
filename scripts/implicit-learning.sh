#!/bin/bash
# implicit-learning.sh - Learn from manual task reassignments
# Part of IMPL-019: Implement Implicit Learning from Manual Reassignments
#
# Usage: ./implicit-learning.sh <task-id> <new-agent> <old-agent>
#
# This script is called when a task is manually reassigned to detect patterns
# and improve routing decisions over time.

set -e

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
WORKSPACE="${SCRIPT_DIR}/../.."
ROUTING_CORRECTIONS="${WORKSPACE}/memory/routing-corrections.json"
AGENT_CAPS="${WORKSPACE}/memory/agent-capabilities.json"
TASKS_FILE="${WORKSPACE}/tasks/tasks.md"

# Learn from manual reassignment
learn_from_reassignment() {
    local task_id="$1"
    local new_agent="$2"
    local old_agent="$3"
    
    # Get task content for keyword analysis
    local task_content=$(grep -A 10 "### ${task_id}:" "${TASKS_FILE}" 2>/dev/null | head -20 || echo "")
    
    if [[ -z "${task_content}" ]]; then
        echo "Warning: Could not find task content for ${task_id}"
        return 1
    fi
    
    # Extract keywords from task content
    local keywords=$("${SCRIPT_DIR}/keyword-extractor.sh" "${task_content}" 2>/dev/null | jq -r '.keywords[].keyword' || echo "")
    
    if [[ -z "${keywords}" ]]; then
        echo "No keywords found for learning"
        return 0
    fi
    
    # Log the correction
    log_correction "${task_id}" "${new_agent}" "${old_agent}" "${keywords}"
    
    # Adjust weights for both agents
    # Decrease weights for old agent (wrong routing)
    # Increase weights for new agent (correct routing)
    for keyword in ${keywords}; do
        adjust_weight "${old_agent}" "${keyword}" "-0.1"
        adjust_weight "${new_agent}" "${keyword}" "+0.1"
    done
    
    echo "✅ Learned from reassignment: ${task_id} from ${old_agent} to ${new_agent}"
    echo "   Keywords affected: ${keywords}"
}

# Log correction for audit trail
log_correction() {
    local task_id="$1"
    local new_agent="$2"
    local old_agent="$3"
    local keywords="$4"
    
    local temp_file=$(mktemp)
    
    local correction=$(cat <<EOF
{
  "taskId": "${task_id}",
  "fromAgent": "${old_agent}",
  "toAgent": "${new_agent}",
  "correctionType": "implicit",
  "keywords": "$(echo ${keywords} | tr '\n' ',')",
  "timestamp": "$(date -Iseconds)",
  "source": "manual_reassignment"
}
EOF
)
    
    jq ".corrections += [${correction}] | .lastUpdated = \"$(date -Iseconds)\"" \
        "${ROUTING_CORRECTIONS}" > "${temp_file}"
    mv "${temp_file}" "${ROUTING_CORRECTIONS}"
}

# Adjust weight for a keyword
adjust_weight() {
    local agent="$1"
    local keyword="$2"
    local delta="$3"
    
    # Check if agent has this keyword
    if ! jq -e ".learnedWeights[\"${agent}\"][\"${keyword}\"]" "${ROUTING_CORRECTIONS}" > /dev/null 2>&1; then
        # Initialize if not exists
        local temp_file=$(mktemp)
        jq ".learnedWeights[\"${agent}\"][\"${keyword}\"] = 1.0" "${ROUTING_CORRECTIONS}" > "${temp_file}"
        mv "${temp_file}" "${ROUTING_CORRECTIONS}"
    fi
    
    # Get current weight
    local current=$(jq -r ".learnedWeights[\"${agent}\"][\"${keyword}\"]" "${ROUTING_CORRECTIONS}")
    
    # Calculate new weight
    local new_weight
    if [[ "${delta}" == +* ]]; then
        new_weight=$(echo "${current} + ${delta:1}" | bc)
    else
        new_weight=$(echo "${current} ${delta}" | bc)
    fi
    
    # Clamp to bounds
    local min_weight=$(jq -r '.metadata.minWeight' "${ROUTING_CORRECTIONS}")
    local max_weight=$(jq -r '.metadata.maxWeight' "${ROUTING_CORRECTIONS}")
    
    if (( $(echo "${new_weight} < ${min_weight}" | bc -l) )); then
        new_weight=${min_weight}
    fi
    if (( $(echo "${new_weight} > ${max_weight}" | bc -l) )); then
        new_weight=${max_weight}
    fi
    
    # Update weight
    local temp_file=$(mktemp)
    jq ".learnedWeights[\"${agent}\"][\"${keyword}\"] = ${new_weight}" \
        "${ROUTING_CORRECTIONS}" > "${temp_file}"
    mv "${temp_file}" "${ROUTING_CORRECTIONS}"
}

# Detect manual reassignment from tasks.md
detect_reassignments() {
    # This would be called periodically to scan for manual changes
    # For now, it's triggered explicitly
    
    echo "Detecting manual reassignments..."
    
    # Compare current assignments with last known state
    # This is a placeholder for a more sophisticated detection mechanism
}

# Main execution
main() {
    local task_id="${1:-}"
    local new_agent="${2:-}"
    local old_agent="${3:-}"
    
    if [[ -z "${task_id}" || -z "${new_agent}" ]]; then
        echo "Usage: $0 <task-id> <new-agent> [<old-agent>]"
        echo ""
        echo "Detects manual reassignments and adjusts routing weights for learning."
        echo ""
        echo "Example:"
        echo "  $0 TASK-001 tech-agent geoffrey"
        exit 1
    fi
    
    learn_from_reassignment "${task_id}" "${new_agent}" "${old_agent}"
}

main "$@"