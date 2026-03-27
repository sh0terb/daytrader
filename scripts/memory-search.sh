#!/usr/bin/env bash
# memory-search.sh
# Full-text search across memory files
# Usage: memory-search.sh <query> [--topic|--project|--daily|--discord] [--date YYYY-MM-DD]
#
# Examples:
#   memory-search.sh "daytrader"
#   memory-search.sh "docker" --topic
#   memory-search.sh "session" --daily --date 2026-03-04

WORKSPACE="${WORKSPACE:-$HOME/.openclaw/workspace}"
MEMORY_DIR="$WORKSPACE/memory"
QUERY=""
SCOPE="$MEMORY_DIR"
DATE_FILTER=""

for arg in "$@"; do
  case "$arg" in
    --topic)   SCOPE="$MEMORY_DIR/topics" ;;
    --project) SCOPE="$MEMORY_DIR/projects" ;;
    --daily)   SCOPE="$MEMORY_DIR/daily" ;;
    --discord) SCOPE="$MEMORY_DIR/discord" ;;
    --date)    shift; DATE_FILTER="$1" ;;
    -*)        ;;
    *)         [[ -z "$QUERY" ]] && QUERY="$arg" ;;
  esac
done

if [[ -z "$QUERY" ]]; then
  echo "Usage: memory-search.sh <query> [--topic|--project|--daily|--discord] [--date YYYY-MM-DD]"
  exit 1
fi

echo "🔍 Memory Search: \"$QUERY\""
echo "Scope: $SCOPE"
[[ -n "$DATE_FILTER" ]] && echo "Date filter: $DATE_FILTER"
echo "---"

RESULTS=0
while IFS= read -r -d '' f; do
  # Apply date filter if set
  if [[ -n "$DATE_FILTER" ]]; then
    [[ "$(basename "$f")" != "$DATE_FILTER"* ]] && continue
  fi

  matches=$(grep -in "$QUERY" "$f" 2>/dev/null)
  if [[ -n "$matches" ]]; then
    rel="${f#$MEMORY_DIR/}"
    echo ""
    echo "📄 $rel"
    echo "$matches" | while IFS= read -r line; do
      echo "   $line"
    done
    ((RESULTS++))
  fi
done < <(find "$SCOPE" -name "*.md" -print0 | sort -z)

echo ""
echo "---"
echo "Found $RESULTS file(s) matching \"$QUERY\""
