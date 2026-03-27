#!/bin/bash

# Trading Signal Notification Script
# Sends entry signals to configured notification channels

set -e

# Configuration
NOTIFICATION_CONFIG="config/notifications.conf"
SIGNALS_FILE="signals/notifications/entry_signals_20250321_143000.json"
SUMMARY_FILE="signals/entry_signals_summary.md"

# Colors for terminal output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Function to log with timestamp
log() {
    echo -e "${BLUE}[$(date '+%Y-%m-%d %H:%M:%S')]${NC} $1"
}

# Function to send Discord webhook notification
send_discord() {
    if [ -z "$DISCORD_WEBHOOK_URL" ]; then
        log "${YELLOW}Discord webhook URL not configured${NC}"
        return 1
    fi

    log "Sending Discord notification..."
    
    # Extract signal data
    SIGNALS=$(cat "$SIGNALS_FILE")
    MESSAGE_PREVIEW=$(echo "$SIGNALS" | grep -o '"message_preview":"[^"]*' | cut -d'"' -f4)
    
    # Create Discord embed
    DISCORD_PAYLOAD=$(cat <<EOF
{
  "embeds": [{
    "title": "🚀 Entry Signals Generated",
    "description": "$MESSAGE_PREVIEW",
    "color": 65280,
    "timestamp": "$(date -u +%Y-%m-%dT%H:%M:%SZ)",
    "fields": [
      {
        "name": "SHIB",
        "value": "📈 LONG | 85% confidence | Entry: \$0.00001420",
        "inline": true
      },
      {
        "name": "FIL",
        "value": "📈 LONG | 75% confidence | Entry: \$3.85",
        "inline": true
      },
      {
        "name": "PAXG",
        "value": "📉 SHORT | 80% confidence | Entry: \$3600.00",
        "inline": true
      },
      {
        "name": "Account Status",
        "value": "Equity: \$854.75 | Cash: \$64.31 | BP: \$64.31",
        "inline": false
      }
    ],
    "footer": {
      "text": "Signals expire at 15:00 EST"
    }
  }]
}
EOF
)

    curl -X POST -H "Content-Type: application/json" \
        -d "$DISCORD_PAYLOAD" \
        "$DISCORD_WEBHOOK_URL" \
        > /dev/null 2>&1
    
    if [ $? -eq 0 ]; then
        log "${GREEN}Discord notification sent successfully${NC}"
    else
        log "${RED}Failed to send Discord notification${NC}"
    fi
}

# Function to send Slack notification
send_slack() {
    if [ -z "$SLACK_WEBHOOK_URL" ]; then
        log "${YELLOW}Slack webhook URL not configured${NC}"
        return 1
    fi

    log "Sending Slack notification..."
    
    SLACK_PAYLOAD=$(cat <<EOF
{
  "text": "🚀 *Entry Signals Generated*",
  "attachments": [
    {
      "color": "good",
      "fields": [
        {
          "title": "SHIB",
          "value": "LONG | 85% confidence\nEntry: \$0.00001420\nSL: \$0.00001380 | TP: \$0.00001480",
          "short": true
        },
        {
          "title": "FIL",
          "value": "LONG | 75% confidence\nEntry: \$3.85\nSL: \$3.72 | TP: \$4.15",
          "short": true
        },
        {
          "title": "PAXG",
          "value": "SHORT | 80% confidence\nEntry: \$3600.00\nSL: \$3675.00 | TP: \$3450.00",
          "short": true
        },
        {
          "title": "Account",
          "value": "Equity: \$854.75 | Cash: \$64.31",
          "short": false
        }
      ],
      "footer": "Trading Bot",
      "ts": $(date +%s)
    }
  ]
}
EOF
)

    curl -X POST -H "Content-Type: application/json" \
        -d "$SLACK_PAYLOAD" \
        "$SLACK_WEBHOOK_URL" \
        > /dev/null 2>&1
    
    if [ $? -eq 0 ]; then
        log "${GREEN}Slack notification sent successfully${NC}"
    else
        log "${RED}Failed to send Slack notification${NC}"
    fi
}

# Function to send email notification
send_email() {
    if [ -z "$EMAIL_TO" ] || [ -z "$SMTP_CONFIG" ]; then
        log "${YELLOW}Email configuration not found${NC}"
        return 1
    fi

    log "Sending email notification..."
    
    # Extract summary
    SUMMARY=$(head -20 "$SUMMARY_FILE")
    
    echo "$SUMMARY" | mail -s "🚀 Trading Entry Signals Generated" "$EMAIL_TO"
    
    if [ $? -eq 0 ]; then
        log "${GREEN}Email notification sent successfully${NC}"
    else
        log "${RED}Failed to send email notification${NC}"
    fi
}

# Function to send desktop notification
send_desktop() {
    if command -v notify-send &> /dev/null; then
        log "Sending desktop notification..."
        
        notify-send \
            "🚀 Trading Signals Generated" \
            "3 entry signals ready. SHIB: 85%, FIL: 75%, PAXG: 80% confidence." \
            --urgency=critical \
            --expire-time=30000
        
        log "${GREEN}Desktop notification sent${NC}"
    else
        log "${YELLOW}notify-send not available (install libnotify)${NC}"
    fi
}

# Function to play alert sound
play_alert() {
    if command -v paplay &> /dev/null; then
        if [ -f "sounds/alert.wav" ]; then
            paplay "sounds/alert.wav" &
            log "${GREEN}Alert sound played${NC}"
        fi
    elif command -v afplay &> /dev/null; then
        if [ -f "sounds/alert.wav" ]; then
            afplay "sounds/alert.wav" &
            log "${GREEN}Alert sound played${NC}"
        fi
    fi
}

# Main execution
main() {
    log "${GREEN}Starting notification process for entry signals${NC}"
    
    # Check if signals file exists
    if [ ! -f "$SIGNALS_FILE" ]; then
        log "${RED}Signals file not found: $SIGNALS_FILE${NC}"
        exit 1
    fi
    
    # Load configuration if it exists
    if [ -f "$NOTIFICATION_CONFIG" ]; then
        source "$NOTIFICATION_CONFIG"
        log "${GREEN}Notification configuration loaded${NC}"
    else
        log "${YELLOW}No configuration file found at $NOTIFICATION_CONFIG${NC}"
    fi
    
    # Send notifications based on available methods
    send_discord
    send_slack
    send_email
    send_desktop
    play_alert
    
    log "${GREEN}Notification process completed${NC}"
}

# Handle command line arguments
case "${1:-all}" in
    discord)
        send_discord
        ;;
    slack)
        send_slack
        ;;
    email)
        send_email
        ;;
    desktop)
        send_desktop
        ;;
    all)
        main
        ;;
    *)
        echo "Usage: $0 [discord|slack|email|desktop|all]"
        exit 1
        ;;
esac