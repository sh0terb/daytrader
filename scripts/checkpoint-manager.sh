#!/bin/bash
# checkpoint-manager.sh - Manage task checkpoints for recovery
# Part of IMPL-024, IMPL-025, IMPL-026: Checkpointing System
#
# Usage: ./checkpoint-manager.sh save <task-id> [context]
#        ./checkpoint-manager.sh restore <task-id>
#        ./checkpoint-manager.sh list <task-id>
#        ./checkpoint-manager.sh latest <task-id>
#        ./checkpoint-manager.sh auto  # Auto-save all active tasks

set -e

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
WORKSPACE="${SCRIPT_DIR}/../.."
CHECKPOINT_DIR="${WORKSPACE}/memory/task-checkpoints"
AGENT_STATUS="${WORKSPACE}/memory/agent-status.json"
TASKS_FILE="${WORKSPACE}/tasks/tasks.md"

# Ensure checkpoint directory exists
ensure_dir() {
    mkdir -p "${CHECKPOINT_DIR}"
}

# Save checkpoint
save_checkpoint() {
    local task_id="$1"
    local context="${2:-}"
    
    ensure_dir
    
    # Get task info from tasks.md
    local task_info=$(grep -A 20 "### ${task_id}:" "${TASKS_FILE}" 2>/dev/null || echo "")
    
    if [[ -z "${task_info}" ]]; then
        echo "❌ Task ${task_id} not found"
        return 1
    fi
    
    # Parse task status
    local status=$(echo "${task_info}" | grep "Status:" | head -1 | sed 's/.*Status: //' | tr -d ' ')
    local assigned=$(echo "${task_info}" | grep "Assigned:" | head -1 | sed 's/.*Assigned: //' | tr -d ' ')
    
    # Get assigned agent from agent-status
    local agent=""
    for a in $(jq -r '.agents | keys[]' "${AGENT_STATUS}"); do
        if jq -e ".agents[\"${a}\"].currentTasks | index(\"${task_id}\")" "${AGENT_STATUS}" > /dev/null 2>&1; then
            agent="${a}"
            break
        fi
    done
    
    # Create checkpoint
    local timestamp=$(date +%Y%m%d-%H%M%S)
    local checkpoint_id="CP-${timestamp}"
    local checkpoint_file="${CHECKPOINT_DIR}/${task_id}/${checkpoint_id}.json"
    
    mkdir -p "${CHECKPOINT_DIR}/${task_id}"
    
    local checkpoint=$(cat <<EOF
{
  "checkpointId": "${checkpoint_id}",
  "taskId": "${task_id}",
  "timestamp": "$(date -Iseconds)",
  "agent": "${agent}",
  "state": {
    "status": "${status}",
    "assigned": "${assigned}",
    "progress": null,
    "completedSteps": [],
    "pendingSteps": []
  },
  "context": {
    "summary": "${context}",
    "files": [],
    "notes": "",
    "blockers": []
  }
}
EOF
)
    
    echo "${checkpoint}" | jq '.' > "${checkpoint_file}"
    
    # Update latest symlink
    ln -sf "${checkpoint_file}" "${CHECKPOINT_DIR}/${task_id}/latest.json"
    
    # Cleanup old checkpoints (keep last 10)
    cleanup_old_checkpoints "${task_id}"
    
    echo "✅ Saved checkpoint ${checkpoint_id} for ${task_id}"
}

# Restore from checkpoint
restore_checkpoint() {
    local task_id="$1"
    local checkpoint_id="${2:-latest}"
    
    local checkpoint_file="${CHECKPOINT_DIR}/${task_id}/${checkpoint_id}.json"
    
    if [[ "${checkpoint_id}" == "latest" ]]; then
        checkpoint_file="${CHECKPOINT_DIR}/${task_id}/latest.json"
    fi
    
    if [[ ! -f "${checkpoint_file}" ]]; then
        echo "❌ Checkpoint not found: ${checkpoint_file}"
        return 1
    fi
    
    echo "## Restoring from checkpoint"
    echo ""
    cat "${checkpoint_file}" | jq '.'
    
    # Return checkpoint data for use by other scripts
    echo ""
    echo "---"
    echo "To apply this checkpoint, use:"
    echo "  ./task-assignment-updater.sh <agent> ${task_id} assign"
}

# List checkpoints for a task
list_checkpoints() {
    local task_id="$1"
    
    if [[ ! -d "${CHECKPOINT_DIR}/${task_id}" ]]; then
        echo "No checkpoints for ${task_id}"
        return 0
    fi
    
    echo "## Checkpoints for ${task_id}"
    echo ""
    
    for cp in $(ls -t "${CHECKPOINT_DIR}/${task_id}"/*.json 2>/dev/null | grep -v latest); do
        local id=$(basename "${cp}" .json)
        local timestamp=$(jq -r '.timestamp' "${cp}")
        local status=$(jq -r '.state.status' "${cp}")
        local agent=$(jq -r '.agent' "${cp}")
        
        echo "- ${id}: ${status} (${agent}) at ${timestamp}"
    done
}

# Get latest checkpoint
get_latest() {
    local task_id="$1"
    
    local latest_file="${CHECKPOINT_DIR}/${task_id}/latest.json"
    
    if [[ ! -f "${latest_file}" ]]; then
        echo "❌ No checkpoints for ${task_id}"
        return 1
    fi
    
    cat "${latest_file}" | jq '.'
}

# Auto-save all active tasks
auto_save() {
    ensure_dir
    
    echo "## Auto-saving checkpoints for active tasks..."
    echo ""
    
    for agent in $(jq -r '.agents | keys[]' "${AGENT_STATUS}"); do
        local tasks=$(jq -r ".agents[\"${agent}\"].currentTasks[]" "${AGENT_STATUS}" 2>/dev/null || echo "")
        
        for task_id in ${tasks}; do
            echo "Saving ${task_id} (${agent})..."
            save_checkpoint "${task_id}" "Auto-saved checkpoint"
        done
    done
}

# Cleanup old checkpoints
cleanup_old_checkpoints() {
    local task_id="$1"
    
    local count=$(ls -1 "${CHECKPOINT_DIR}/${task_id}"/*.json 2>/dev/null | grep -v latest | wc -l)
    
    if [[ "${count}" -gt 10 ]]; then
        local to_delete=$((count - 10))
        ls -t "${CHECKPOINT_DIR}/${task_id}"/*.json | grep -v latest | tail -${to_delete} | xargs rm -f
        echo "Cleaned up ${to_delete} old checkpoints for ${task_id}"
    fi
}

# Main execution
main() {
    local action="${1:-}"
    
    case "${action}" in
        save)
            save_checkpoint "${2}" "${3:-}"
            ;;
        restore)
            restore_checkpoint "${2}" "${3:-latest}"
            ;;
        list)
            list_checkpoints "${2}"
            ;;
        latest)
            get_latest "${2}"
            ;;
        auto)
            auto_save
            ;;
        *)
            echo "Usage: $0 <action> [args]"
            echo ""
            echo "Actions:"
            echo "  save <task-id> [context]  Save checkpoint"
            echo "  restore <task-id> [checkpoint-id]  Restore from checkpoint"
            echo "  list <task-id>  List all checkpoints"
            echo "  latest <task-id>  Show latest checkpoint"
            echo "  auto  Auto-save all active tasks"
            ;;
    esac
}

main "$@"