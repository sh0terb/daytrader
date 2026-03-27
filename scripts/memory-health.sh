#!/usr/bin/env bash
# memory-health.sh
# Checks memory system health and reports status.
# Usage: memory-health.sh [--json] [--quiet]
# Exit code: 0 = healthy, 1 = warnings, 2 = errors

WORKSPACE="${WORKSPACE:-$HOME/.openclaw/workspace}"
MEMORY_DIR="$WORKSPACE/memory"
TODAY=$(date +%Y-%m-%d)
YEAR=$(date +%Y)
MONTH=$(date +%m)
JSON="${1:-}"
QUIET="${2:-}"

ERRORS=0
WARNINGS=0
NOTES=()
WARN_MSGS=()
ERR_MSGS=()

# --- Checks ---

# 1. Required directories exist
for dir in daily topics projects templates index tracking archived-sessions discord; do
  if [[ ! -d "$MEMORY_DIR/$dir" ]]; then
    ERR_MSGS+=("Missing directory: memory/$dir")
    ((ERRORS++))
  fi
done

# 2. Today's daily log exists
DAILY_LOG="$MEMORY_DIR/daily/$YEAR/$MONTH/$TODAY-daily-log.md"
if [[ ! -f "$DAILY_LOG" ]]; then
  WARN_MSGS+=("No daily log for today — run: scripts/memory-init.sh")
  ((WARNINGS++))
else
  NOTES+=("Daily log: ✅ $TODAY-daily-log.md")
fi

# 3. Index freshness (should be updated within 24h)
INDEX_FILE="$MEMORY_DIR/index/README.md"
if [[ ! -f "$INDEX_FILE" ]]; then
  WARN_MSGS+=("Master index missing — run: scripts/memory-index.sh")
  ((WARNINGS++))
else
  INDEX_AGE=$(( ($(date +%s) - $(stat -c %Y "$INDEX_FILE")) / 3600 ))
  if [[ $INDEX_AGE -gt 24 ]]; then
    WARN_MSGS+=("Master index is ${INDEX_AGE}h old — run: scripts/memory-index.sh")
    ((WARNINGS++))
  else
    NOTES+=("Index: ✅ Updated ${INDEX_AGE}h ago")
  fi
fi

# 4. File naming compliance
VALIDATE_OUT=$(bash "$WORKSPACE/scripts/validate-memory-names.sh" 2>/dev/null)
NAMING_ERRORS=$(echo "$VALIDATE_OUT" | grep "^❌ Errors:" | grep -o "[0-9]*" | head -1)
NAMING_WARNS=$(echo "$VALIDATE_OUT" | grep "^⚠️  Warnings:" | grep -o "[0-9]*" | head -1)
NAMING_ERRORS=${NAMING_ERRORS:-0}
NAMING_WARNS=${NAMING_WARNS:-0}
if [[ "$NAMING_ERRORS" -gt 0 ]]; then
  ERR_MSGS+=("$NAMING_ERRORS file naming errors — run: scripts/validate-memory-names.sh")
  ((ERRORS++))
elif [[ "$NAMING_WARNS" -gt 0 ]]; then
  WARN_MSGS+=("$NAMING_WARNS file naming warnings — run: scripts/validate-memory-names.sh")
  ((WARNINGS++))
else
  NOTES+=("Naming: ✅ All files compliant")
fi

# 5. Session-reset accumulation (warn if >20 unarchived)
UNARCHIVED_RESETS=$(find "$MEMORY_DIR/daily" -name "*session-reset*" | wc -l | tr -d ' ')
if [[ $UNARCHIVED_RESETS -gt 20 ]]; then
  WARN_MSGS+=("$UNARCHIVED_RESETS unarchived session-reset files — run: scripts/memory-cleanup.sh")
  ((WARNINGS++))
else
  NOTES+=("Session resets: ✅ $UNARCHIVED_RESETS unarchived (threshold: 20)")
