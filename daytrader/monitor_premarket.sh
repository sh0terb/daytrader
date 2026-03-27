#!/bin/bash

# TSLA Pre-Market Monitor
# This script monitors TSLA price and alerts at key levels

echo "=== TSLA Pre-Market Monitor ==="
echo "Started at: $(date)"
echo "Market opens in: $(( (9*60+30) - ($(date +%H)*60 + $(date +%M)) )) minutes"
echo ""

# Key levels
ENTRY_LOW=258.00
ENTRY_HIGH=260.00
TARGET=262.50
STOP_LOSS=256.50
SUPPORT_1=255.00
RESISTANCE_1=264.00

# Alert function
alert() {
    echo -e "\n🚨 ALERT: $1"
    echo "Time: $(date '+%H:%M:%S')"
    # Could add sound notification or message here
}

# Simulated price monitoring (in real scenario, would connect to API)
echo "Monitoring TSLA levels:"
echo "Entry Zone: \$${ENTRY_LOW} - \$${ENTRY_HIGH}"
echo "Target: \$${TARGET}"
echo "Stop Loss: \$${STOP_LOSS}"
echo ""

echo "Pre-market session active until 9:30 AM ET"
echo "Current time: $(date '+%H:%M:%S')"
echo ""

# Check if we're before the signal time (7:38 AM)
CURRENT_HOUR=$(date +%H)
CURRENT_MIN=$(date +%M)
CURRENT_TOTAL=$((CURRENT_HOUR * 60 + CURRENT_MIN))
SIGNAL_TIME=$((7 * 60 + 38))

if [ $CURRENT_TOTAL -lt $SIGNAL_TIME ]; then
    MINUTES_TO_SIGNAL=$((SIGNAL_TIME - CURRENT_TOTAL))
    echo "⏰ Signal expected in ~${MINUTES_TO_SIGNAL} minutes (at 07:38)"
else
    echo "✓ Signal time (07:38) has passed - monitoring for validity"
fi

echo ""
echo "Key monitoring times:"
echo "- 7:38 AM: Signal reference time"
echo "- 9:30 AM: Market open"
echo ""

echo "Press Ctrl+C to stop monitoring"