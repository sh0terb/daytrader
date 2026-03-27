#!/bin/bash
if [ -d "state" ]; then
    echo "=== State Directory Contents ==="
    ls -la state/
    echo ""
    echo "=== current_state.json ==="
    if [ -f "state/current_state.json" ]; then
        cat state/current_state.json
    else
        echo "File not found"
    fi
    echo ""
    echo "=== active_watchlist.json ==="
    if [ -f "state/active_watchlist.json" ]; then
        cat state/active_watchlist.json
    else
        echo "File not found"
    fi
else
    echo "State directory does not exist"
fi