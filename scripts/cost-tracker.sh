#!/bin/bash
# cost-tracker.sh - Track and attribute costs per agent, task, and project
# Part of IMPL-034, IMPL-035, IMPL-036, IMPL-037: Cost Tracking System
#
# Usage: ./cost-tracker.sh log <agent> <task-id> <input-tokens> <output-tokens>
#        ./cost-tracker.sh report [agent|task|project]
#        ./cost-tracker.sh summary
#        ./cost-tracker.sh daily

set -e

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
WORKSPACE="${SCRIPT_DIR}/../.."
COST_FILE="${WORKSPACE}/memory/cost-tracking.json"
TASKS_FILE="${WORKSPACE}/tasks/tasks.md"

# Initialize cost tracking file
init_cost_file() {
    if [[ ! -f "${COST_FILE}" ]]; then
        echo '{
          "schema": "cost-tracking-v1",
          "agents": {},
          "tasks": {},
          "projects": {},
          "pricing": {
            "glm-5:cloud": {"inputPer1k": 0.0005, "outputPer1k": 0.0015, "currency": "USD"},
            "kimi-k2.5:cloud": {"inputPer1k": 0.001, "outputPer1k": 0.003, "currency": "USD"}
          },
          "dailyLogs": [],
          "lastUpdated": "'$(date -Iseconds)'"
        }' > "${COST_FILE}"
    fi
}

# Calculate cost for tokens
calculate_cost() {
    local model="$1"
    local input_tokens="$2"
    local output_tokens="$3"
    
    local input_rate=$(jq -r ".pricing[\"${model}\"].inputPer1k // 0.001" "${COST_FILE}")
    local output_rate=$(jq -r ".pricing[\"${model}\"].outputPer1k // 0.003" "${COST_FILE}")
    
    local input_cost=$(echo "scale=6; ${input_tokens} * ${input_rate} / 1000" | bc)
    local output_cost=$(echo "scale=6; ${output_tokens} * ${output_rate} / 1000" | bc)
    
    local total=$(echo "${input_cost} + ${output_cost}" | bc)
    
    echo "${total}"
}

