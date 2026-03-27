#!/bin/bash

# Retention enforcement script
CONFIG_FILE="memory/discord/retention-config.json"
ARCHIVE_PATH="memory/discord"
LOG_FILE="memory/discord/retention-log.json"

# Current date (UTC)
CURRENT_DATE="2026-03-22"
CURRENT_EPOCH=$(date -d "$CURRENT_DATE" +%s)

# Calculate cutoff dates
GENERAL_CUTOFF_EPOCH=$((CURRENT_EPOCH - 365 * 86400))
LEGAL_CUTOFF_EPOCH=$((CURRENT_EPOCH - 1095 * 86400))

GENERAL_CUTOFF_DATE=$(date -d @$GENERAL_CUTOFF_EPOCH +%Y-%m-%d)
LEGAL_CUTOFF_DATE=$(date -d @$LEGAL_CUTOFF_EPOCH +%Y-%m-%d)

echo "Current date: $CURRENT_DATE"
echo "General retention: 365 days (cutoff: $GENERAL_CUTOFF_DATE)"
echo "Legal retention: 1095 days (cutoff: $LEGAL_CUTOFF_DATE)"
echo ""

# Find all archive files (excluding config and log files)
FILES=$(find "$ARCHIVE_PATH" -maxdepth 1 -name "*.md" -type f | grep -v "retention-config.json\|retention-log.json" | sort)

# Initialize log entry
LOG_ENTRY=$(cat <<EOF
{
  "timestamp": "$(date -u +%Y-%m-%dT%H:%M:%SZ)",
  "currentDate": "$CURRENT_DATE",
  "cutoffDates": {
    "general": "$GENERAL_CUTOFF_DATE",
    "legal": "$LEGAL_CUTOFF_DATE"
  },
  "deletedFiles": []
}
EOF
)

# Process each file
DELETED_COUNT=0
DELETED_FILES=()

while IFS= read -r file; do
  filename=$(basename "$file")
  
  # Parse filename: <channel>-YYYY-MM-DD.md
  if [[ $filename =~ ^([^-]+)-([0-9]{4})-([0-9]{2})-([0-9]{2})\.md$ ]]; then
    CHANNEL="${BASH_REMATCH[1]}"
    YEAR="${BASH_REMATCH[2]}"
    MONTH="${BASH_REMATCH[3]}"
    DAY="${BASH_REMATCH[4]}"
    FILE_DATE="$YEAR-$MONTH-$DAY"
    FILE_EPOCH=$(date -d "$FILE_DATE" +%s)
    
    # Determine retention period based on channel
    if [[ "$CHANNEL" == legal-* ]]; then
      RETENTION_DAYS=1095
      CUTOFF_EPOCH=$LEGAL_CUTOFF_EPOCH
      POLICY="legal"
    else
      RETENTION_DAYS=365
      CUTOFF_EPOCH=$GENERAL_CUTOFF_EPOCH
      POLICY="general"
    fi
    
    # Check if file exceeds retention period
    if [ $FILE_EPOCH -lt $CUTOFF_EPOCH ]; then
      echo "DELETE: $filename (channel: $CHANNEL, date: $FILE_DATE, policy: $POLICY, retention: $RETENTION_DAYS days)"
      
      # Delete the file
      rm "$file"
      
      # Add to log
      DELETED_FILES+=("$filename")
      ((DELETED_COUNT++))
    else
      echo "KEEP:   $filename (channel: $CHANNEL, date: $FILE_DATE, policy: $POLICY)"
    fi
  else
    echo "SKIP:   $filename (invalid format)"
  fi
done <<< "$FILES"

echo ""
echo "Total files deleted: $DELETED_COUNT"

# Create log entry if files were deleted
if [ $DELETED_COUNT -gt 0 ]; then
  LOG_ENTRY=$(echo "$LOG_ENTRY" | jq --arg count "$DELETED_COUNT" '.deletedCount = ($count | tonumber)')
  
  for file in "${DELETED_FILES[@]}"; do
    LOG_ENTRY=$(echo "$LOG_ENTRY" | jq --arg file "$file" '.deletedFiles += [$file]')
  done
  
  # Append to log file (create if it doesn't exist)
  if [ -f "$LOG_FILE" ]; then
    # Check if log file is valid JSON array
    if jq empty "$LOG_FILE" 2>/dev/null; then
      # Append to existing array
      jq --argjson entry "$LOG_ENTRY" '. += [$entry]' "$LOG_FILE" > "${LOG_FILE}.tmp" && mv "${LOG_FILE}.tmp" "$LOG_FILE"
    else
      # Create new array
      echo "[$LOG_ENTRY]" > "$LOG_FILE"
    fi
  else
    # Create new log file
    echo "[$LOG_ENTRY]" > "$LOG_FILE"
  fi
  
  echo "Logged deletions to $LOG_FILE"
fi

# Output summary for Discord notification
if [ $DELETED_COUNT -gt 0 ]; then
  echo ""
  echo "DISCORD_SUMMARY:"
  echo "FILES_DELETED: $DELETED_COUNT"
  for file in "${DELETED_FILES[@]}"; do
    echo "DELETED_FILE: $file"
  done
else
  echo "DISCORD_SUMMARY: NO_FILES_DELETED"
fi