#!/bin/bash
# weight-adjuster.sh - Adjust routing weights based on feedback
# Part of IMPL-020: Implement Routing Weight Adjustment
#
# Usage: ./weight-adjuster.sh <agent> <keyword> <adjustment>
#        ./weight-adjuster.sh --show-weights [<agent>]
#        ./weight-adjuster.sh --reset [<agent>]
#
# Adjustment can be:
#   +0.1, -0.1, or explicit value

set -e

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
WORKSPACE="${SCRIPT_DIR}/../.."
ROUTING_CORRECTIONS="${WORKSPACE}/memory/routing-corrections.json"

# Show current weights
show_weights() {
    local agent="${1:-}"
    
    if [[ -n "${agent}" ]]; then
        echo "## Learned Weights for ${agent}"
        jq -r ".learnedWeights[\"${agent}\"] | to_entries | sort_by(-.value) | .[] | \"\(.key): \(.value)\"" "${ROUTING_CORRECTIONS}"
    else
        echo "## All Learned Weights"
        for a in $(jq -r '.learnedWeights | keys[]' "${ROUTING_CORRECTIONS}"); do
            echo ""
            echo "### ${a}"
            jq -r ".learnedWeights[\"${a}\"] | to_entries | sort_by(-.value) | .[] | \"  \(.key): \(.value)\"" "${ROUTING_CORRECTIONS}"
        done
    fi
}

# Reset weights to default
reset_weights() {
    local agent="${1:-}"
    
    local temp_file=$(mktemp)
    
    if [[ -n "${agent}" ]]; then
        # Reset specific agent
        for keyword in $(jq -r ".learnedWeights[\"${agent}\"] | keys[]" "${ROUTING_CORRECTIONS}"); do
            jq ".learnedWeights[\"${agent}\"][\"${keyword}\"] = 1.0" "${ROUTING_CORRECTIONS}" > "${temp_file}"
            mv "${temp_file}" "${ROUTING_CORRECTIONS}"
        done
        echo "✅ Reset weights for ${agent}"
    else
        # Reset all
        for a in $(jq -r '.learnedWeights | keys[]' "${ROUTING_CORRECTIONS}"); do
            for keyword in $(jq -r ".learnedWeights[\"${a}\"] | keys[]" "${ROUTING_CORRECTIONS}"); do
                jq ".learnedWeights[\"${a}\"][\"${keyword}\"] = 1.0" "${ROUTING_CORRECTIONS}" > "${temp_file}"
                mv "${temp_file}" "${ROUTING_CORRECTIONS}"
            done
        done
        echo "✅ Reset all weights to 1.0"
    fi
}

# Adjust single weight
adjust_weight() {
    local agent="$1"
    local keyword="$2"
    local adjustment="$3"
    
    # Check if agent exists
    if ! jq -e ".learnedWeights[\"${agent}\"]" "${ROUTING_CORRECTIONS}" > /dev/null 2>&1; then
        echo "❌ Agent '${agent}' not found in routing corrections"
        return 1
    fi
    
    # Initialize keyword if not exists
    if ! jq -e ".learnedWeights[\"${agent}\"][\"${keyword}\"]" "${ROUTING_CORRECTIONS}" > /dev/null 2>&1; then
        local temp_file=$(mktemp)
        jq ".learnedWeights[\"${agent}\"][\"${keyword}\"] = 1.0" "${ROUTING_CORRECTIONS}" > "${temp_file}"
        mv "${temp_file}" "${ROUTING_CORRECTIONS}"
    fi
    
    # Get current weight
    local current=$(jq -r ".learnedWeights[\"${agent}\"][\"${keyword}\"]" "${ROUTING_CORRECTIONS}")
    
    # Calculate new weight
    local new_weight
    if [[ "${adjustment}" == +* ]]; then
        new_weight=$(echo "${current} + ${adjustment:1}" | bc)
    elif [[ "${adjustment}" == -* ]]; then
        new_weight=$(echo "${current} ${adjustment}" | bc)
    else
        new_weight=${adjustment}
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
    
    # Update
    local temp_file=$(mktemp)
    jq ".learnedWeights[\"${agent}\"][\"${keyword}\"] = ${new_weight} | .lastUpdated = \"$(date -Iseconds)\"" \
        "${ROUTING_CORRECTIONS}" > "${temp_file}"
    mv "${temp_file}" "${ROUTING_CORRECTIONS}"
    
    echo "✅ Updated ${agent}/${keyword}: ${current} → ${new_weight}"
}

# Show statistics
show_stats() {
    echo "## Routing Weight Statistics"
    echo ""
    
    local total_corrections=$(jq '.corrections | length' "${ROUTING_CORRECTIONS}")
    local explicit=$(jq '[.corrections[] | select(.correctionType == "explicit")] | length' "${ROUTING_CORRECTIONS}")
    local implicit=$(jq '[.corrections[] | select(.correctionType == "implicit")] | length' "${ROUTING_CORRECTIONS}")
    
    echo "**Total Corrections:** ${total_corrections}"
    echo "**Explicit:** ${explicit}"
    echo "**Implicit:** ${implicit}"
    echo ""
    
    # Show most adjusted keywords
    echo "**Most Adjusted Keywords:**"
    for agent in $(jq -r '.learnedWeights | keys[]' "${ROUTING_CORRECTIONS}"); do
        local max=$(jq -r ".learnedWeights[\"${agent}\"] | to_entries | max_by(.value)" "${ROUTING_CORRECTIONS}")
        local min=$(jq -r ".learnedWeights[\"${agent}\"] | to_entries | min_by(.value)" "${ROUTING_CORRECTIONS}")
        echo "  ${agent}: max=$(echo ${max} | jq -r '.key + ":" + (.value|tostring)'), min=$(echo ${min} | jq -r '.key + ":" + (.value|tostring)')"
    done
}

# Main execution
main() {
    local action="${1:-}"
    
    case "${action}" in
        --show-weights)
            show_weights "${2:-}"
            ;;
        --reset)
            reset_weights "${2:-}"
            ;;
        --stats)
            show_stats
            ;;
        *)
            if [[ -n "${action}" && -n "${2}" && -n "${3}" ]]; then
                adjust_weight "${action}" "${2}" "${3}"
            else
                echo "Usage: $0 <agent> <keyword> <adjustment>"
                echo "       $0 --show-weights [<agent>]"
                echo "       $0 --reset [<agent>]"
                echo "       $0 --stats"
                echo ""
                echo "Examples:"
                echo "  $0 tech-agent server +0.1"
                echo "  $0 tech-agent debug -0.2"
                echo "  $0 --show-weights tech-agent"
                echo "  $0 --stats"
            fi
            ;;
    esac
}

main "$@"