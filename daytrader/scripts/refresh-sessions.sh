#!/bin/bash
# Session Refresher
# Rotates the active session ID for agents driven by frequent cron heartbeats
# to prevent JSONL compaction bloat and context degradation.

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
LOG_FILE="${SCRIPT_DIR}/../logs/session-refresh.log"
AGENT_BASE="/home/sh0ter/.openclaw/agents"

# Mapping of agents to update their session ID mapping
AGENTS=("quant-agent" "executor-agent" "ops-agent" "researcher-agent" "tech-agent" "focus-agent" "legal-agent" "media-agent")

mkdir -p "$(dirname "$LOG_FILE")"

log() {
    echo "[$(date '+%Y-%m-%d %H:%M:%S')] $1" >> "$LOG_FILE"
}

log "=== Session Refresh Started ==="

for agent in "${AGENTS[@]}"; do
    session_dir="${AGENT_BASE}/${agent}/sessions"
    
    if [[ ! -d "$session_dir" ]]; then
        continue
    fi
    
    # We trigger a refresh simply by sending a "system context reset" message
    # using openclaw without a specific session-id. OpenClaw routes to the main
    # active session but we can configure it to start a new one or clear context.
    # The most robust context refresh in Openclaw is to just let the daily reset
    # script handle archiving, but to prevent the active session from dragging 
    # forward too much history, we just send a terminal flush command if needed.
    
    # Actually, the cleaner approach for DayTrader is to generate a new active session UUID 
    # and update sessions.json to point the channel to the new session.
    sessions_json="${session_dir}/sessions.json"
    
    if [[ -f "$sessions_json" ]]; then
        # Check if the channel is mapped (e.g. general, or the discord channel ID)
        # We will just generate a new session ID for the primary mapping.
        
        # Simple string replacement for existing active session ID if it exists in sessions.json
        # This forces the agent router to create a new session next heartbeat.
        
        NEW_UUID=$(uuidgen)
        # We move the old sessions.json out of the way. Openclaw will recreate it
        # on the next heartbeat, generating a fresh session ID naturally.
        mv "$sessions_json" "${sessions_json}.old"
        log "Forced session rotation for ${agent} (cleared sessions.json)"
        
        # Optional: Prime the pump with a context-clearing message so the new session
        # isn't completely empty before the next heartbeat.
        # This is overkill, the cron heartbeat will arrive in ~5 mins anyway.
    else
        log "No sessions.json found for ${agent}, skipping."
    fi
done

log "=== Session Refresh Complete ==="
exit 0
