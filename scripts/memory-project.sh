#!/usr/bin/env bash
# memory-project.sh
# Create a new project memory page or append an update to an existing one.
# Usage:
#   memory-project.sh "project-slug" "update message"
#   memory-project.sh "janus-dashboard" "Phase 4 complete"
#   memory-project.sh --list   (list all projects with status)
#   memory-project.sh --status "project-slug" "🟢 Active"  (update status)
#
# If the project file doesn't exist, creates it from template.
# If it exists, appends update under ## Notes & Updates.

WORKSPACE="${WORKSPACE:-$HOME/.openclaw/workspace}"
MEMORY_DIR="$WORKSPACE/memory"
PROJECTS_DIR="$MEMORY_DIR/projects"
TODAY=$(date +%Y-%m-%d)
TIMESTAMP=$(date +"%Y-%m-%d %H:%M")

if [[ "$1" == "--list" ]]; then
  echo "🗂️  Projects:"
  for f in "$PROJECTS_DIR"/*.md; do
    [[ ! -f "$f" ]] && continue
    base=$(basename "$f" .md)
    status=$(grep "^\*\*Status:\*\*" "$f" 2>/dev/null | head -1 | sed 's/\*\*Status:\*\* //')
    echo "  $base"
    [[ -n "$status" ]] && echo "    → $status"
  done
  exit 0
fi

if [[ "$1" == "--status" ]]; then
  SLUG="$2"
  NEW_STATUS="$3"
  SLUG=$(echo "$SLUG" | tr '[:upper:]' '[:lower:]' | tr ' ' '-' | tr -cd 'a-z0-9-')
  EXISTING=$(find "$PROJECTS_DIR" -name "*-${SLUG}.md" | sort | tail -1)
  if [[ -z "$EXISTING" ]]; then
    echo "❌ Project not found: $SLUG"
    exit 1
  fi
  sed -i "s/^\*\*Status:\*\*.*/**Status:** $NEW_STATUS/" "$EXISTING"
  sed -i "s/\*Last updated:.*\*/*Last updated: $TODAY*/" "$EXISTING"
  echo "✅ Updated status in $EXISTING: $NEW_STATUS"
  exit 0
fi

SLUG="$1"
MESSAGE="$2"

if [[ -z "$SLUG" ]]; then
  echo "Usage: memory-project.sh <project-slug> [\"update message\"]"
  echo "       memory-project.sh --list"
  echo "       memory-project.sh --status <slug> \"status text\""
  exit 1
fi

SLUG=$(echo "$SLUG" | tr '[:upper:]' '[:lower:]' | tr ' ' '-' | tr -cd 'a-z0-9-')
EXISTING=$(find "$PROJECTS_DIR" -name "*-${SLUG}.md" | sort | tail -1)

if [[ -z "$EXISTING" ]]; then
  # Create new project from template
  PROJECT_FILE="$PROJECTS_DIR/$TODAY-$SLUG.md"
  PROJECT_TITLE=$(echo "$SLUG" | tr '-' ' ' | awk '{for(i=1;i<=NF;i++) $i=toupper(substr($i,1,1))tolower(substr($i,2))}1')
  cat > "$PROJECT_FILE" <<EOF
# $PROJECT_TITLE

**Project:** $PROJECT_TITLE
**Created:** $TODAY
**Status:** 🟢 Active
**Priority:** High / Medium / Low

---

## Overview

_Brief description of the project and its goals._

## Goals & Milestones

- [ ] Goal 1
- [ ] Goal 2

## Key Decisions

_Record significant decisions here._

## Resources & Links

- 

## Related Tasks

- 

## Notes & Updates

### $TODAY
$([ -n "$MESSAGE" ] && echo "- $MESSAGE" || echo "- Project initialized")

---
*Last updated: $TODAY*
EOF
  echo "✅ Created project: $PROJECT_FILE"
else
  # Append update to existing project
  PROJECT_FILE="$EXISTING"
  if [[ -n "$MESSAGE" ]]; then
    # Check if there's a today section under Notes & Updates
    TODAY_SECTION=$(grep -n "^### $TODAY$" "$PROJECT_FILE" | head -1 | cut -d: -f1)
    NOTES_SECTION=$(grep -n "^## Notes & Updates" "$PROJECT_FILE" | head -1 | cut -d: -f1)
    
    if [[ -n "$TODAY_SECTION" ]]; then
      # Insert after the today header
      INSERT_LINE=$((TODAY_SECTION + 1))
      sed -i "${INSERT_LINE}i\\- $MESSAGE" "$PROJECT_FILE"
    elif [[ -n "$NOTES_SECTION" ]]; then
      # Add today section
      INSERT_LINE=$((NOTES_SECTION + 1))
      sed -i "${INSERT_LINE}i\\\\n### $TODAY\\n- $MESSAGE" "$PROJECT_FILE"
    else
      # Add entire section
      DIVIDER_LINE=$(grep -n "^---$" "$PROJECT_FILE" | tail -1 | cut -d: -f1)
      if [[ -n "$DIVIDER_LINE" ]]; then
        sed -i "${DIVIDER_LINE}i\\\\n## Notes & Updates\\n\\n### $TODAY\\n- $MESSAGE\\n" "$PROJECT_FILE"
      else
        printf "\n## Notes & Updates\n\n### %s\n- %s\n" "$TODAY" "$MESSAGE" >> "$PROJECT_FILE"
      fi
    fi
    
    sed -i "s/\*Last updated:.*\*/*Last updated: $TODAY*/" "$PROJECT_FILE"
    echo "✅ Updated project: $PROJECT_FILE"
    echo "   [$TODAY] $MESSAGE"
  else
    echo "ℹ️  Project exists: $PROJECT_FILE"
    echo "   (no message provided — nothing appended)"
  fi
fi
