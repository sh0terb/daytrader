#!/bin/bash

# Read all state files
CURRENT_STATE=$(cat state/current_state.json)
WATCHLIST=$(cat state/active_watchlist.json)
NEWS=$(cat state/news_feed.json)

# Generate crypto signals
echo '[]' > state/crypto_signals.json

# Generate stock signals  
echo '[]' > state/stock_signals.json

# Get positions count
POS_COUNT=$(echo "$CURRENT_STATE" | jq '.positions | length')
echo "Positions count: $POS_COUNT"

# Get watchlist symbols
echo "Watchlist symbols:"
echo "$WATCHLIST" | jq -r '.stocks[].symbol' 2>/dev/null | head -10
echo "$WATCHLIST" | jq -r '.crypto[].symbol' 2>/dev/null | head -10

# Show first position
echo "First position:"
echo "$CURRENT_STATE" | jq '.positions[0]' 2>/dev/null

# Show market context
echo "Market context:"
echo "$CURRENT_STATE" | jq '.market_context' 2>/dev/null