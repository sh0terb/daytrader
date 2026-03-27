#!/usr/bin/env bash
# validate-memory-names.sh
# Checks memory files for naming convention compliance
# Standard: YYYY-MM-DD-descriptive-slug.md

MEMORY_DIR="${1:-$HOME/.openclaw/workspace/memory}"
ERRORS=0
WARNINGS=0

echo "🔍 Memory File Naming Validator"
echo "Checking: $MEMORY_DIR"
echo "---"

DATE_PATTERN="^[0-9]{4}-[0-9]{2}-[0-9]{2}-[a-z0-9]+(-[a-z0-9]+)*\.md$"
TIMESTAMP_PATTERN="^[0-9]{4}-[0-9]{2}-[0-9]{2}-[0-9]{4}\.md$"
BARE_DATE_PATTERN="^[0-9]{4}-[0-9]{2}-[0-9]{2}\.md$"
GARBAGE_PATTERN="the-user"

check_dir() {
  local dir="$1"
  local skip_date="$2"  # set to "1" for directories where date prefix isn't required

  while IFS= read -r -d '' file; do
    local base
    base=$(basename "$file")

    # Skip template files (no date required)
    [[ "$skip_date" == "1" ]] && continue

    # Check for timestamp-only names (anti-pattern)
    if [[ "$base" =~ $TIMESTAMP_PATTERN ]]; then
      echo "⚠️  TIMESTAMP slug (needs description): $file"
      ((WARNINGS++))
    # Check for bare date (anti-pattern)
    elif [[ "$base" =~ $BARE_DATE_PATTERN ]]; then
      echo "❌ BARE DATE (no description): $file"
      ((ERRORS++))
    # Check for AI-garbage names
    elif [[ "$base" == *"$GARBAGE_PATTERN"* ]]; then
      echo "❌ AI-GARBAGE name: $file"
      ((ERRORS++))
    # Check if it matches the good pattern
    elif [[ ! "$base" =~ $DATE_PATTERN ]]; then
      echo "⚠️  NON-STANDARD name: $file"
      ((WARNINGS++))
    fi
  done < <(find "$dir" -maxdepth 1 -name "*.md" -print0 2>/dev/null)
}

# Check each directory
check_dir "$MEMORY_DIR/daily/2026/02"
check_dir "$MEMORY_DIR/daily/2026/03"
check_dir "$MEMORY_DIR/topics"
check_dir "$MEMORY_DIR/projects"
# Templates don't need dates — skip
# Discord uses channel-YYYY-MM-DD.md format — skip

echo "---"
echo "✅ Errors: $ERRORS"
echo "⚠️  Warnings: $WARNINGS"

if [[ $ERRORS -eq 0 && $WARNINGS -eq 0 ]]; then
  echo "🎉 All files pass naming conventions!"
elif [[ $ERRORS -eq 0 ]]; then
  echo "⚡ No hard errors, but $WARNINGS warnings to review."
else
  echo "🚨 $ERRORS naming errors need fixing."
  exit 1
fi
