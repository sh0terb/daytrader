#!/usr/bin/env bash
# saves.sh - Manage HHGTG save files
# Usage: 
#   ./saves.sh list          - List all saves
#   ./saves.sh backup <name> - Backup a save
#   ./saves.sh restore <name>- Restore a backup

SAVE_DIR="/home/sh0ter/.openclaw/workspace/hhgtg/saves"
BACKUP_DIR="$SAVE_DIR/backups"

mkdir -p "$BACKUP_DIR"

case "${1:-list}" in
    list)
        echo "=== HHGTG Save Files ==="
        echo ""
        if compgen -G "$SAVE_DIR/*.sav" > /dev/null; then
            ls -lht "$SAVE_DIR"/*.sav | while read -r line; do
                size=$(echo "$line" | awk '{print $5}')
                date=$(echo "$line" | awk '{print $6, $7, $8}')
                file=$(echo "$line" | awk '{print $9}')
                name=$(basename "$file")
                echo "  📁 $name"
                echo "     Size: $size | Modified: $date"
                echo ""
            done
        else
            echo "  No save files found."
            echo "  Save files are created in-game with the 'save' command."
        fi
        echo ""
        echo "To load a save: ./play.sh <save-name>"
        ;;
    
    backup)
        if [[ -z "$2" ]]; then
            echo "Usage: $0 backup <save-name>"
            exit 1
        fi
        SAVE_FILE="$SAVE_DIR/$2"
        if [[ ! -f "$SAVE_FILE" ]]; then
            echo "Error: Save file not found: $2"
            exit 1
        fi
        TIMESTAMP=$(date +%Y%m%d-%H%M%S)
        BACKUP_FILE="$BACKUP_DIR/${2%.sav}-$TIMESTAMP.sav"
        cp "$SAVE_FILE" "$BACKUP_FILE"
        echo "✅ Backed up to: $BACKUP_FILE"
        ;;
    
    restore)
        if [[ -z "$2" ]]; then
            echo "Available backups:"
            ls -1 "$BACKUP_DIR"/*.sav 2>/dev/null || echo "  (none)"
            exit 0
        fi
        BACKUP_FILE="$BACKUP_DIR/$2"
        if [[ ! -f "$BACKUP_FILE" ]]; then
            echo "Error: Backup not found: $2"
            exit 1
        fi
        BASE_NAME=$(echo "$2" | sed 's/-[0-9]\{8\}-[0-9]\{6\}//')
        SAVE_FILE="$SAVE_DIR/$BASE_NAME"
        cp "$BACKUP_FILE" "$SAVE_FILE"
        echo "✅ Restored $BASE_NAME from backup"
        ;;
    
    *)
        echo "Usage: $0 {list|backup|restore} [name]"
        exit 1
        ;;
esac
