#!/bin/bash

# TSLA Day Trading Dashboard
# Comprehensive view of trade, levels, and market context

clear
echo "╔════════════════════════════════════════════════════════════╗"
echo "║          TSLA DAY TRADING DASHBOARD - MARCH 26, 2026       ║"
echo "╚════════════════════════════════════════════════════════════╝"
echo ""

# Current time and market status
CURRENT_TIME=$(date '+%H:%M:%S')
CURRENT_HOUR=$(date +%H)
CURRENT_MIN=$(date +%M)
CURRENT_TOTAL=$((CURRENT_HOUR * 60 + CURRENT_MIN))

MARKET_OPEN=$((9 * 60 + 30))    # 9:30 AM
MARKET_CLOSE=$((16 * 60))       # 4:00 PM
PRE_MARKET_START=$((4 * 60))    # 4:00 AM

if [ $CURRENT_TOTAL -ge $MARKET_OPEN ] && [ $CURRENT_TOTAL -lt $MARKET_CLOSE ]; then
    MARKET_STATUS="🔴 REGULAR MARKET HOURS"
elif [ $CURRENT_TOTAL -ge $PRE_MARKET_START ] && [ $CURRENT_TOTAL -lt $MARKET_OPEN ]; then
    MARKET_STATUS="🟡 PRE-MARKET SESSION"
else
    MARKET_STATUS="⚫ MARKET CLOSED"
fi

echo "📅 Date: $(date '+%A, %B %d, %Y')"
echo "⏰ Time: ${CURRENT_TIME} ET"
echo "📊 Market Status: ${MARKET_STATUS}"
echo ""

# Time until market events
if [ $CURRENT_TOTAL -lt $MARKET_OPEN ]; then
    MIN_TO_OPEN=$((MARKET_OPEN - CURRENT_TOTAL))
    echo "⏱️  Market opens in: ${MIN_TO_OPEN} minutes (09:30 ET)"
fi

if [ $CURRENT_TOTAL -lt $((7 * 60 + 38)) ]; then
    MIN_TO_SIGNAL=$((7 * 60 + 38 - CURRENT_TOTAL))
    echo "🎯 Signal reference: ${MIN_TO_SIGNAL} minutes (07:38 ET)"
fi

echo ""
echo "╔════════════════════════════════════════════════════════════╗"
echo "║                    TRADE SETUP                             ║"
echo "╚════════════════════════════════════════════════════════════╝"
echo ""

# Trade parameters
SYMBOL="TSLA"
DIRECTION="LONG (Bullish)"
ENTRY_ZONE="258.00 - 260.00"
STOP_LOSS="256.50"
TARGET_1="262.50"
TARGET_2="264.00+"
POSITION_SIZE="100 shares (example)"

echo "Symbol: ${SYMBOL}"
echo "Direction: ${DIRECTION}"
echo "Entry Zone: \$${ENTRY_ZONE}"
echo "Stop Loss: \$${STOP_LOSS}"
echo "Target 1: \$${TARGET_1}"
echo "Target 2: \$${TARGET_2}"
echo "Position: ${POSITION_SIZE}"
echo ""

# Risk analysis
RISK_PER_SHARE=$(echo "258.00 - 256.50" | bc -l)
REWARD_PER_SHARE=$(echo "262.50 - 259.00" | bc -l)
RR_RATIO=$(echo "${REWARD_PER_SHARE} / ${RISK_PER_SHARE}" | bc -l)
TOTAL_RISK=$(echo "${RISK_PER_SHARE} * 100" | bc -l)
TOTAL_REWARD=$(echo "${REWARD_PER_SHARE} * 100" | bc -l)

echo "💰 Risk/Reward Analysis:"
echo "  Risk per share: \$${RISK_PER_SHARE}"
echo "  Reward per share: \$${REWARD_PER_SHARE}"
echo "  R/R Ratio: ${RR_RATIO}"
echo "  Total risk (100 shares): \$${TOTAL_RISK}"
echo "  Total reward (100 shares): \$${TOTAL_REWARD}"
echo ""

