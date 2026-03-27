#!/bin/bash

# OpenClaw DayTrader - Credential Update Helper
# This script helps you update your Alpaca API credentials

set -e

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ENV_FILE="$SCRIPT_DIR/.env"

echo "======================================"
echo "OpenClaw DayTrader Credential Update"
echo "======================================"
echo ""

# Check if .env file exists
if [ ! -f "$ENV_FILE" ]; then
    echo "❌ Error: .env file not found at $ENV_FILE"
    echo "Please run this script from the daytrader directory."
    exit 1
fi

echo "Current credentials status:"
echo ""

# Show current credentials (masked)
if grep -q "ALPACA_API_KEY=pk_" "$ENV_FILE" 2>/dev/null; then
    echo "✅ API Key: Configured (starts with 'pk_')"
elif grep -q "ALPACA_API_KEY=AKIA\|ALPACA_API_KEY=YOUR_\|ALPACA_API_KEY=" "$ENV_FILE" 2>/dev/null; then
    echo "❌ API Key: INVALID (placeholder or AWS key)"
else
    echo "⚠️  API Key: Unknown format"
fi

if grep -q "ALPACA_SECRET_KEY=" "$ENV_FILE" 2>/dev/null; then
    SECRET_LINE=$(grep "ALPACA_SECRET_KEY=" "$ENV_FILE")
    SECRET_VALUE="${SECRET_LINE#ALPACA_SECRET_KEY=}"
    if [[ "$SECRET_VALUE" =~ ^[A-Za-z0-9]{40,}$ ]] && [[ "$SECRET_VALUE" != "YOUR_*" ]]; then
        echo "✅ Secret Key: Configured (looks valid)"
    else
        echo "❌ Secret Key: INVALID (placeholder)"
    fi
fi

echo ""
echo "To obtain valid credentials:"
echo "1. Paper Trading (FREE): https://alpaca.markets/paper-trading"
echo "2. Live Trading: https://alpaca.markets/live-trading"
echo ""

# Ask user if they want to update
read -p "Do you want to update your credentials now? (y/n): " -n 1 -r
echo ""
if [[ ! $REPLY =~ ^[Yy]$ ]]; then
    echo "Update cancelled."
    exit 0
fi

echo ""
echo "Enter your new credentials:"
echo ""

# Get API Key
while true; do
    read -p "Alpaca API Key (should start with 'pk_' for paper or 'AK' for live): " API_KEY
    if [[ "$API_KEY" =~ ^pk_[A-Za-z0-9]+$ ]] || [[ "$API_KEY" =~ ^AK[A-Za-z0-9]+$ ]]; then
        break
    else
        echo "⚠️  Warning: API key doesn't look standard. Continue anyway? (y/n)"
        read -p "" -n 1 -r
        echo ""
        if [[ $REPLY =~ ^[Yy]$ ]]; then
            break
        fi
    fi
done

# Get Secret Key
while true; do
    read -s -p "Alpaca Secret Key: " SECRET_KEY
    echo ""
    if [ ${#SECRET_KEY} -ge 40 ]; then
        break
    else
        echo "⚠️  Secret key seems too short. Please try again."
    fi
done

# Confirm before updating
echo ""
echo ""
echo "Ready to update credentials:"
echo "API Key: ${API_KEY:0:10}..."
echo "Secret Key: ${SECRET_KEY:0:5}... (length: ${#SECRET_KEY})"
echo ""
read -p "Proceed with update? (y/n): " -n 1 -r
echo ""

if [[ ! $REPLY =~ ^[Yy]$ ]]; then
    echo "Update cancelled."
    exit 0
fi

# Create backup
BACKUP_FILE="$ENV_FILE.backup.$(date +%Y%m%d_%H%M%S)"
cp "$ENV_FILE" "$BACKUP_FILE"
echo "✅ Backup created: $BACKUP_FILE"

# Update the .env file
if [[ "$OSTYPE" == "darwin"* ]]; then
    # macOS
    sed -i '' "s|^ALPACA_API_KEY=.*|ALPACA_API_KEY=$API_KEY|" "$ENV_FILE"
    sed -i '' "s|^ALPACA_SECRET_KEY=.*|ALPACA_SECRET_KEY=$SECRET_KEY|" "$ENV_FILE"
else
    # Linux
    sed -i "s|^ALPACA_API_KEY=.*|ALPACA_API_KEY=$API_KEY|" "$ENV_FILE"
    sed -i "s|^ALPACA_SECRET_KEY=.*|ALPACA_SECRET_KEY=$SECRET_KEY|" "$ENV_FILE"
fi

echo "✅ Credentials updated successfully!"
echo ""

# Validate credentials
echo "Validating credentials..."
cd "$SCRIPT_DIR"
if python3 validate_credentials.py; then
    echo "✅ Credentials validation PASSED"
else
    echo "❌ Credentials validation FAILED"
    echo "Restoring backup..."
    cp "$BACKUP_FILE" "$ENV_FILE"
    echo "✅ Backup restored"
    exit 1
fi

echo ""
echo "Next steps:"
echo "1. Restart the system: bash scripts/stop_all.sh && bash scripts/start_all.sh"
echo "2. Monitor logs: tail -f logs/quant.log"
echo "3. Check dashboard: bash scripts/show_dashboard.sh"
echo ""
echo "✅ Credential update complete!"