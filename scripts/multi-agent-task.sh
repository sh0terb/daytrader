#!/bin/bash
# multi-agent-task.sh - Manage parent/child task relationships
# Part of IMPL-021: Implement Parent/Child Task Relationships
#
# Usage: ./multi-agent-task.sh create-parent <task-id> <description>
#        ./multi-agent-task.sh add-child <parent-id> <child-id> <agent>
#        ./multi-agent-task.sh show <task-id>
#        ./multi-agent-task.sh progress <task-id>

set -e

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
WORKSPACE="${SCRIPT_DIR}/../.."
TASKS_FILE="${WORKSPACE}/tasks/tasks.md"
AGENT_COMMS="${WORKSPACE}/memory/agent-comms.json"
AGENT_STATUS="${WORKSPACE}/memory/agent-status.json"
MULTI_TASKS="${WORKSPACE}/memory/multi-agent-tasks.json"

# Initialize multi-agent tasks file if needed
init_multi_tasks() {
    if [[ ! -f "${MULTI_TASKS}" ]]; then
        echo '{"tasks": {}}' > "${MULTI_TASKS}"
    fi
}

# Create a parent task for multi-agent coordination
create_parent() {
    local task_id="$1"
    local description="${2:-Multi-agent task}"
    
    init_multi_tasks
    
    local temp_file=$(mktemp)
    
    local parent=$(cat <<EOF
{
  "taskId": "${task_id}",
  "type": "multi-agent",
  "description": "${description}",
  "coordinator": "geoffrey",
  "children": [],
  "status": "pending",
  "progress": 0.0,
  "createdAt": "$(date -Iseconds)",
  "updatedAt": "$(date -Iseconds)"
}
EOF
)
    
    jq ".tasks[\"${task_id}\"] = ${parent}" "${MULTI_TASKS}" > "${temp_file}"
    mv "${temp_file}" "${MULTI_TASKS}"
    
    echo "✅ Created parent task ${task_id}"
}

# Add a child task
add_child() {
    local parent_id="$1"
    local child_id="$2"
    local agent="${3:-geoffrey}"
    
    init_multi_tasks
    
    # Check parent exists
    if ! jq -e ".tasks[\"${parent_id}\"]" "${MULTI_TASKS}" > /dev/null 2>&1; then
        echo "❌ Parent task ${parent_id} not found"
        return 1
    fi
    
    local temp_file=$(mktemp)
    
    # Add child to parent
    local child=$(cat <<EOF
{
  "taskId": "${child_id}",
  "agent": "${agent}",
  "status": "pending",
  "progress": 0.0,
  "dependsOn": [],
  "assignedAt": "$(date -Iseconds)"
}
EOF
)
    
    jq ".tasks[\"${parent_id}\"].children += [${child}] | .tasks[\"${parent_id}\"].updatedAt = \"$(date -Iseconds)\"" \
        "${MULTI_TASKS}" > "${temp_file}"
    mv "${temp_file}" "${MULTI_TASKS}"
    
    # Update agent status
    "${SCRIPT_DIR}/task-assignment-updater.sh" "${agent}" "${child_id}" assign
    
    echo "✅ Added child ${child_id} to ${parent_id}, assigned to ${agent}"
}

# Show task structure
show_task() {
    local task_id="$1"
    
    init_multi_tasks
    
    if ! jq -e ".tasks[\"${task_id}\"]" "${MULTI_TASKS}" > /dev/null 2>&1; then
        echo "❌ Task ${task_id} not found"
        return 1
    fi
    
    echo "## Multi-Agent Task: ${task_id}"
    echo ""
    jq -r ".tasks[\"${task_id}\"]" "${MULTI_TASKS}" | jq '.'
}

# Update progress
update_progress() {
    local task_id="$1"
    local progress="${2:-}"
    
    init_multi_tasks
    
    if [[ -n "${progress}" ]]; then
        # Manual progress update
        local temp_file=$(mktemp)
        jq ".tasks[\"${task_id}\"].progress = ${progress} | .tasks[\"${task_id}\"].updatedAt = \"$(date -Iseconds)\"" \
            "${MULTI_TASKS}" > "${temp_file}"
        mv "${temp_file}" "${MULTI_TASKS}"
        echo "✅ Updated ${task_id} progress to ${progress}"
    else
        # Calculate from children
        local child_count=$(jq ".tasks[\"${task_id}\"].children | length" "${MULTI_TASKS}")
        if [[ "${child_count}" -eq 0 ]]; then
            echo "No children to aggregate"
            return 0
        fi
        
        local total_progress=$(jq "[.tasks[\"${task_id}\"].children[].progress] | add" "${MULTI_TASKS}")
        local avg_progress=$(echo "scale=2; ${total_progress} / ${child_count}" | bc)
        
        local temp_file=$(mktemp)
        jq ".tasks[\"${task_id}\"].progress = ${avg_progress} | .tasks[\"${task_id}\"].updatedAt = \"$(date -Iseconds)\"" \
            "${MULTI_TASKS}" > "${temp_file}"
        mv "${temp_file}" "${MULTI_TASKS}"
        
        echo "✅ Aggregated progress: ${avg_progress}"
    fi
}

# List all multi-agent tasks
list_tasks() {
    init_multi_tasks
    
    echo "## Multi-Agent Tasks"
    echo ""
    
    for task_id in $(jq -r '.tasks | keys[]' "${MULTI_TASKS}"); do
        local status=$(jq -r ".tasks[\"${task_id}\"].status" "${MULTI_TASKS}")
        local progress=$(jq -r ".tasks[\"${task_id}\"].progress" "${MULTI_TASKS}")
        local children=$(jq ".tasks[\"${task_id}\"].children | length" "${MULTI_TASKS}")
        
        echo "- ${task_id}: ${status} (${children} children, ${progress}% progress)"
    done
}

# Main execution
main() {
    local action="${1:-}"
    
    case "${action}" in
        create-parent)
            create_parent "${2}" "${3:-Multi-agent task}"
            ;;
        add-child)
            add_child "${2}" "${3}" "${4:-geoffrey}"
            ;;
        show)
            show_task "${2}"
            ;;
        progress)
            update_progress "${2}" "${3:-}"
            ;;
        list)
            list_tasks
            ;;
        *)
            echo "Usage: $0 <action> [args]"
            echo ""
            echo "Actions:"
            echo "  create-parent <task-id> <description>  Create a parent task"
            echo "  add-child <parent-id> <child-id> <agent>  Add child task"
            echo "  show <task-id>  Show task structure"
            echo "  progress <task-id> [value]  Update/aggregate progress"
            echo "  list  List all multi-agent tasks"
            ;;
    esac
}

main "$@"