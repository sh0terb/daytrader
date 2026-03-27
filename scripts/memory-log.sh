#!/usr/bin/env bash
# memory-log.sh
# Append a timestamped entry to today's daily log.
# Usage: memory-log.sh "your message here"
#        memory-log.sh --section "Decisions Made" "decided to use sqlite"
#
# Options:
#   --section <name>   Append under a specific section header (default: Progress Log)
#   --objective        Append to Key Objectives section
#   --next             Append to Next Steps section
#   --blocker          Append to Blockers / Issues section
#   --decision         Append to Decisions Made section

WORKSPACE="${WORKSPACE:-$HOME/.openclaw/workspace}"
MEMORY_DIR="$WORKSPACE/memory"
TODAY=$(date +%Y-%m-%d)
YEAR=$(date +%Y)
MONTH=$(date +%m)
DOW=$(date +%A)
TIMESTAMP=$(date +"%H:%M")
DAILY_DIR="$MEMORY_DIR/daily/$YEAR/$MONTH"
DAILY_LOG="$DAILY_DIR/$TODAY-daily-log.md"

SECTION="Progress Log"
MESSAGE=""

# Parse args
while [[ $# -gt 0 ]]; do
  case "$1" in
    --section)   shift; SECTION="$1" ;;
    --objective) SECTION="Key Objectives" ;;
    --next)      SECTION="Next Steps" ;;
    --blocker)   SECTION="Blockers / Issues" ;;
    --decision)  SECTION="Decisions Made" ;;
    *)           MESSAGE="$1" ;;
  esac
  shift
done

if [[ -z "$MESSAGE" ]]; then
  echo "Usage: memory-log.sh [--section <name>|--objective|--next|--blocker|--decision] \"message\""
  exit 1
fi

# Create daily log if missing
if [[ ! -f "$DAILY_LOG" ]]; then
  mkdir -p "$DAILY_DIR"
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
  echo "📄 Created new daily log: $DAILY_LOG"
fi

# Format the entry
ENTRY="- **$TIMESTAMP** — $MESSAGE"

# Replace placeholder lines in first use
if grep -q "_No entries yet\._" "$DAILY_LOG" && [[ "$SECTION" == "Progress Log" ]]; then
  sed -i "s/_No entries yet\._/$ENTRY/" "$DAILY_LOG"
elif grep -q "_None yet\._" "$DAILY_LOG" && [[ "$SECTION" == "Decisions Made" ]]; then
  sed -i "s/_None yet\._/$ENTRY/" "$DAILY_LOG"
elif grep -q "_None\._" "$DAILY_LOG" && [[ "$SECTION" == "Blockers / Issues" ]]; then
  sed -i "s/_None\._/$ENTRY/" "$DAILY_LOG"
else
  # Append after the section header
  # Find line number of section, insert after it
  LINE=$(grep -n "^## $SECTION" "$DAILY_LOG" | head -1 | cut -d: -f1)
  if [[ -z "$LINE" ]]; then
    # Section doesn't exist — append new section at end (before ---)
    DIVIDER_LINE=$(grep -n "^---$" "$DAILY_LOG" | tail -1 | cut -d: -f1)
    if [[ -n "$DIVIDER_LINE" ]]; then
      sed -i "${DIVIDER_LINE}i\\\\n## $SECTION\\n\\n$ENTRY\\n" "$DAILY_LOG"
    else
      printf "\n## %s\n\n%s\n" "$SECTION" "$ENTRY" >> "$DAILY_LOG"
    fi
  else
    # Insert after the section header (skip blank lines after header)
    INSERT_LINE=$((LINE + 2))
    sed -i "${INSERT_LINE}i\\$ENTRY" "$DAILY_LOG"
  fi
fi

echo "✅ Logged to [$SECTION] in $DAILY_LOG"
echo "   $ENTRY"
