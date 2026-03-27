#!/bin/bash
# Session Lock Cleanup Script
# Removes stale session locks that accumulate from crashed/timed-out agents
# Run via cron every 15-30 minutes or on-demand

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
LOG_DIR="$HOME/.openclaw/workspace/logs"
LOG_FILE="$LOG_DIR/session-lock-cleanup.log"
STATE_DIR="$HOME/.openclaw"
STALE_THRESHOLD_MINUTES=${STALE_THRESHOLD_MINUTES:-30}

# Ensure log directory exists
mkdir -p "$LOG_DIR"

log() {
    echo "[$(date '+%Y-%m-%d %H:%M:%S')] $1" >> "$LOG_FILE"
}

# Find and count stale locks
count_locks() {
    find "$STATE_DIR/agents" -name "*.lock" -type f 2>/dev/null | wc -l
}

# Remove locks older than threshold
cleanup_stale_locks() {
    local threshold_secs=$((STALE_THRESHOLD_MINUTES * 60))
    local count_before=$(count_locks)
    
    log "Starting cleanup (threshold: ${STALE_THRESHOLD_MINUTES}m, locks before: $count_before)"
    
    # Find locks older than threshold
    local removed=0
    while IFS= read -r lockfile; do
        if [ -n "$lockfile" ]; then
            local lock_age_secs=$(( $(date +%s) - $(stat -c %Y "$lockfile" 2>/dev/null || echo 0) ))
            if [ "$lock_age_secs" -gt "$threshold_secs" ]; then
                rm -f "$lockfile" && log "Removed stale lock: $lockfile (age: ${lock_age_secs}s)" && ((removed++)) || true
            fi
        fi
    done < <(find "$STATE_DIR/agents" -name "*.lock" -type f 2>/dev/null)
    
    local count_after=$(count_locks)
    log "Cleanup complete. Removed: $removed, Remaining: $count_after"
    
    echo "$removed"
}

# Alternative: Use openclaw doctor if available
cleanup_with_doctor() {
    if command -v openclaw &>/dev/null; then
        log "Running openclaw doctor --fix for session locks..."
        openclaw doctor --fix --non-interactive 2>&1 | tee -a "$LOG_FILE" || true
    else
        log "openclaw not found, using manual cleanup"
        cleanup_stale_locks
    fi
}

# Main
main() {
    log "=== Session Lock Cleanup Started ==="
    
    local locks_before=$(count_locks)
    log "Current lock count: $locks_before"
    
    if [ "$locks_before" -eq 0 ]; then
        log "No locks to clean. Done."
        exit 0
    fi
    
    # Prefer openclaw doctor if available
    cleanup_with_doctor
    
    local locks_after=$(count_locks)
    log "Final lock count: $locks_after"
    log "=== Session Lock Cleanup Complete ==="
}

main "$@"