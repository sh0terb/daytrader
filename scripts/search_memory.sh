#!/bin/bash
# Provides OpenClaw agents a way to search their archived long-term Janus memory over HTTP.
# Usage: ./scripts/search_memory.sh "query text" [optional_conversation_id]

QUERY="$1"
CONV_ID="$2"

if [ -z "$QUERY" ]; then
    echo "Error: Missing search term."
    echo ""
    echo "Usage: ./scripts/search_memory.sh \"search query\" [conversation_id]"
    echo ""
    echo "Example: ./scripts/search_memory.sh \"flight itinerary\""
    exit 1
fi

JSON_PAYLOAD=$(cat <<EOF
{
  "query": "$QUERY",
  "maxResults": 15
}
EOF
)

if [ -n "$CONV_ID" ]; then
    JSON_PAYLOAD=$(cat <<EOF
{
  "query": "$QUERY",
  "conversationId": "$CONV_ID",
  "maxResults": 15
}
EOF
)
fi

echo "Searching Janus Memory Archive for: '$QUERY'..."
echo "---"

curl -s -X POST http://localhost:3030/v1/memory/search \
     -H "Content-Type: application/json" \
     -d "$JSON_PAYLOAD" | jq -r 'if .error then "Error: \(.error.message)" else (.data[]? | "[\(.archivedAt)] \(.role): \(.content)") // "No results found." end'
