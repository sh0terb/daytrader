#!/bin/bash
# Routing Decision - Native OpenClaw Integration
# Uses native sessions_spawn tool instead of shell-based spawning

source ./scripts/keyword-extractor.sh
source ./scripts/routing-scorer.sh

TASK="$1"
KEYWORDS=$(extract_keywords "$TASK")
BEST_AGENT=$(score_agents "$KEYWORDS")

# Use native spawning via openclaw agent
openclaw agent --agent "$BEST_AGENT" --message "$TASK" --timeout 600
