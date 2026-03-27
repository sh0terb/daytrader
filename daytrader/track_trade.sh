#!/bin/bash

# TSLA Real-Time Trade Tracker
# Monitors position and manages exits

if [ $# -lt 3 ]; then
    echo "Usage: $0 <entry_price> <stop_price> <target_price> [position_size]"
    echo "Example: $0 259.00 256.50 262.50 100"
    exit 1
fi

ENTRY_PRICE=$1
STOP_PRICE=$2
TARGET_PRICE=$3
POSITION_SIZE=${4:-100}

# Calculate levels
RISK_PER_SHARE=$(echo "$ENTRY_PRICE - $STOP_PRICE" | bc -l)
REWARD_PER_SHARE=$(echo "$TARGET_PRICE - $ENTRY_PRICE" | bc -l)
BREAKEVEN_PRICE=$ENTRY_PRICE
HALF_PROFIT_PRICE=$(echo "$ENTRY_PRICE + ($REWARD_PER_SHARE * 0.5)" | bc -l)

# Trade state
POSITION_STATUS="OPEN"
STOP_BREACHED=false
TARGET_HIT=false
PROFIT_TAKEN=false
ENTRY_TIME=$(date '+%H:%M:%S')

echo "🎯 TSLA TRADE TRACKER - POSITION ACTIVE"
echo "═══════════════════════════════════════════════════════"
echo "Entry Time: ${ENTRY_TIME}"
echo "Position: ${POSITION_SIZE} shares @ \$${ENTRY_PRICE}"
echo "Stop Loss: \$${STOP_PRICE}"
echo "Target: \$${TARGET_PRICE}"
echo "Risk per share: \$${RISK_PER_SHARE}"
echo "═══════════════════════════════════════════════════════"
echo ""

# Function to calculate P&L
calculate_pnl() {
    local current_price=$1
    local pnl_per_share=$(echo "$current_price - $ENTRY_PRICE" | bc -l)
    local total_pnl=$(echo "$pnl_per_share * $POSITION_SIZE" | bc -l)
    echo "$total_pnl"
}

# Function to get color based on P&L
get_pnl_color() {
    local pnl=$1
    if (( $(echo "$pnl > 0" | bc -l) )); then
        echo "🟢"
    elif (( $(echo "$pnl < 0" | bc -l) )); then
        echo "🔴"
    else
        echo "⚪"
    fi
}

# Function to track position
track_position() {
    while true; do
        clear
        
        # Get current price (placeholder - in real trading, this would connect to API)
        CURRENT_PRICE=$(echo "${ENTRY_PRICE} + (\$RANDOM % 100 - 50) / 100" | bc -l)
        
        # Calculate metrics
        PNL=$(calculate_pnl $CURRENT_PRICE)
        PNL_PERCENT=$(echo "($CURRENT_PRICE - $ENTRY_PRICE) / $ENTRY_PRICE * 100" | bc -l)
        PNL_COLOR=$(get_pnl_color $PNL)
        
        # Check levels
        if (( $(echo "$CURRENT_PRICE <= $STOP_PRICE" | bc -l) )); then
            POSITION_STATUS="STOPPED OUT 🔴"
            STOP_BREACHED=true
        elif (( $(echo "$CURRENT_PRICE >= $TARGET_PRICE" | bc -l) )); then
            POSITION_STATUS="TARGET HIT 🎯"
            TARGET_HIT=true
        elif (( $(echo "$CURRENT_PRICE >= $HALF_PROFIT_PRICE" | bc -l) )) && [ "$PROFIT_TAKEN" = false ]; then
            POSITION_STATUS="HALF PROFIT LEVEL 🟡"
        else
            POSITION_STATUS="OPEN 🟢"
        fi
        
        # Display dashboard
        echo "╔═══════════════════════════════════════════════════════╗"
        echo "║         TSLA LIVE POSITION TRACKER                    ║"
        echo "╚═══════════════════════════════════════════════════════╝"
        echo ""
        echo "⏰ Current Time: $(date '+%H:%M:%S')"
        echo "🎯 Position Status: ${POSITION_STATUS}"
        echo ""
        echo "📊 PRICE LEVELS:"
        echo "  Entry:  \$${ENTRY_PRICE}"
        echo "  Current: \$${CURRENT_PRICE}"
        echo "  Stop:   \$${STOP_PRICE}"
        echo "  Target: \$${TARGET_PRICE}"
        echo ""
        echo "💰 P&L:"
        echo "  ${PNL_COLOR} P&L: \$${PNL}"
        echo "  ${PNL_COLOR} Return: ${PNL_PERCENT}%"
        echo ""
        
        # Recommendations
        echo "🎯 TRADE RECOMMENDATIONS:"
        if [ "$STOP_BREACHED" = true ]; then
            echo "  🔴 STOP LOSS HIT!"
            echo "  Action: Exit position immediately"
            echo "  Loss: \$${PNL}"
            break
        elif [ "$TARGET_HIT" = true ]; then
            echo "  🎯 TARGET ACHIEVED!"
            echo "  Action: Consider taking full profit or trailing stop"
            echo "  Profit: \$${PNL}"
        elif (( $(echo "$CURRENT_PRICE >= $HALF_PROFIT_PRICE" | bc -l) )) && [ "$PROFIT_TAKEN" = false ]; then
            echo "  🟡 HALF PROFIT LEVEL REACHED"
            echo "  Action: Take 50% profit, move stop to breakeven"
            echo "  Current profit: \$${PNL}"
        elif (( $(echo "$CURRENT_PRICE >= $ENTRY_PRICE" | bc -l) )); then
            echo "  🟢 PROFITABLE TRADE"
            echo "  Action: Hold for target or trail stop"
        else
            echo "  🔴 UNDERWATER"
            echo "  Action: Hold until stop or target"
        fi
        
        echo ""
        echo "═════��═════════════════════════════════════════════════"
        echo "Press Ctrl+C to exit tracker"
        echo "═══════════════════════════════════════════════════════"
        
        sleep 2
    done
}

# Start tracking
track_position