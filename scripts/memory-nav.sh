#!/usr/bin/env bash
# memory-nav.sh
# Adds or updates prev/next navigation footers on daily log files.
# Also updates the "last updated" line on topic/project files.
# Usage: memory-nav.sh [--dry-run]

WORKSPACE="${WORKSPACE:-$HOME/.openclaw/workspace}"
MEMORY_DIR="$WORKSPACE/memory"
DRY_RUN="${1:-}"
TODAY=$(date +%Y-%m-%d)

echo "🧭 Memory Navigation Builder - $(date)"
[[ "$DRY_RUN" == "--dry-run" ]] && echo "  (dry run)"

# Collect all substantive daily logs in order (exclude session-resets for nav chain)
mapfile -d '' DAILY_FILES < <(find "$MEMORY_DIR/daily" -name "*.md" ! -name "*session-reset*" -print0 | sort -z)
COUNT=${#DAILY_FILES[@]}

echo "  Found $COUNT substantive daily logs"

UPDATED=0
for i in "${!DAILY_FILES[@]}"; do
  f="${DAILY_FILES[$i]}"
  base=$(basename "$f" .md)
  rel_self="${f#$MEMORY_DIR/}"

  # Determine prev/next
  PREV_LINK=""
  NEXT_LINK=""

  if [[ $i -gt 0 ]]; then
    prev_f="${DAILY_FILES[$((i-1))]}"
    prev_base=$(basename "$prev_f" .md)
    prev_rel="${prev_f#$MEMORY_DIR/}"
    PREV_LINK="[← $prev_base](../$prev_rel)"
  fi

  if [[ $i -lt $((COUNT - 1)) ]]; then
    next_f="${DAILY_FILES[$((i+1))]}"
    next_base=$(basename "$next_f" .md)
    next_rel="${next_f#$MEMORY_DIR/}"
    NEXT_LINK="[$next_base →](../$next_rel)"
  fi

  # Build nav footer
  NAV_LINE="---"
  if [[ -n "$PREV_LINK" && -n "$NEXT_LINK" ]]; then
    NAV_CONTENT="$PREV_LINK | [📑 Index](../index/README.md) | $NEXT_LINK"
  elif [[ -n "$PREV_LINK" ]]; then
    NAV_CONTENT="$PREV_LINK | [📑 Index](../index/README.md)"
  elif [[ -n "$NEXT_LINK" ]]; then
    NAV_CONTENT="[📑 Index](../index/README.md) | $NEXT_LINK"
  else
    NAV_CONTENT="[📑 Index](../index/README.md)"
  fi

  NAV_BLOCK="<!-- nav -->
$NAV_LINE
$NAV_CONTENT
<!-- /nav -->"

  if [[ "$DRY_RUN" == "--dry-run" ]]; then
    echo "  [DRY] Would add nav to: $base"
    continue
  fi

  # Remove old nav block if present, then append new one
  if grep -q "<!-- nav -->" "$f"; then
    # Remove existing nav block (between <!-- nav --> and <!-- /nav -->)
    python3 -c "
import re, sys
content = open('$f').read()
content = re.sub(r'\n<!-- nav -->.*?<!-- /nav -->', '', content, flags=re.DOTALL)
open('$f', 'w').write(content)
" 2>/dev/null || sed -i '/<!-- nav -->/,/<!-- \/nav -->/d' "$f"
  fi

  # Append nav block
  printf "\n%s\n" "$NAV_BLOCK" >> "$f"
  ((UPDATED++))
done

echo "✅ Navigation added/updated on $UPDATED files"
echo ""
echo "Run memory-index.sh to refresh the master index."
