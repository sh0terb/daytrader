#!/usr/bin/env bash
# play.sh - Helper script to play Hitchhiker's Guide to the Galaxy
# Usage: ./play.sh [save-file]

GAME_FILE="/home/sh0ter/hitchhik.z5"
FROTZ="/tmp/frotz/dfrotz"
SAVE_DIR="/home/sh0ter/.openclaw/workspace/hhgtg/saves"
WORKSPACE="/home/sh0ter/.openclaw/workspace/hhgtg"

cd "$WORKSPACE" || exit 1

if [[ ! -f "$GAME_FILE" ]]; then
    echo "Error: Game file not found at $GAME_FILE"
    exit 1
fi

if [[ ! -x "$FROTZ" ]]; then
    echo "Error: dfrotz not found at $FROTZ"
    echo "Try recompiling: cd /tmp && git clone https://gitlab.com/curiousdannii/frotz.git && cd frotz && make dumb"
    exit 1
fi

# If a save file is specified, load it
if [[ -n "$1" ]]; then
    SAVE_FILE="$SAVE_DIR/$1"
    if [[ ! -f "$SAVE_FILE" ]]; then
        echo "Error: Save file not found: $SAVE_FILE"
        echo ""
        echo "Available saves:"
        ls -1 "$SAVE_DIR"/*.sav 2>/dev/null || echo "  (none)"
        exit 1
    fi
    echo "Loading save: $1"
    echo "restore" | "$FROTZ" -L "$SAVE_FILE" "$GAME_FILE"
else
    echo "Starting new game..."
    echo "Remember: Type 'save' to save your progress!"
    echo ""
    "$FROTZ" "$GAME_FILE"
fi