# Log cost for a task
log_cost() {
    local agent="$1"
    local task_id="$2"
    local input_tokens="$3"
    local output_tokens="$4"
    
    init_cost_file
    
    # Get model for agent
    local model=$(jq -r ".agents[\"${agent}\"].model // \"glm-5:cloud\"" "${COST_FILE}")
    if [[ "${model}" == "null" ]]; then
        model="glm-5:cloud"
    fi
    
    # Calculate cost
    local cost=$(calculate_cost "${model}" "${input_tokens}" "${output_tokens}")
    
    # Get project from task
    local project=$(grep -A 10 "### ${task_id}:" "${TASKS_FILE}" 2>/dev/null | grep "Project:" | head -1 | sed 's/.*Project: //' | tr -d ' ' || echo "PRJ-000")
    
    # Create cost entry
    local timestamp=$(date -Iseconds)
    local entry_id="COST-$(date +%Y%m%d-%H%M%S)"
    
    local cost_entry=$(cat <<EOF
{
  "id": "${entry_id}",
  "timestamp": "${timestamp}",
  "agent": "${agent}",
  "taskId": "${task_id}",
  "project": "${project}",
  "model": "${model}",
  "inputTokens": ${input_tokens},
  "outputTokens": ${output_tokens},
  "cost": ${cost}
}
EOF
)
    
    # Update agents totals
    local temp_file=$(mktemp)
    
    # Initialize agent if needed
    if ! jq -e ".agents[\"${agent}\"]" "${COST_FILE}" > /dev/null 2>&1; then
        jq ".agents[\"${agent}\"] = {\"model\": \"${model}\", \"totalTokens\": 0, \"totalCost\": 0, \"tasksCompleted\": 0, \"avgCostPerTask\": 0}" \
            "${COST_FILE}" > "${temp_file}"
        mv "${temp_file}" "${COST_FILE}"
    fi
    
    # Update agent totals
    local current_tokens=$(jq -r ".agents[\"${agent}\"].totalTokens // 0" "${COST_FILE}")
    local current_cost=$(jq -r ".agents[\"${agent}\"].totalCost // 0" "${COST_FILE}")
    local current_tasks=$(jq -r ".agents[\"${agent}\"].tasksCompleted // 0" "${COST_FILE}")
    
    local new_tokens=$((current_tokens + input_tokens + output_tokens))
    local new_cost=$(echo "${current_cost} + ${cost}" | bc)
    local new_tasks=$((current_tasks + 1))
    local avg_cost=$(echo "scale=6; ${new_cost} / ${new_tasks}" | bc)
    
    jq ".agents[\"${agent}\"].totalTokens = ${new_tokens} | \
        .agents[\"${agent}\"].totalCost = ${new_cost} | \
        .agents[\"${agent}\"].tasksCompleted = ${new_tasks} | \
        .agents[\"${agent}\"].avgCostPerTask = ${avg_cost}" \
        "${COST_FILE}" > "${temp_file}"
    mv "${temp_file}" "${COST_FILE}"
    
    # Add task entry
    jq ".tasks[\"${task_id}\"] = ${cost_entry}" "${COST_FILE}" > "${temp_file}"
    mv "${temp_file}" "${COST_FILE}"
    
    # Update project totals
    if ! jq -e ".projects[\"${project}\"]" "${COST_FILE}" > /dev/null 2>&1; then
        jq ".projects[\"${project}\"] = {\"name\": \"${project}\", \"totalCost\": 0, \"taskCount\": 0}" \
            "${COST_FILE}" > "${temp_file}"
        mv "${temp_file}" "${COST_FILE}"
    fi
    
    local proj_cost=$(jq -r ".projects[\"${project}\"].totalCost // 0" "${COST_FILE}")
    local proj_tasks=$(jq -r ".projects[\"${project}\"].taskCount // 0" "${COST_FILE}")
    
    jq ".projects[\"${project}\"].totalCost = $(echo "${proj_cost} + ${cost}" | bc) | \
        .projects[\"${project}\"].taskCount = $((proj_tasks + 1))" \
        "${COST_FILE}" > "${temp_file}"
    mv "${temp_file}" "${COST_FILE}"
    
    # Add to daily log
    local today=$(date +%Y-%m-%d)
    jq ".dailyLogs += [{\"date\": \"${today}\", \"entry\": ${cost_entry}}]" \
        "${COST_FILE}" > "${temp_file}"
    mv "${temp_file}" "${COST_FILE}"
    
    # Update lastUpdated
    jq ".lastUpdated = \"${timestamp}\"" "${COST_FILE}" > "${temp_file}"
    mv "${temp_file}" "${COST_FILE}"
    
    echo "✅ Logged: ${agent} / ${task_id} - \$${cost} (${input_tokens} in, ${output_tokens} out)"
}

