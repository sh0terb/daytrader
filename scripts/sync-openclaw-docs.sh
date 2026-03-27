#!/bin/bash
# sync-openclaw-docs.sh
# Fetches the latest OpenClaw documentation and notifies on changes

WORKSPACE="/home/sh0ter/.openclaw/workspace"
DOCS_DIR="$WORKSPACE/memory/openclaw-docs"
INDEX_FILE="$DOCS_DIR/llms.txt"
INDEX_URL="https://docs.openclaw.ai/llms.txt"
NOTIFICATION_CHANNEL="1465473118943445056"  # #bot-status

# Create docs directory if it doesn't exist
mkdir -p "$DOCS_DIR"

# Fetch the current llms.txt index
TEMP_INDEX=$(mktemp)
curl -s "$INDEX_URL" > "$TEMP_INDEX"

# Check if fetch was successful
if [ ! -s "$TEMP_INDEX" ]; then
    echo "Failed to fetch llms.txt index"
    rm -f "$TEMP_INDEX"
    exit 1
fi

# Check if this is the first run (no existing index)
if [ ! -f "$INDEX_FILE" ]; then
    echo "First run - initializing docs index"
    mv "$TEMP_INDEX" "$INDEX_FILE"
    echo "INIT" > "$DOCS_DIR/.last_sync"
    exit 0
fi

# Compare with existing index
if diff -q "$INDEX_FILE" "$TEMP_INDEX" > /dev/null 2>&1; then
    echo "No changes detected in docs index"
    rm -f "$TEMP_INDEX"
    exit 0
fi

# Changes detected - find what's new
NEW_PAGES=$(diff "$INDEX_FILE" "$TEMP_INDEX" | grep "^> " | grep -oP 'https://docs\.openclaw\.ai/[^)]+\.md' || true)
REMOVED_PAGES=$(diff "$INDEX_FILE" "$TEMP_INDEX" | grep "^< " | grep -oP 'https://docs\.openclaw\.ai/[^)]+\.md' || true)

# Update the index
mv "$TEMP_INDEX" "$INDEX_FILE"

# Record sync time
date -u +"%Y-%m-%dT%H:%M:%SZ" > "$DOCS_DIR/.last_sync"

# Output changes for notification
echo "CHANGES_DETECTED"
if [ -n "$NEW_PAGES" ]; then
    echo "NEW_PAGES:"
    echo "$NEW_PAGES" | head -20
fi
if [ -n "$REMOVED_PAGES" ]; then
    echo "REMOVED_PAGES:"
    echo "$REMOVED_PAGES" | head -20
fi

# Fetch key updated docs (limit to important ones)
KEY_DOCS=(
    "https://docs.openclaw.ai/concepts/agent.md"
    "https://docs.openclaw.ai/concepts/multi-agent.md"
    "https://docs.openclaw.ai/tools/skills.md"
    "https://docs.openclaw.ai/tools/subagents.md"
    "https://docs.openclaw.ai/cli/index.md"
    "https://docs.openclaw.ai/gateway/index.md"
)

for doc_url in "${KEY_DOCS[@]}"; do
    doc_name=$(basename "$doc_url")
    curl -s "$doc_url" > "$DOCS_DIR/$doc_name" 2>/dev/null
done

echo "Docs synced successfully"
exit 0