echo "╔════════════════════════════════════════════════════════════╗"
echo "║                  KEY LEVELS & ZONES                        ║"
echo "╚════════════════════════════════════════════════════════════╝"
echo ""

echo "🎯 Support Levels:"
echo "  S1: \$255.00 (Major Support)"
echo "  S2: \$252.50 (Strong Support)"
echo "  S3: \$250.00 (Critical Support)"
echo ""

echo "📈 Resistance Levels:"
echo "  R1: \$262.50 (Primary Target) 🔥"
echo "  R2: \$264.00 (Secondary Target)"
echo "  R3: \$265.50 (Extended Target)"
echo ""

echo "🚦 Entry Zones:"
echo "  🟢 Aggressive: \$258.00 - \$259.00"
echo "  🟡 Standard: \$259.00 - \$260.00"
echo "  🔴 Conservative: Wait for pullback to \$257.00"
echo ""

echo "╔════════════════════════════════════════════════════════════╗"
echo "║                    TRADING PLAN                            ║"
echo "╚════════════════════════════════════════════════════════════╝"
echo ""

echo "📋 Pre-Market Strategy (4:00-9:30 AM):"
echo "  1. Monitor TSLA pre-market price action"
echo "  2. Watch for continuation above \$260"
echo "  3. Set alerts at key levels"
echo "  4. Prepare entry orders"
echo ""

echo "📋 Market Open Strategy (9:30 AM):"
echo "  1. Wait for initial volatility to settle (5-15 min)"
echo "  2. Look for pullback to entry zone"
echo "  3. Enter on confirmation (candle patterns, volume)"
echo "  4. Set stop loss immediately"
echo ""

echo "📋 Trade Management:"
echo "  1. Take 50% profit at \$262.50"
echo "  2. Move stop to breakeven"
echo "  3. Trail stop on remaining position"
echo "  4. Consider adding on strong breakout above \$264"
echo ""

# Market context
echo "╔════════════════════════════════════════════════════════════╗"
echo "║                  MARKET CONTEXT                            ║"
echo "╚════════════════════════════════════════════════════════════╝"
echo ""

echo "🌐 Market Environment:"
echo "  - Pre-market session active"
echo "  - TSLA showing bullish momentum"
echo "  - Targeting gap fill/continuation"
echo "  - Watch SPY and QQQ for market direction"
echo ""

echo "⚠️  Risk Factors:"
echo "  - Pre-market can be illiquid/volatile"
echo "  - Economic news could impact direction"
echo "  - Rejection at resistance possible"
echo "  - Gap fill might not complete"
echo ""

echo "✅ Success Criteria:"
echo "  - Price holds above \$256.50 (stop)"
echo "  - Volume supports upward move"
echo "  - Market sentiment remains bullish"
echo "  - Clean break above \$260 resistance"
echo ""

echo "╔════════════════════════════════════════════════════════════╗"
echo "║                    QUICK REFERENCE                         ║"
echo "╚════════════════════════════════════════════════════════════╝"
echo ""

echo "🔑 Key Commands:"
echo "  ./monitor_premarket.sh    - Monitor pre-market levels"
echo "  ./execute_trade.sh [size] [entry] - Trade execution helper"
echo "  ./track_trade.sh          - Real-time trade tracking"
echo ""

echo "📞 Emergency Actions:"
echo "  - If wrong: Exit immediately, don't hope"
echo "  - If gap down: Reassess, don't chase"
echo "  - If news hits: Pause and evaluate"
echo "  - If emotional: Step away, stick to plan"
echo ""

echo "═══════════════════════════════════════════════════════════════"
echo "Last updated: $(date '+%H:%M:%S') | Refresh with: ./dashboard.sh"
echo "═══════════════════════════════════════════════════════════════"