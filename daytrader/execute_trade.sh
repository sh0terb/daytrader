#!/bin/bash

# TSLA Trade Execution Manager
# Helps manage entries, stops, and targets for TSLA day trade

echo "=== TSLA Trade Execution Manager ==="
echo "Started at: $(date)"
echo ""

# Trade parameters (customize these)
POSITION_SIZE=${1:-100}  # Default 100 shares
ENTRY_PRICE=${2:-0}
STOP_PRICE=256.50
TARGET_PRICE=262.50

# Risk calculation
if [ "$ENTRY_PRICE" != "0" ]; then
    RISK_PER_SHARE=$(echo "$ENTRY_PRICE - $STOP_PRICE" | bc -l)
    TOTAL_RISK=$(echo "$RISK_PER_SHARE * $POSITION_SIZE" | bc -l)
    REWARD_PER_SHARE=$(echo "$TARGET_PRICE - $ENTRY_PRICE" | bc -l)
    TOTAL_REWARD=$(echo "$REWARD_PER_SHARE * $POSITION_SIZE" | bc -l)
    RRR=$(echo "$REWARD_PER_SHARE / $RISK_PER_SHARE" | bc -l)
    
    echo "📊 TRADE SETUP:"
    echo "Position Size: ${POSITION_SIZE} shares"
    echo "Entry Price: \$${ENTRY_PRICE}"
    echo "Stop Loss: \$${STOP_PRICE}"
    echo "Target: \$${TARGET_PRICE}"
    echo ""
    echo "Risk per share: \$${RISK_PER_SHARE}"
    echo "Total risk: \$${TOTAL_RISK}"
    echo "Reward per share: \$${REWARD_PER_SHARE}"
    echo "Total reward: \$${TOTAL_REWARD}"
    echo "Risk/Reward Ratio: ${RRR}"
    echo ""
fi

# Trading scenarios
echo "🎯 TRADING SCENARIOS:"
echo ""
echo "Scenario 1: Gap Up Continuation"
echo "  - TSLA opens above \$260"
echo "  - Wait for pullback to \$259-\$260"
echo "  - Enter with stop at \$257.50"
echo "  - Target \$262.50, then \$264+"
echo ""

echo "Scenario 2: Opening Weakness (Buying Opportunity)"
echo "  - TSLA pulls back to \$256-\$258"
echo "  - Watch for support hold"
echo "  - Enter on reversal signals"
echo "  - Tighter stop below \$256"
echo ""

echo "Scenario 3: Rejection at Resistance"
echo "  - If TSLA fails at \$262.50"
echo "  - Consider short if clear reversal"
echo "  - Stop above \$263.50"
echo "  - Target \$260, then \$258"
echo ""

# Order types
echo "📋 ORDER TEMPLATES:"
echo ""
echo "Buy Order (Scenario 1):"
echo "  Type: Limit Buy"
echo "  Price: \$259.50"
echo "  Quantity: ${POSITION_SIZE} shares"
echo "  Stop Loss: \$257.50"
echo "  Target: \$262.50 GTC"
echo ""

echo "Buy Order (Scenario 2):"
echo "  Type: Limit Buy"
echo "  Price: \$257.00"
echo "  Quantity: ${POSITION_SIZE} shares"
echo "  Stop Loss: \$255.50"
echo "  Target: \$262.50 GTC"
echo ""

# Risk management rules
echo "⚠️  RISK MANAGEMENT RULES:"
echo "  1. Never risk more than 2% of capital"
echo "  2. Cut losses quickly if thesis is wrong"
echo "  3. Don't chase if entry is missed"
echo "  4. Take profits systematically"
echo "  5. Move stop to breakeven after 1R profit"
echo ""

# Execution commands placeholder
echo "🔧 EXECUTION COMMANDS:"
echo "  # These would connect to your trading API"
echo "  # Example using ib_insync or similar:"
echo ""
echo "  # Buy order:"
echo "  # python3 -c \""
echo "  # from ib_insync import *;"
echo "  # ib = IB(); ib.connect('127.0.0.1', 7497, clientId=1);"
echo "  # contract = Stock('TSLA', 'SMART', 'USD');"
echo "  # order = LimitOrder('BUY', ${POSITION_SIZE}, 259.50);"
echo "  # trade = ib.placeOrder(contract, order);"
echo "  # ib.run()"
echo "  # \""
echo ""

echo "⏰ Current Time: $(date '+%H:%M:%S')"
echo "🎯 Ready for market open at 9:30 AM ET"