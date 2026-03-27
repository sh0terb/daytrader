#!/bin/bash
# dependency-tracker.sh - Track dependencies between tasks
# Part of IMPL-022: Create Dependency Tracking in Tasks.md
#
# Usage: ./dependency-tracker.sh add <task-id> <depends-on>
#        ./dependency-tracker.sh remove <task-id> <depends-on>
#        ./dependency-tracker.sh check <task-id>
#        ./dependency-tracker.sh blocked
#        ./dependency-tracker.sh ready

set -e

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
WORKSPACE="${SCRIPT_DIR}/../.."
TASKS_FILE="${WORKSPACE}/tasks/tasks.md"
DEPS_FILE="${WORKSPACE}/memory/task-dependencies.json"

# Initialize dependencies file
init_deps() {
    if [[ ! -f "${DEPS_FILE}" ]]; then
        echo '{"dependencies": {}, "lastUpdated": "'$(date -Iseconds)'"}' > "${DEPS_FILE}"
    fi
}

# Add dependency
add_dependency() {
    local task_id="$1"
    local depends_on="$2"
    
    init_deps
    
    # Check for circular dependency
    if check_circular "${task_id}" "${depends_on}"; then
        echo "❌ Circular dependency detected: ${task_id} -> ${depends_on}"
        return 1
    fi
    
    local temp_file=$(mktemp)
    
    # Initialize task if not exists
    if ! jq -e ".dependencies[\"${task_id}\"]" "${DEPS_FILE}" > /dev/null 2>&1; then
        jq ".dependencies[\"${task_id}\"] = []" "${DEPS_FILE}" > "${temp_file}"
        mv "${temp_file}" "${DEPS_FILE}"
    fi
    
    # Add dependency if not already exists
    if jq -e ".dependencies[\"${task_id}\"] | index(\"${depends_on}\")" "${DEPS_FILE}" > /dev/null 2>&1; then
        echo "⚠️ Dependency already exists: ${task_id} depends on ${depends_on}"
        return 0
    fi
    
    jq ".dependencies[\"${task_id}\"] += [\"${depends_on}\"] | .lastUpdated = \"$(date -Iseconds)\"" \
        "${DEPS_FILE}" > "${temp_file}"
    mv "${temp_file}" "${DEPS_FILE}"
    
    echo "✅ Added dependency: ${task_id} depends on ${depends_on}"
}

# Remove dependency
remove_dependency() {
    local task_id="$1"
    local depends_on="$2"
    
    init_deps
    
    local temp_file=$(mktemp)
    jq ".dependencies[\"${task_id}\"] = [.dependencies[\"${task_id}\"][] | select(. != \"${depends_on}\")] | .lastUpdated = \"$(date -Iseconds)\"" \
        "${DEPS_FILE}" > "${temp_file}"
    mv "${temp_file}" "${DEPS_FILE}"
    
    echo "✅ Removed dependency: ${task_id} no longer depends on ${depends_on}"
}

# Check if task dependencies are met
check_dependencies() {
    local task_id="$1"
    
    init_deps
    
    local deps=$(jq -r ".dependencies[\"${task_id}\"] // []" "${DEPS_FILE}")
    local all_met=true
    local blocking=""
    
    for dep in $(echo "${deps}" | jq -r '.[]'); do
        # Check if dependency is done
        local dep_status=$(grep -A 5 "### ${dep}:" "${TASKS_FILE}" 2>/dev/null | grep "Status:" | head -1 | sed 's/.*Status: //' | tr -d ' ' || echo "unknown")
        
        if [[ "${dep_status}" != "Done" && "${dep_status}" != "done" ]]; then
            all_met=false
            blocking="${blocking} ${dep} (${dep_status})"
        fi
    done
    
    if [[ "${all_met}" == "true" ]]; then
        echo "✅ All dependencies met for ${task_id}"
        return 0
    else
        echo "❌ ${task_id} is blocked by:${blocking}"
        return 1
    fi
}

# Check for circular dependency
check_circular() {
    local task_id="$1"
    local depends_on="$2"
    
    # Simple check: does depends_on already depend on task_id?
    local deps=$(jq -r ".dependencies[\"${depends_on}\"] // []" "${DEPS_FILE}")
    
    if echo "${deps}" | jq -e "index(\"${task_id}\")" > /dev/null 2>&1; then
        return 0  # Circular detected
    fi
    
    # Recursive check would go here for deeper cycles
    return 1  # No circular detected
}

# List all blocked tasks
list_blocked() {
    init_deps
    
    echo "## Blocked Tasks"
    echo ""
    
    for task_id in $(jq -r '.dependencies | keys[]' "${DEPS_FILE}"); do
        if ! check_dependencies "${task_id}" > /dev/null 2>&1; then
            local deps=$(jq -r ".dependencies[\"${task_id}\"][]" "${DEPS_FILE}")
            echo "- ${task_id}: blocked by ${deps}"
        fi
    done
}

# List tasks ready to start
list_ready() {
    init_deps
    
    echo "## Tasks Ready to Start"
    echo ""
    
    for task_id in $(jq -r '.dependencies | keys[]' "${DEPS_FILE}"); do
        if check_dependencies "${task_id}" > /dev/null 2>&1; then
            local status=$(grep -A 5 "### ${task_id}:" "${TASKS_FILE}" 2>/dev/null | grep "Status:" | head -1 | sed 's/.*Status: //' | tr -d ' ' || echo "unknown")
            if [[ "${status}" == "Todo" || "${status}" == "todo" ]]; then
                echo "- ${task_id}"
            fi
        fi
    done
}

# Show dependency tree
show_tree() {
    local task_id="${1:-}"
    
    init_deps
    
    if [[ -n "${task_id}" ]]; then
        echo "## Dependency Tree for ${task_id}"
        show_deps "${task_id}" 0
    else
        echo "## All Dependencies"
        for t in $(jq -r '.dependencies | keys[]' "${DEPS_FILE}"); do
            echo ""
            echo "${t}:"
            for dep in $(jq -r ".dependencies[\"${t}\"][]" "${DEPS_FILE}"); do
                echo "  └── ${dep}"
            done
        done
    fi
}

show_deps() {
    local task_id="$1"
    local indent="$2"
    
    local deps=$(jq -r ".dependencies[\"${task_id}\"] // []" "${DEPS_FILE}")
    
    for dep in $(echo "${deps}" | jq -r '.[]'); do
        local prefix=$(printf '%*s' "${indent}" '' | tr ' ' ' ')
        echo "${prefix}└── ${dep}"
        show_deps "${dep}" $((indent + 2))
    done
}

# Main execution
main() {
    local action="${1:-}"
    
    case "${action}" in
        add)
            add_dependency "${2}" "${3}"
            ;;
        remove)
            remove_dependency "${2}" "${3}"
            ;;
        check)
            check_dependencies "${2}"
            ;;
        blocked)
            list_blocked
            ;;
        ready)
            list_ready
            ;;
        tree)
            show_tree "${2:-}"
            ;;
        *)
            echo "Usage: $0 <action> [args]"
            echo ""
            echo "Actions:"
            echo "  add <task-id> <depends-on>  Add dependency"
            echo "  remove <task-id> <depends-on>  Remove dependency"
            echo "  check <task-id>  Check if dependencies are met"
            echo "  blocked  List all blocked tasks"
            echo "  ready  List tasks ready to start"
            echo "  tree [task-id]  Show dependency tree"
            ;;
    esac
}

main "$@"