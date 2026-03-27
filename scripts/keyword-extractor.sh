#!/bin/bash
# keyword-extractor.sh - Extract keywords from task content for routing
# Part of IMPL-011: Implement Keyword Extraction from Task Content
#
# Usage: ./keyword-extractor.sh "<task content>"
# Output: JSON with extracted keywords and categories

set -e

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
WORKSPACE="${SCRIPT_DIR}/../.."
ROUTING_RULES="${WORKSPACE}/memory/routing-rules.md"
AGENT_CAPS="${WORKSPACE}/memory/agent-capabilities.json"

# Keyword categories with weights
declare -A TECH_KEYWORDS
TECH_KEYWORDS["server"]=3
TECH_KEYWORDS["docker"]=3
TECH_KEYWORDS["deploy"]=3
TECH_KEYWORDS["kubernetes"]=3
TECH_KEYWORDS["code"]=2
TECH_KEYWORDS["bug"]=2
TECH_KEYWORDS["fix"]=2
TECH_KEYWORDS["debug"]=2
TECH_KEYWORDS["api"]=2
TECH_KEYWORDS["database"]=2
TECH_KEYWORDS["sql"]=2
TECH_KEYWORDS["infrastructure"]=3
TECH_KEYWORDS["devops"]=3

declare -A LEGAL_KEYWORDS
LEGAL_KEYWORDS["case"]=3
LEGAL_KEYWORDS["client"]=2
LEGAL_KEYWORDS["motion"]=3
LEGAL_KEYWORDS["brief"]=3
LEGAL_KEYWORDS["legal"]=3
LEGAL_KEYWORDS["court"]=3
LEGAL_KEYWORDS["precedent"]=3
LEGAL_KEYWORDS["statute"]=3
LEGAL_KEYWORDS["regulation"]=3
LEGAL_KEYWORDS["filing"]=2
LEGAL_KEYWORDS["deposition"]=3
LEGAL_KEYWORDS["discovery"]=3

declare -A OPS_KEYWORDS
OPS_KEYWORDS["invoice"]=3
OPS_KEYWORDS["budget"]=3
OPS_KEYWORDS["payment"]=3
OPS_KEYWORDS["finance"]=3
OPS_KEYWORDS["vendor"]=2
OPS_KEYWORDS["contract"]=2
OPS_KEYWORDS["procurement"]=3
OPS_KEYWORDS["compliance"]=2
OPS_KEYWORDS["hr"]=2
OPS_KEYWORDS["hiring"]=3

declare -A COORD_KEYWORDS
COORD_KEYWORDS["calendar"]=3
COORD_KEYWORDS["schedule"]=3
COORD_KEYWORDS["meeting"]=2
COORD_KEYWORDS["appointment"]=3
COORD_KEYWORDS["status"]=2
COORD_KEYWORDS["monitor"]=2
COORD_KEYWORDS["coordinate"]=3
COORD_KEYWORDS["assign"]=2
COORD_KEYWORDS["route"]=3

declare -A FOCUS_KEYWORDS
FOCUS_KEYWORDS["focus"]=3
FOCUS_KEYWORDS["adhd"]=3
FOCUS_KEYWORDS["productivity"]=3
FOCUS_KEYWORDS["accountability"]=3
FOCUS_KEYWORDS["habit"]=2
FOCUS_KEYWORDS["routine"]=2
FOCUS_KEYWORDS["distraction"]=3

# Extract keywords from content
extract_keywords() {
    local content="$1"
    local keywords="[]"
    
    # Normalize content
    local normalized=$(echo "${content}" | tr '[:upper:]' '[:lower:]' | tr -d '[:punct:]')
    
    # Extract all matching keywords
    for word in ${normalized}; do
        # Check each category
        for keyword in "${!TECH_KEYWORDS[@]}"; do
            if [[ "${word}" == "${keyword}" || "${word}" == *"${keyword}"* ]]; then
                keywords=$(echo "${keywords}" | jq ". + [{\"keyword\": \"${keyword}\", \"category\": \"tech\", \"weight\": ${TECH_KEYWORDS[$keyword]}}]")
            fi
        done
        
        for keyword in "${!LEGAL_KEYWORDS[@]}"; do
            if [[ "${word}" == "${keyword}" || "${word}" == *"${keyword}"* ]]; then
                keywords=$(echo "${keywords}" | jq ". + [{\"keyword\": \"${keyword}\", \"category\": \"legal\", \"weight\": ${LEGAL_KEYWORDS[$keyword]}}]")
            fi
        done
        
        for keyword in "${!OPS_KEYWORDS[@]}"; do
            if [[ "${word}" == "${keyword}" || "${word}" == *"${keyword}"* ]]; then
                keywords=$(echo "${keywords}" | jq ". + [{\"keyword\": \"${keyword}\", \"category\": \"ops\", \"weight\": ${OPS_KEYWORDS[$keyword]}}]")
            fi
        done
        
        for keyword in "${!COORD_KEYWORDS[@]}"; do
            if [[ "${word}" == "${keyword}" || "${word}" == *"${keyword}"* ]]; then
                keywords=$(echo "${keywords}" | jq ". + [{\"keyword\": \"${keyword}\", \"category\": \"coord\", \"weight\": ${COORD_KEYWORDS[$keyword]}}]")
            fi
        done
        
        for keyword in "${!FOCUS_KEYWORDS[@]}"; do
            if [[ "${word}" == "${keyword}" || "${word}" == *"${keyword}"* ]]; then
                keywords=$(echo "${keywords}" | jq ". + [{\"keyword\": \"${keyword}\", \"category\": \"focus\", \"weight\": ${FOCUS_KEYWORDS[$keyword]}}]")
            fi
        done
    done
    
    # Deduplicate and sort by weight
    keywords=$(echo "${keywords}" | jq 'unique_by(.keyword) | sort_by(-.weight)')
    
    echo "${keywords}"
}

# Main execution
main() {
    local content="${1:-}"
    
    if [[ -z "${content}" ]]; then
        echo "Usage: $0 \"<task content>\""
        echo "Example: $0 \"Fix the bug in the database connection\""
        exit 1
    fi
    
    local keywords
    keywords=$(extract_keywords "${content}")
    
    # Output JSON
    echo "{\"content\": \"${content}\", \"keywords\": ${keywords}, \"extractedAt\": \"$(date -Iseconds)\"}"
}

main "$@"