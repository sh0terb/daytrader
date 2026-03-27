#!/usr/bin/env bash
# memory-index.sh
# Generates memory/index/README.md — smart navigation index
# Filters session-resets from "recent" view, includes first-line summaries
# Usage: memory-index.sh [--verbose]

WORKSPACE="${WORKSPACE:-$HOME/.openclaw/workspace}"
MEMORY_DIR="$WORKSPACE/memory"
INDEX_DIR="$MEMORY_DIR/index"
INDEX_FILE="$INDEX_DIR/README.md"
TODAY=$(date +%Y-%m-%d)
VERBOSE="${1:-}"

mkdir -p "$INDEX_DIR"

echo "📑 Memory Index Generator - $(date)"

# --- Helper: extract a 1-line description from a file ---
get_summary() {
  local f="$1"
  local summary

  # 1. Try ## Conversation Summary section first
  summary=$(awk '/^## Conversation Summary/{found=1; next} found && /^[^#\-\*\n]/{print; exit} found && /^- /{sub(/^- /,""); print; exit}' "$f" 2>/dev/null | head -1 | cut -c1-80)
  [[ -n "$summary" ]] && echo "$summary" && return

  # 2. Try first non-metadata, non-empty, non-header line
  summary=$(grep -v "^#" "$f" 2>/dev/null \
    | grep -v "^\*\*Session" \
    | grep -v "^\*\*Session ID" \
    | grep -v "^\*\*Source" \
    | grep -v "^\*\*Date" \
    | grep -v "^\*\*Day" \
    | grep -v "^---" \
    | grep -v "^$" \
    | grep -v "^_No entries" \
    | head -1 | sed 's/^- //' | cut -c1-80)
  echo "$summary"
}

# --- Recent substantive daily logs (last 14 days, no session-resets) ---
SUBSTANTIVE_DAILY=""
SESSION_RESET_COUNT=0
while IFS= read -r -d '' f; do
  base=$(basename "$f" .md)
  rel="${f#$MEMORY_DIR/}"
  if [[ "$base" == *"session-reset"* ]]; then
    ((SESSION_RESET_COUNT++))
    continue
  fi
  summary=$(get_summary "$f")
  entry="- [$base](../$rel)"
  [[ -n "$summary" ]] && entry="$entry — *$summary*"
  SUBSTANTIVE_DAILY+="$entry"$'\n'
done < <(find "$MEMORY_DIR/daily" -name "*.md" -print0 | sort -z | tail -z -n 30)

[[ -z "$SUBSTANTIVE_DAILY" ]] && SUBSTANTIVE_DAILY="_No substantive logs yet._"$'\n'

# --- All session-resets archive note ---
TOTAL_RESETS=$(find "$MEMORY_DIR/daily" -name "*session-reset*" | wc -l | tr -d ' ')
ARCHIVED_RESETS=$(find "$MEMORY_DIR/archived-sessions" -name "*session-reset*" 2>/dev/null | wc -l | tr -d ' ')

# --- Topics with summaries ---
TOPIC_ENTRIES=""
while IFS= read -r -d '' f; do
  base=$(basename "$f" .md)
  rel="${f#$MEMORY_DIR/}"
  # Extract overview or first notable line
  overview=$(grep -A2 "^## Overview" "$f" 2>/dev/null | grep -v "^##" | grep -v "^_" | grep -v "^$" | head -1 | cut -c1-70)
  status=$(grep "^\*\*Status:\*\*" "$f" 2>/dev/null | head -1 | sed 's/\*\*Status:\*\* //' | tr -d '*')
  entry="- [$base](../$rel)"
  [[ -n "$status" ]] && entry="$entry \`$status\`"
  [[ -n "$overview" ]] && entry="$entry — *$overview*"
  TOPIC_ENTRIES+="$entry"$'\n'
done < <(find "$MEMORY_DIR/topics" -name "*.md" -print0 | sort -z -r)

[[ -z "$TOPIC_ENTRIES" ]] && TOPIC_ENTRIES="_No topics yet._"$'\n'

# --- Projects with status ---
PROJECT_ENTRIES=""
while IFS= read -r -d '' f; do
  base=$(basename "$f" .md)
  rel="${f#$MEMORY_DIR/}"
  status=$(grep "^\*\*Status:\*\*" "$f" 2>/dev/null | head -1 | sed 's/\*\*Status:\*\* //' | tr -d '*')
  priority=$(grep "^\*\*Priority:\*\*" "$f" 2>/dev/null | head -1 | sed 's/\*\*Priority:\*\* //' | tr -d '*')
  last_updated=$(grep "^\*Last updated:" "$f" 2>/dev/null | tail -1 | sed 's/\*Last updated: //;s/\*//')
  entry="- [$base](../$rel)"
  [[ -n "$status" ]] && entry="$entry \`$status\`"
  [[ -n "$last_updated" ]] && entry="$entry — updated $last_updated"
  PROJECT_ENTRIES+="$entry"$'\n'
done < <(find "$MEMORY_DIR/projects" -name "*.md" -print0 | sort -z -r)

[[ -z "$PROJECT_ENTRIES" ]] && PROJECT_ENTRIES="_No projects yet._"$'\n'

