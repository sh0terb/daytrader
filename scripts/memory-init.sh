#!/usr/bin/env bash
# memory-init.sh
# Initialize or verify memory directory structure.
# Creates today's daily log if it doesn't exist.
# Usage: memory-init.sh [--check-only]

WORKSPACE="${WORKSPACE:-$HOME/.openclaw/workspace}"
MEMORY_DIR="$WORKSPACE/memory"
TEMPLATE_DIR="$MEMORY_DIR/templates"
CHECK_ONLY="${1:-}"
TODAY=$(date +%Y-%m-%d)
YEAR=$(date +%Y)
MONTH=$(date +%m)
DAILY_DIR="$MEMORY_DIR/daily/$YEAR/$MONTH"

# Required top-level directories
REQUIRED_DIRS=(
  "$MEMORY_DIR/daily/$YEAR/$MONTH"
  "$MEMORY_DIR/topics"
  "$MEMORY_DIR/projects"
  "$MEMORY_DIR/templates"
  "$MEMORY_DIR/index"
  "$MEMORY_DIR/checkpoints"
  "$MEMORY_DIR/discord"
  "$MEMORY_DIR/archived-sessions"
  "$MEMORY_DIR/tracking"
  "$MEMORY_DIR/dashboard"
  "$MEMORY_DIR/openclaw-docs"
)

echo "🏗️  Memory Init - $(date)"
echo "Workspace: $WORKSPACE"

# --- Check/create directories ---
MISSING=0
for dir in "${REQUIRED_DIRS[@]}"; do
  if [[ ! -d "$dir" ]]; then
    if [[ "$CHECK_ONLY" == "--check-only" ]]; then
      echo "❌ MISSING dir: $dir"
      ((MISSING++))
    else
      mkdir -p "$dir"
      echo "✅ Created: $dir"
    fi
  fi
done

if [[ "$CHECK_ONLY" == "--check-only" && $MISSING -eq 0 ]]; then
  echo "✅ All required directories exist"
fi

# --- Create today's daily log if missing ---
DAILY_LOG="$DAILY_DIR/$TODAY-daily-log.md"
if [[ ! -f "$DAILY_LOG" ]]; then
  if [[ "$CHECK_ONLY" == "--check-only" ]]; then
    echo "⚠️  No daily log for today: $DAILY_LOG"
  else
    DOW=$(date +%A)
    cat > "$DAILY_LOG" <<EOF
# Daily Log - $TODAY ($DOW)

## Key Objectives

- 

## Progress Log

_No entries yet._

## Decisions Made

_None yet._

## Blockers / Issues

_None._

## Next Steps

- 

---
*Created: $(date)*
EOF
    echo "✅ Created daily log: $DAILY_LOG"
  fi
else
  echo "✅ Daily log exists: $DAILY_LOG"
fi

# --- Verify .openclawignore ---
IGNORE_FILE="$MEMORY_DIR/.openclawignore"
if [[ ! -f "$IGNORE_FILE" ]]; then
  if [[ "$CHECK_ONLY" != "--check-only" ]]; then
    cat > "$IGNORE_FILE" <<EOF
# .openclawignore - Files excluded from memory processing
agent-comms.db
agent-comms-schema.sql
tracking/*.json
EOF
    echo "✅ Created .openclawignore"
  else
    echo "⚠️  Missing .openclawignore"
  fi
fi

echo "---"
echo "✅ memory-init complete"
