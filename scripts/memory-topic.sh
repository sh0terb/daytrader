#!/usr/bin/env bash
# memory-topic.sh
# Create a new topic page or append a note to an existing one.
# Usage: 
#   memory-topic.sh "topic-slug" "note or content"
#   memory-topic.sh "focus-patterns" "RJ works best in 90-minute sprints"
#   memory-topic.sh --list   (list all topics)
#
# If the topic file doesn't exist, creates it from template.
# If it exists, appends the note under ## Notes.

WORKSPACE="${WORKSPACE:-$HOME/.openclaw/workspace}"
MEMORY_DIR="$WORKSPACE/memory"
TOPICS_DIR="$MEMORY_DIR/topics"
TODAY=$(date +%Y-%m-%d)
TIMESTAMP=$(date +"%Y-%m-%d %H:%M")

if [[ "$1" == "--list" ]]; then
  echo "📌 Topics:"
  for f in "$TOPICS_DIR"/*.md; do
    base=$(basename "$f" .md)
    # Extract first line of overview
    overview=$(grep -A2 "## Overview" "$f" 2>/dev/null | tail -1 | sed 's/^_//;s/_$//')
    echo "  $base"
    [[ -n "$overview" && "$overview" != "## Overview" ]] && echo "    → $overview"
  done
  exit 0
fi

SLUG="$1"
MESSAGE="$2"

if [[ -z "$SLUG" ]]; then
  echo "Usage: memory-topic.sh <topic-slug> [\"note\"]"
  echo "       memory-topic.sh --list"
  exit 1
fi

# Normalize slug: lowercase, hyphens
SLUG=$(echo "$SLUG" | tr '[:upper:]' '[:lower:]' | tr ' ' '-' | tr -cd 'a-z0-9-')

# Find existing file (any date prefix matching slug)
EXISTING=$(find "$TOPICS_DIR" -name "*-${SLUG}.md" | sort | tail -1)

if [[ -z "$EXISTING" ]]; then
  # Create new topic from template
  TOPIC_FILE="$TOPICS_DIR/$TODAY-$SLUG.md"
  TOPIC_TITLE=$(echo "$SLUG" | tr '-' ' ' | awk '{for(i=1;i<=NF;i++) $i=toupper(substr($i,1,1))tolower(substr($i,2))}1')
  cat > "$TOPIC_FILE" <<EOF
# $TOPIC_TITLE

**Topic:** $TOPIC_TITLE
**Created:** $TODAY
**Status:** Active

---

## Overview

_Brief description of this topic._

## Key Information

- 

## Related Files

- 

## Notes

$([ -n "$MESSAGE" ] && echo "- **$TIMESTAMP** — $MESSAGE" || echo "_Add notes here._")

---
*Last updated: $TODAY*
EOF
  echo "✅ Created topic: $TOPIC_FILE"
else
  # Append note to existing topic
  TOPIC_FILE="$EXISTING"
  if [[ -n "$MESSAGE" ]]; then
    NOTE_ENTRY="- **$TIMESTAMP** — $MESSAGE"
    # Find Notes section and append
    LINE=$(grep -n "^## Notes" "$TOPIC_FILE" | head -1 | cut -d: -f1)
    if [[ -z "$LINE" ]]; then
      # Add Notes section before the closing ---
      DIVIDER_LINE=$(grep -n "^---$" "$TOPIC_FILE" | tail -1 | cut -d: -f1)
      if [[ -n "$DIVIDER_LINE" ]]; then
        sed -i "${DIVIDER_LINE}i\\\\n## Notes\\n\\n$NOTE_ENTRY\\n" "$TOPIC_FILE"
      else
        printf "\n## Notes\n\n%s\n" "$NOTE_ENTRY" >> "$TOPIC_FILE"
      fi
    else
      INSERT_LINE=$((LINE + 2))
      sed -i "${INSERT_LINE}i\\$NOTE_ENTRY" "$TOPIC_FILE"
    fi
    # Update last-updated timestamp
    sed -i "s/\*Last updated:.*\*/*Last updated: $TODAY*/" "$TOPIC_FILE"
    echo "✅ Appended note to: $TOPIC_FILE"
    echo "   $NOTE_ENTRY"
  else
    echo "ℹ️  Topic exists: $TOPIC_FILE"
    echo "   (no message provided — nothing appended)"
  fi
fi
