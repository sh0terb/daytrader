#!/bin/bash
# routing-scorer.sh - Score agents based on keyword matches
# Part of IMPL-012: Create Keyword-to-Agent Scoring Algorithm
#
# Usage: ./routing-scorer.sh "<task content>" [--json]
# Output: Agent scores with routing recommendation

set -e

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
WORKSPACE="${SCRIPT_DIR}/../.."
AGENT_STATUS="${WORKSPACE}/memory/agent-status.json"
AGENT_CAPS="${WORKSPACE}/memory/agent-capabilities.json"

# Category to agent mapping
declare -A CATEGORY_AGENTS
CATEGORY_AGENTS["tech"]="tech-agent"
CATEGORY_AGENTS["legal"]="legal-agent"
CATEGORY_AGENTS["ops"]="ops-agent"
CATEGORY_AGENTS["coord"]="geoffrey"
CATEGORY_AGENTS["focus"]="focus-agent"

# Agent backup mapping
declare -A AGENT_BACKUP
AGENT_BACKUP["tech-agent"]="geoffrey"
AGENT_BACKUP["legal-agent"]="geoffrey"
AGENT_BACKUP["ops-agent"]="geoffrey"
AGENT_BACKUP["focus-agent"]="geoffrey"
AGENT_BACKUP["geoffrey"]="tech-agent"

# Score agents based on keywords
score_agents() {
    local content="$1"
    local scores="{}"
    
    # Initialize scores for all agents
    for agent in $(jq -r '.agents | keys[]' "${AGENT_STATUS}" 2>/dev/null); do
        scores=$(echo "${scores}" | jq ". + {\"${agent}\": 0}")
    done
    
    # Normalize content
    local normalized=$(echo "${content}" | tr '[:upper:]' '[:lower:]')
    
    # Score based on keyword matches
    # Tech keywords
    for keyword in server docker deploy kubernetes code bug fix debug api database sql infrastructure devops; do
        if [[ "${normalized}" == *"${keyword}"* ]]; then
            local current=$(echo "${scores}" | jq -r '.["tech-agent"]')
            scores=$(echo "${scores}" | jq ".[\"tech-agent\"] = ${current} + 3")
        fi
    done
    
    # Legal keywords
    for keyword in case client motion brief legal court precedent statute regulation filing deposition discovery; do
        if [[ "${normalized}" == *"${keyword}"* ]]; then
            local current=$(echo "${scores}" | jq -r '.["legal-agent"]')
            scores=$(echo "${scores}" | jq ".[\"legal-agent\"] = ${current} + 3")
        fi
    done
    
    # Ops keywords
    for keyword in invoice budget payment finance vendor contract procurement compliance hr hiring; do
        if [[ "${normalized}" == *"${keyword}"* ]]; then
            local current=$(echo "${scores}" | jq -r '.["ops-agent"]')
            scores=$(echo "${scores}" | jq ".[\"ops-agent\"] = ${current} + 3")
        fi
    done
    
    # Coordination keywords
    for keyword in calendar schedule meeting appointment status monitor coordinate assign route; do
        if [[ "${normalized}" == *"${keyword}"* ]]; then
            local current=$(echo "${scores}" | jq -r '.["geoffrey"]')
            scores=$(echo "${scores}" | jq ".[\"geoffrey\"] = ${current} + 3")
        fi
    done
    
    # Focus keywords
    for keyword in focus adhd productivity accountability habit routine distraction; do
        if [[ "${normalized}" == *"${keyword}"* ]]; then
            local current=$(echo "${scores}" | jq -r '.["focus-agent"]')
            scores=$(echo "${scores}" | jq ".[\"focus-agent\"] = ${current} + 3")
        fi
    done
    
    echo "${scores}"
}

# Get best agent based on scores and workload
get_best_agent() {
    local scores="$1"
    local best_agent=""
    local best_score=0
    
    for agent in $(echo "${scores}" | jq -r 'keys[]'); do
        local score=$(echo "${scores}" | jq -r ".[\"${agent}\"]")
        local workload=$(jq -r ".agents[\"${agent}\"].workload" "${AGENT_STATUS}" 2>/dev/null || echo "0")
        
        # Skip if workload >= 0.8
        if (( $(echo "${workload} >= 0.8" | bc -l) )); then
            continue
        fi
        
        # Adjust score by available capacity
        local capacity=$(echo "1 - ${workload}" | bc)
        local adjusted_score=$(echo "${score} * ${capacity}" | bc)
        
        if (( $(echo "${adjusted_score} > ${best_score}" | bc -l) )); then
            best_score=${adjusted_score}
            best_agent=${agent}
        fi
    done
    
    # If no good match, default to geoffrey
    if [[ -z "${best_agent}" ]]; then
        best_agent="geoffrey"
    fi
    
    echo "${best_agent}"
}

# Calculate confidence
calculate_confidence() {
    local scores="$1"
    local best_agent="$2"
    
    local best_score=$(echo "${scores}" | jq -r ".[\"${best_agent}\"]")
    local second_best=0
    
    for agent in $(echo "${scores}" | jq -r 'keys[]'); do
        if [[ "${agent}" != "${best_agent}" ]]; then
            local score=$(echo "${scores}" | jq -r ".[\"${agent}\"]")
            if (( $(echo "${score} > ${second_best}" | bc -l) )); then
                second_best=${score}
            fi
        fi
    done
    
    # Confidence = best / (best + second_best + 1)
    local confidence
    if (( $(echo "${best_score} == 0" | bc -l) )); then
        confidence=0
    else
        confidence=$(echo "scale=2; ${best_score} / (${best_score} + ${second_best} + 1)" | bc)
    fi
    
    echo "${confidence}"
}

# Main execution
main() {
    local content="${1:-}"
    local json_output=false
    
    if [[ "$2" == "--json" ]]; then
        json_output=true
    fi
    
    if [[ -z "${content}" ]]; then
        echo "Usage: $0 \"<task content>\" [--json]"
        echo "Example: $0 \"Fix the bug in the database connection\""
        exit 1
    fi
    
    local scores
    scores=$(score_agents "${content}")
    
    local best_agent
    best_agent=$(get_best_agent "${scores}")
    
    local confidence
    confidence=$(calculate_confidence "${scores}" "${best_agent}")
    
    # Determine routing action
    local action="auto_route"
    if (( $(echo "${confidence} < 0.4" | bc -l) )); then
        action="manual_review"
    elif (( $(echo "${confidence} < 0.7" | bc -l) )); then
        action="suggest_route"
    fi
    
    if [[ "${json_output}" == "true" ]]; then
        echo "{\"content\": \"${content}\", \"scores\": ${scores}, \"bestAgent\": \"${best_agent}\", \"confidence\": ${confidence}, \"action\": \"${action}\"}"
    else
        echo "## Routing Analysis"
        echo ""
        echo "**Content:** ${content}"
        echo ""
        echo "**Agent Scores:**"
        for agent in $(echo "${scores}" | jq -r 'to_entries | sort_by(-.value) | .[].key'); do
            local score=$(echo "${scores}" | jq -r ".[\"${agent}\"]")
            echo "  ${agent}: ${score}"
        done
        echo ""
        echo "**Recommendation:** Route to **${best_agent}**"
        echo "**Confidence:** ${confidence}"
        echo "**Action:** ${action}"
    fi
}

main "$@"