fi

# 6. Storage check
MEMORY_MB=$(du -sm "$MEMORY_DIR" 2>/dev/null | cut -f1)
if [[ -n "$MEMORY_MB" ]]; then
  if [[ $MEMORY_MB -gt 500 ]]; then
    WARN_MSGS+=("Memory dir is ${MEMORY_MB}MB — consider archiving old files")
    ((WARNINGS++))
  else
    NOTES+=("Storage: ✅ ${MEMORY_MB}MB")
  fi
fi

# 7. .openclawignore exists
if [[ ! -f "$MEMORY_DIR/.openclawignore" ]]; then
  WARN_MSGS+=(".openclawignore missing — run: scripts/memory-init.sh")
  ((WARNINGS++))
else
  NOTES+=(".openclawignore: ✅ present")
fi

# --- Stats ---
DAILY_COUNT=$(find "$MEMORY_DIR/daily" -name "*.md" | wc -l | tr -d ' ')
TOPIC_COUNT=$(find "$MEMORY_DIR/topics" -name "*.md" | wc -l | tr -d ' ')
PROJECT_COUNT=$(find "$MEMORY_DIR/projects" -name "*.md" | wc -l | tr -d ' ')
DISCORD_COUNT=$(find "$MEMORY_DIR/discord" -name "*.md" | wc -l | tr -d ' ')

# --- Output ---
if [[ "$JSON" == "--json" ]]; then
  STATUS="healthy"
  [[ $WARNINGS -gt 0 ]] && STATUS="warning"
  [[ $ERRORS -gt 0 ]] && STATUS="error"

  python3 -c "
import json, sys
data = {
  'status': '$STATUS',
  'errors': $ERRORS,
  'warnings': $WARNINGS,
  'stats': {
    'daily': $DAILY_COUNT,
    'topics': $TOPIC_COUNT,
    'projects': $PROJECT_COUNT,
    'discord': $DISCORD_COUNT,
    'storage_mb': ${MEMORY_MB:-0}
  },
  'messages': {
    'errors': $(python3 -c "import json; print(json.dumps($(printf '%s\n' "${ERR_MSGS[@]}" | python3 -c 'import json,sys; print(json.dumps([l.strip() for l in sys.stdin]))'))" 2>/dev/null || echo '[]'),
    'warnings': $(python3 -c "import json; print(json.dumps($(printf '%s\n' "${WARN_MSGS[@]}" | python3 -c 'import json,sys; print(json.dumps([l.strip() for l in sys.stdin]))'))" 2>/dev/null || echo '[]')
  }
}
print(json.dumps(data, indent=2))
"
  exit $([[ $ERRORS -gt 0 ]] && echo 2 || ([[ $WARNINGS -gt 0 ]] && echo 1 || echo 0))
fi

# Human output
echo "🏥 Memory System Health Check — $(date)"
echo "Stats: $DAILY_COUNT daily · $TOPIC_COUNT topics · $PROJECT_COUNT projects · $DISCORD_COUNT discord"
echo ""

if [[ $ERRORS -eq 0 && $WARNINGS -eq 0 ]]; then
  echo "✅ All checks passed"
else
  [[ $ERRORS -gt 0 ]] && echo "❌ Errors ($ERRORS):"
  for msg in "${ERR_MSGS[@]}"; do echo "   ❌ $msg"; done
  [[ $WARNINGS -gt 0 ]] && echo "⚠️  Warnings ($WARNINGS):"
  for msg in "${WARN_MSGS[@]}"; do echo "   ⚠️  $msg"; done
fi

if [[ "$QUIET" != "--quiet" ]]; then
  echo ""
  echo "Notes:"
  for note in "${NOTES[@]}"; do echo "   $note"; done
fi

[[ $ERRORS -gt 0 ]] && exit 2
[[ $WARNINGS -gt 0 ]] && exit 1
exit 0
