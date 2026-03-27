#!/usr/bin/env bash
# memory-cleanup.sh
# Archives old session-reset files, removes duplicates, consolidates fragments
# Usage: memory-cleanup.sh [--dry-run] [--days N]
#   --dry-run: show what would be done without doing it
#   --days N:  archive files older than N days (default: 30)

WORKSPACE="${WORKSPACE:-$HOME/.openclaw/workspace}"
MEMORY_DIR="$WORKSPACE/memory"
ARCHIVE_DIR="$MEMORY_DIR/archived-sessions"
DRY_RUN=0
DAYS=30

for arg in "$@"; do
  case "$arg" in
    --dry-run) DRY_RUN=1 ;;
    --days) shift; DAYS="$1" ;;
    [0-9]*) DAYS="$arg" ;;
  esac
done

[[ "$DRY_RUN" == "1" ]] && echo "🔍 DRY RUN MODE — no changes will be made"
echo "🧹 Memory Cleanup - $(date)"
echo "Archive threshold: $DAYS days"
echo "---"

ARCHIVED=0
SKIPPED=0

# Archive old session-reset daily logs
while IFS= read -r -d '' f; do
  base=$(basename "$f")
  # Only archive session-reset files, not substantive logs
  if [[ "$base" == *"session-reset"* ]]; then
    dest="$ARCHIVE_DIR/$base"
    # Handle name collisions
    if [[ -f "$dest" ]]; then
      dest="$ARCHIVE_DIR/$(date +%Y%m%d%H%M%S)-$base"
    fi
    if [[ "$DRY_RUN" == "1" ]]; then
      echo "  [DRY] Would archive: $f → $dest"
    else
      mv "$f" "$dest"
      echo "  📦 Archived: $base"
    fi
    ((ARCHIVED++))
  else
    ((SKIPPED++))
  fi
done < <(find "$MEMORY_DIR/daily" -name "*session-reset*.md" -mtime +$DAYS -print0 2>/dev/null)

echo "---"
echo "📦 Archived: $ARCHIVED files"
echo "⏭️  Skipped (not session-reset): $SKIPPED files"

if [[ "$DRY_RUN" == "1" ]]; then
  echo "ℹ️  Dry run complete — run without --dry-run to apply"
else
  echo "✅ Cleanup complete"
fi
