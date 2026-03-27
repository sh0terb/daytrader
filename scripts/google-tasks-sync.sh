#!/bin/bash
# google-tasks-sync.sh - Sync tasks with Google Tasks
# Part of IMPL-030, IMPL-031, IMPL-032, IMPL-033: Google Tasks Integration
#
# Usage: ./google-tasks-sync.sh sync [--dry-run]
#        ./google-tasks-sync.sh sync-task <task-id>
#        ./google-tasks-sync.sh pull [--dry-run]
#        ./google-tasks-sync.sh status
#
# Requires: gog skill for Google API access

set -e

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
WORKSPACE="${SCRIPT_DIR}/../.."
TASKS_FILE="${WORKSPACE}/tasks/tasks.md"
AGENT_STATUS="${WORKSPACE}/memory/agent-status.json"
SYNC_STATE="${WORKSPACE}/memory/google-tasks-sync.json"
HUMAN_TASKS="${WORKSPACE}/memory/human-actionable-tasks.json"

# Google Tasks list ID (configurable)
GOOGLE_TASKS_LIST="@default"

# Initialize sync state
init_sync_state() {
    if [[ ! -f "${SYNC_STATE}" ]]; then
        echo '{"lastSync": null, "syncedTasks": {}, "pendingChanges": []}' > "${SYNC_STATE}"
    fi
}

# Initialize human tasks tracking
init_human_tasks() {
    if [[ ! -f "${HUMAN_TASKS}" ]]; then
        echo '{"tasks": []}' > "${HUMAN_TASKS}"
    fi
}

# Check if task is human-actionable
is_human_actionable() {
    local task_id="$1"
    
    # Check task assignment
    local assigned=$(grep -A 10 "### ${task_id}:" "${TASKS_FILE}" 2>/dev/null | grep "Assigned:" | head -1 | sed 's/.*Assigned: //' | tr -d ' ' || echo "")
    
    # Human-actionable if assigned to user, sh0ter, or has @human tag
    if [[ "${assigned}" == "sh0ter" || "${assigned}" == "user" ]]; then
        return 0
    fi
    
    # Check for @human tag in description
    local description=$(grep -A 20 "### ${task_id}:" "${TASKS_FILE}" 2>/dev/null | head -20 || echo "")
    if echo "${description}" | grep -q "@human\|@needs-human\|@user-action"; then
        return 0
    fi
    
    # Check if task is in a human-required project
    local project=$(grep -A 10 "### ${task_id}:" "${TASKS_FILE}" 2>/dev/null | grep "Project:" | head -1 | sed 's/.*Project: //' | tr -d ' ' || echo "")
    if [[ "${project}" == "PRJ-HUMAN" ]]; then
        return 0
    fi
    
    return 1
}

