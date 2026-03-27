#!/bin/bash
# Spawn Agent - Native Wrapper
# Usage: ./spawn-agent-native.sh <agent> "<task>" [timeout]

AGENT=${1:-tech-agent}
TASK="$2"
TIMEOUT=${3:-600}

if [ -z "$TASK" ]; then
    echo "Usage: $0 <agent> \"<task>\" [timeout]"
    exit 1
fi

openclaw agent --agent "$AGENT" --message "$TASK" --timeout "$TIMEOUT"
