#!/bin/bash
# DayTrader Session Reset Script
# Prevents session corruption from accumulating failed tool calls
# Run daily via cron

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
WORKSPACE="${SCRIPT_DIR}/.."
LOG_DIR="${WORKSPACE}/logs"
LOG_FILE="${LOG_DIR}/session-reset.log"
SESSION_SIZE_THRESHOLD_MB=${SESSION_SIZE_THRESHOLD_MB:-5}  # Reset if larger than 5MB

# Agents to manage
AGENTS=("quant-agent" "researcher-agent" "executor-agent")
AGENT_BASE="/home/sh0ter/.openclaw/agents"

mkdir -p "$LOG_DIR"

log() {
    echo "[$(date '+%Y-%m-%d %H:%M:%S')] $1" >> "$LOG_FILE"
}

reset_session() {
    local agent="$1"
    local session_dir="${AGENT_BASE}/${agent}/sessions"
    local archived=0
    local reset_count=0
    
    if [[ ! -d "$session_dir" ]]; then
        log "WARN: No session directory for ${agent}"
        return 0
    fi
    
    # Clear stale locks
    rm -f "${session_dir}"/*.lock 2>/dev/null || true
    
    # Archive sessions larger than threshold
    for jsonl in "${session_dir}"/*.jsonl; do
        if [[ -f "$jsonl" ]]; then
            local size_kb
            size_kb=$(du -k "$jsonl" | cut -f1)
            local size_mb=$((size_kb / 1024))
            
            if [[ $size_mb -ge $SESSION_SIZE_THRESHOLD_MB ]]; then
                local basename_jsonl
                basename_jsonl=$(basename "$jsonl")
                
                # Skip if already an archive file to prevent archive-archive-archive chaining
                if [[ "$basename_jsonl" == archive-* ]]; then
                    continue
                fi

                local archive_name
                archive_name="archive-$(date +%Y%m%d-%H%M%S)-${basename_jsonl}"
                mv "$jsonl" "${session_dir}/${archive_name}" 2>/dev/null || true
                log "Archived ${agent}/${basename_jsonl} (${size_mb}MB)"
                ((archived++)) || true
            fi
        fi
    done
    
    # If sessions.json is empty or missing, initialize it
    local sessions_file="${session_dir}/sessions.json"
    if [[ ! -f "$sessions_file" ]] || [[ ! -s "$sessions_file" ]]; then
        echo '{"sessions":{}}' > "$sessions_file"
        log "Initialized sessions.json for ${agent}"
    fi
    
    # Count remaining sessions
    local session_count
    session_count=$(ls -1 "${session_dir}"/*.jsonl 2>/dev/null | wc -l)
    
    log "${agent}: Archived ${archived} sessions, ${session_count} active sessions remaining"
}

# Main
log "=== Session Reset Started ==="

for agent in "${AGENTS[@]}"; do
    log "Processing ${agent}..."
    reset_session "$agent"
done

# Summary
log "=== Session Reset Complete ==="
log "Threshold: ${SESSION_SIZE_THRESHOLD_MB}MB"
log "Agents processed: ${#AGENTS[@]}"

# Exit cleanly
exit 0