# Generate cost report
generate_report() {
    local report_type="${1:-summary}"
    
    init_cost_file
    
    case "${report_type}" in
        agent|agents)
            echo "## Cost Report by Agent"
            echo ""
            echo "| Agent | Model | Tasks | Tokens | Cost | Avg/Task |"
            echo "|-------|-------|-------|--------|------|----------|"
            
            for agent in $(jq -r '.agents | keys[]' "${COST_FILE}"); do
                local model=$(jq -r ".agents[\"${agent}\"].model" "${COST_FILE}")
                local tasks=$(jq -r ".agents[\"${agent}\"].tasksCompleted" "${COST_FILE}")
                local tokens=$(jq -r ".agents[\"${agent}\"].totalTokens" "${COST_FILE}")
                local cost=$(jq -r ".agents[\"${agent}\"].totalCost" "${COST_FILE}")
                local avg=$(jq -r ".agents[\"${agent}\"].avgCostPerTask" "${COST_FILE}")
                
                echo "| ${agent} | ${model} | ${tasks} | ${tokens} | \$${cost} | \$${avg} |"
            done
            ;;
        
        task|tasks)
            echo "## Cost Report by Task"
            echo ""
            local count=$(jq '.tasks | length' "${COST_FILE}")
            echo "**Total Tasks:** ${count}"
            echo ""
            
            for task_id in $(jq -r '.tasks | keys[]' "${COST_FILE}"); do
                local agent=$(jq -r ".tasks[\"${task_id}\"].agent" "${COST_FILE}")
                local cost=$(jq -r ".tasks[\"${task_id}\"].cost" "${COST_FILE}")
                local tokens=$(( $(jq -r ".tasks[\"${task_id}\"].inputTokens" "${COST_FILE}") + $(jq -r ".tasks[\"${task_id}\"].outputTokens" "${COST_FILE}") ))
                
                echo "- ${task_id}: \$${cost} (${agent}, ${tokens} tokens)"
            done
            ;;
        
        project|projects)
            echo "## Cost Report by Project"
            echo ""
            echo "| Project | Tasks | Total Cost |"
            echo "|---------|-------|------------|"
            
            for project in $(jq -r '.projects | keys[]' "${COST_FILE}"); do
                local name=$(jq -r ".projects[\"${project}\"].name // \"${project}\"" "${COST_FILE}")
                local tasks=$(jq -r ".projects[\"${project}\"].taskCount" "${COST_FILE}")
                local cost=$(jq -r ".projects[\"${project}\"].totalCost" "${COST_FILE}")
                
                echo "| ${name} | ${tasks} | \$${cost} |"
            done
            ;;
        
        *)
            # Summary
            show_summary
            ;;
    esac
}

# Show summary
show_summary() {
    init_cost_file
    
    echo "## Cost Summary"
    echo ""
    
    local total_cost=0
    local total_tasks=0
    local total_tokens=0
    
    for agent in $(jq -r '.agents | keys[]' "${COST_FILE}"); do
        local cost=$(jq -r ".agents[\"${agent}\"].totalCost" "${COST_FILE}")
        local tasks=$(jq -r ".agents[\"${agent}\"].tasksCompleted" "${COST_FILE}")
        local tokens=$(jq -r ".agents[\"${agent}\"].totalTokens" "${COST_FILE}")
        
        total_cost=$(echo "${total_cost} + ${cost}" | bc)
        total_tasks=$((total_tasks + tasks))
        total_tokens=$((total_tokens + tokens))
    done
    
    echo "**Total Cost:** \$${total_cost}"
    echo "**Total Tasks:** ${total_tasks}"
    echo "**Total Tokens:** ${total_tokens}"
    echo ""
    
    local last_updated=$(jq -r '.lastUpdated' "${COST_FILE}")
    echo "**Last Updated:** ${last_updated}"
}

# Show daily costs
show_daily() {
    init_cost_file
    
    echo "## Daily Cost Report"
    echo ""
    
    # Aggregate by date
    local dates=$(jq -r '.dailyLogs[].date' "${COST_FILE}" | sort -u)
    
    for date in ${dates}; do
        local day_cost=$(jq "[.dailyLogs[] | select(.date == \"${date}\") | .entry.cost] | add" "${COST_FILE}")
        local day_tasks=$(jq "[.dailyLogs[] | select(.date == \"${date}\")] | length" "${COST_FILE}")
        
        echo "**${date}:** ${day_tasks} tasks, \$${day_cost}"
    done
}

# Main execution
main() {
    local action="${1:-}"
    
    case "${action}" in
        log)
            log_cost "${2}" "${3}" "${4}" "${5}"
            ;;
        report)
            generate_report "${2:-summary}"
            ;;
        summary)
            show_summary
            ;;
        daily)
            show_daily
            ;;
        *)
            echo "Usage: $0 <action> [args]"
            echo ""
            echo "Actions:"
            echo "  log <agent> <task-id> <input-tokens> <output-tokens>"
            echo "      Log cost for a task"
            echo "  report [agent|task|project]"
            echo "      Generate cost report"
            echo "  summary"
            echo "      Show cost summary"
            echo "  daily"
            echo "      Show daily costs"
            ;;
    esac
}

main "$@"