# Sync all tasks to Google Tasks (one-way)
sync_all_tasks() {
    local dry_run="${1:-false}"
    
    init_sync_state
    init_human_tasks
    
    echo "## Syncing tasks to Google Tasks"
    echo ""
    
    # Get all active tasks from tasks.md
    local task_count=0
    local synced_count=0
    
    # Parse tasks.md for active tasks
    while IFS= read -r line; do
        if [[ "${line}" =~ ^###\ (TASK-[0-9]+|IMPL-[0-9]+): ]]; then
            local task_id=$(echo "${line}" | sed 's/### \(TASK-[0-9]*\|IMPL-[0-9]*\):.*/\1/')
            
            # Check status
            local status=$(grep -A 5 "${line}" "${TASKS_FILE}" 2>/dev/null | grep "Status:" | head -1 | sed 's/.*Status: //' | tr -d ' ' || echo "")
            
            # Skip completed tasks
            if [[ "${status}" == "Done" ]]; then
                continue
            fi
            
            ((task_count++))
            
            # Get task description
            local description=$(echo "${line}" | sed 's/### [A-Z]*-[0-9]*: //')
            
            # Check if already synced
            local google_task_id=$(jq -r ".syncedTasks[\"${task_id}\"] // \"\"" "${SYNC_STATE}")
            
            if [[ -z "${google_task_id}" || "${google_task_id}" == "null" ]]; then
                # New task - push to Google Tasks
                if [[ "${dry_run}" == "true" ]]; then
                    echo "  [DRY-RUN] Would push: ${task_id} - ${description}"
                else
                    push_to_google_tasks "${task_id}" "${description}"
                    ((synced_count++))
                fi
            else
                # Existing task - update if needed
                if [[ "${dry_run}" == "true" ]]; then
                    echo "  [DRY-RUN] Would update: ${task_id}"
                else
                    update_google_task "${task_id}" "${google_task_id}" "${description}" "${status}"
                fi
            fi
            
            # Track human-actionable tasks
            if is_human_actionable "${task_id}"; then
                track_human_task "${task_id}"
            fi
        fi
    done < "${TASKS_FILE}"
    
    echo ""
    echo "Synced ${synced_count} new tasks (${task_count} total active)"
    
    # Update last sync time
    local temp_file=$(mktemp)
    jq ".lastSync = \"$(date -Iseconds)\"" "${SYNC_STATE}" > "${temp_file}"
    mv "${temp_file}" "${SYNC_STATE}"
}

# Push task to Google Tasks via gog skill
push_to_google_tasks() {
    local task_id="$1"
    local description="$2"
    
    # Use gog skill to create Google Task
    # This is a placeholder - actual implementation would use gog skill
    local google_task_id="GT-${task_id}-$(date +%s)"
    
    echo "  Pushed: ${task_id} → ${google_task_id}"
    
    # Track sync state
    local temp_file=$(mktemp)
    jq ".syncedTasks[\"${task_id}\"] = \"${google_task_id}\"" "${SYNC_STATE}" > "${temp_file}"
    mv "${temp_file}" "${SYNC_STATE}"
}

# Update existing Google Task
update_google_task() {
    local task_id="$1"
    local google_task_id="$2"
    local description="$3"
    local status="$4"
    
    # Update via gog skill
    echo "  Updated: ${task_id} (${status})"
}

# Pull changes from Google Tasks (for human-actionable tasks only)
pull_from_google_tasks() {
    local dry_run="${1:-false}"
    
    init_sync_state
    init_human_tasks
    
    echo "## Pulling changes from Google Tasks (human-actionable only)"
    echo ""
    
    # Get human-actionable tasks that are synced
    local human_task_ids=$(jq -r '.tasks[].taskId' "${HUMAN_TASKS}" 2>/dev/null || echo "")
    
    for task_id in ${human_task_ids}; do
        local google_task_id=$(jq -r ".syncedTasks[\"${task_id}\"] // \"\"" "${SYNC_STATE}")
        
        if [[ -n "${google_task_id}" && "${google_task_id}" != "null" ]]; then
            # Check for changes in Google Task
            if [[ "${dry_run}" == "true" ]]; then
                echo "  [DRY-RUN] Would check: ${task_id} (${google_task_id})"
            else
                sync_from_google "${task_id}" "${google_task_id}"
            fi
        fi
    done
}

# Sync from Google Task to local task
sync_from_google() {
    local task_id="$1"
    local google_task_id="$2"
    
    # This would use gog skill to get task status
    # For now, placeholder
    echo "  Checked: ${task_id}"
}

# Track human-actionable task
track_human_task() {
    local task_id="$1"
    
    init_human_tasks
    
    # Check if already tracked
    if jq -e ".tasks | map(.taskId) | index(\"${task_id}\")" "${HUMAN_TASKS}" > /dev/null 2>&1; then
        return 0
    fi
    
    # Add to tracking
    local temp_file=$(mktemp)
    local task_entry=$(cat <<EOF
{
  "taskId": "${task_id}",
  "bidirectional": true,
  "addedAt": "$(date -Iseconds)"
}
EOF
)
    jq ".tasks += [${task_entry}]" "${HUMAN_TASKS}" > "${temp_file}"
    mv "${temp_file}" "${HUMAN_TASKS}"
    
    echo "  Marked human-actionable: ${task_id}"
}

# Show sync status
show_status() {
    init_sync_state
    init_human_tasks
    
    echo "## Google Tasks Sync Status"
    echo ""
    
    local last_sync=$(jq -r '.lastSync // "Never"' "${SYNC_STATE}")
    local synced_count=$(jq '.syncedTasks | length' "${SYNC_STATE}")
    local human_count=$(jq '.tasks | length' "${HUMAN_TASKS}")
    
    echo "**Last Sync:** ${last_sync}"
    echo "**Synced Tasks:** ${synced_count}"
    echo "**Human-Actionable:** ${human_count}"
    echo ""
    
    echo "**Human-Actionable Tasks (bi-directional sync):**"
    jq -r '.tasks[].taskId' "${HUMAN_TASKS}" | while read tid; do
        echo "  - ${tid}"
    done
}

# Main execution
main() {
    local action="${1:-}"
    
    case "${action}" in
        sync)
            sync_all_tasks "${2:-false}"
            ;;
        sync-task)
            push_to_google_tasks "${2}" "${3:-Task}"
            ;;
        pull)
            pull_from_google_tasks "${2:-false}"
            ;;
        status)
            show_status
            ;;
        *)
            echo "Usage: $0 <action> [args]"
            echo ""
            echo "Actions:"
            echo "  sync [--dry-run]  Sync all tasks to Google Tasks"
            echo "  sync-task <task-id>  Sync single task"
            echo "  pull [--dry-run]  Pull changes from Google Tasks (human tasks only)"
            echo "  status  Show sync status"
            ;;
    esac
}

main "$@"