# --- Stats ---
DAILY_COUNT=$(find "$MEMORY_DIR/daily" -name "*.md" | wc -l | tr -d ' ')
TOPIC_COUNT=$(find "$MEMORY_DIR/topics" -name "*.md" | wc -l | tr -d ' ')
PROJECT_COUNT=$(find "$MEMORY_DIR/projects" -name "*.md" | wc -l | tr -d ' ')
DISCORD_COUNT=$(find "$MEMORY_DIR/discord" -name "*.md" | wc -l | tr -d ' ')
SUBSTANTIVE_COUNT=$(find "$MEMORY_DIR/daily" -name "*.md" ! -name "*session-reset*" | wc -l | tr -d ' ')

# --- Write master index ---
cat > "$INDEX_FILE" <<INDEXEOF
# Memory Index

**Generated:** $TODAY  
**Stats:** $DAILY_COUNT daily logs ($SUBSTANTIVE_COUNT substantive, $TOTAL_RESETS session-resets) · $TOPIC_COUNT topics · $PROJECT_COUNT projects · $DISCORD_COUNT discord archives

---

## 📅 Recent Daily Logs

> Session-reset files ($TOTAL_RESETS total, $ARCHIVED_RESETS archived) are excluded. See [archived-sessions/](../archived-sessions/) or run \`memory-search.sh "session-reset"\`.

$SUBSTANTIVE_DAILY
## 📌 Topics

$TOPIC_ENTRIES
## 🗂️ Projects

$PROJECT_ENTRIES
---

## 🔍 Quick Search

\`\`\`bash
scripts/memory-search.sh "query"               # all memory
scripts/memory-search.sh "query" --daily       # daily logs only
scripts/memory-search.sh "query" --topic       # topics only
scripts/memory-search.sh "query" --project     # projects only
scripts/memory-search.sh "query" --discord     # discord archives only
scripts/memory-search.sh "query" --date YYYY-MM-DD
\`\`\`

## 🧰 Quick Capture

\`\`\`bash
scripts/memory-log.sh "message"                # today's progress log
scripts/memory-log.sh --decision "message"     # today's decisions
scripts/memory-log.sh --next "message"         # today's next steps
scripts/memory-topic.sh "slug" "note"          # topic page
scripts/memory-project.sh "slug" "update"      # project page
\`\`\`

## 📁 Directory Reference

| Directory | Purpose |
|-----------|---------|
| \`daily/YYYY/MM/\` | Chronological session logs (substantive + session-resets) |
| \`topics/\` | Thematic knowledge pages |
| \`projects/\` | Project-specific memory |
| \`discord/\` | Discord channel archives |
| \`templates/\` | File creation templates |
| \`tracking/\` | JSON state tracking files |
| \`archived-sessions/\` | Old session summaries |
| \`index/\` | This file + sub-indexes |

---
*Auto-generated by memory-index.sh — run anytime to refresh*
INDEXEOF

echo "✅ Master index written: $INDEX_FILE"

# --- Generate topic sub-index ---
TOPIC_INDEX="$INDEX_DIR/topics.md"
cat > "$TOPIC_INDEX" <<TIDXEOF
# Topic Index

**Generated:** $TODAY | $TOPIC_COUNT topics total

---

$TOPIC_ENTRIES
---
*Auto-generated by memory-index.sh*
TIDXEOF
echo "✅ Topic index written: $TOPIC_INDEX"

# --- Generate project sub-index ---
PROJECT_INDEX="$INDEX_DIR/projects.md"
cat > "$PROJECT_INDEX" <<PIDXEOF
# Project Index

**Generated:** $TODAY | $PROJECT_COUNT projects total

---

$PROJECT_ENTRIES
---
*Auto-generated by memory-index.sh*
PIDXEOF
echo "✅ Project index written: $PROJECT_INDEX"

# --- Generate daily log sub-index (all, chronological, grouped by month) ---
DAILY_INDEX="$INDEX_DIR/daily.md"
{
  echo "# Daily Log Index"
  echo ""
  echo "**Generated:** $TODAY | $DAILY_COUNT total ($SUBSTANTIVE_COUNT substantive, $TOTAL_RESETS session-resets)"
  echo ""
  echo "---"
  echo ""

  # Group by year/month
  prev_ym=""
  while IFS= read -r -d '' f; do
    base=$(basename "$f" .md)
    rel="${f#$MEMORY_DIR/}"
    ym=$(echo "$base" | cut -c1-7)  # YYYY-MM
    if [[ "$ym" != "$prev_ym" ]]; then
      [[ -n "$prev_ym" ]] && echo ""
      echo "## $ym"
      echo ""
      prev_ym="$ym"
    fi
    tag=""
    [[ "$base" == *"session-reset"* ]] && tag=" \`reset\`"
    echo "- [$base](../$rel)$tag"
  done < <(find "$MEMORY_DIR/daily" -name "*.md" -print0 | sort -z)

  echo ""
  echo "---"
  echo "*Auto-generated by memory-index.sh*"
} > "$DAILY_INDEX"
echo "✅ Daily index written: $DAILY_INDEX"
