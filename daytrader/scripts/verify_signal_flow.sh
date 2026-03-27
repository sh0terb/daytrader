#!/bin/bash
# DayTrader Signal Flow Verification Script
# Run this during market hours to verify the signal flow is working

echo "========================================"
echo "DayTrader Signal Flow Verification"
echo "$(date '+%Y-%m-%d %H:%M:%S EST')"
echo "========================================"
echo ""

cd /home/sh0ter/.openclaw/workspace/daytrader

# Check 1: Morning briefing file
echo "### 1. Morning Briefing File ###"
TODAY=$(date +%Y-%m-%d)
BRIEFING_FILE="memory/morning-briefing-${TODAY}.md"
if [ -f "$BRIEFING_FILE" ]; then
    echo "✅ Morning briefing exists: $BRIEFING_FILE"
    echo "   Size: $(wc -c < "$BRIEFING_FILE") bytes"
    echo "   Tickers: $(grep -o '\b[A-Z]\{2,5\}\b' "$BRIEFING_FILE" | sort -u | head -5)"
else
    echo "❌ Morning briefing NOT found: $BRIEFING_FILE"
fi
echo ""

# Check 2: Signal files exist
echo "### 2. Signal Files ###"
for file in state/stock_signals.json state/crypto_signals.json state/quant_signals.json; do
    if [ -f "$file" ]; then
        SIGNALS=$(cat "$file" 2>/dev/null | python3 -c "import sys,json; d=json.load(sys.stdin); print(len(d.get('signals',d.get('new_signals',[]))))" 2>/dev/null || echo "?")
        echo "✅ $file exists ($(wc -c < "$file") bytes, $SIGNALS signals)"
    else
        echo "❌ $file NOT found"
    fi
done
echo ""

# Check 3: Stock signals content
echo "### 3. Stock Signals Content ###"
if [ -f "state/stock_signals.json" ]; then
    python3 -c "
import json
with open('state/stock_signals.json') as f:
    data = json.load(f)
    signals = data.get('signals', [])
    if signals:
        print(f'Signals: {len(signals)}')
        for s in signals[:5]:
            print(f\"  - {s.get('instrument','?')} {s.get('direction','?')} {s.get('confidence',0)}% {s.get('status','?')}\")
    else:
        print('No signals yet')
" 2>/dev/null || echo "Could not parse stock_signals.json"
else
    echo "stock_signals.json not found"
fi
echo ""

# Check 4: Crypto signals content
echo "### 4. Crypto Signals Content ###"
if [ -f "state/crypto_signals.json" ]; then
    python3 -c "
import json
with open('state/crypto_signals.json') as f:
    data = json.load(f)
    positions = data.get('positions', [])
    new_signals = data.get('new_signals', [])
    print(f'Positions: {len(positions)}')
    for p in positions[:3]:
        print(f\"  - {p.get('symbol','?')} {p.get('direction','?')} {p.get('status','?')}\")
    print(f'New Signals: {len(new_signals)}')
    for s in new_signals[:3]:
        print(f\"  - {s.get('instrument','?')} {s.get('direction','?')} {s.get('confidence',0)}%\")
" 2>/dev/null || echo "Could not parse crypto_signals.json"
else
    echo "crypto_signals.json not found"
fi
echo ""

# Check 5: Merged signals content
echo "### 5. Merged Signals (quant_signals.json) ###"
if [ -f "state/quant_signals.json" ]; then
    python3 -c "
import json
with open('state/quant_signals.json') as f:
    data = json.load(f)
    stats = data.get('stats', {})
    print(f\"Stats: {stats}\")
    print(f\"Sources: {data.get('sources', [])}\")
    new_count = len([s for s in data.get('signals', []) if s.get('status') == 'NEW'])
    print(f'NEW signals: {new_count}')
" 2>/dev/null || echo "Could not parse quant_signals.json"
else
    echo "quant_signals.json not found"
fi
echo ""

# Check 6: Current positions
echo "### 6. Current Positions ###"
if [ -f "state/current_state.json" ]; then
    python3 -c "
import json
with open('state/current_state.json') as f:
    data = json.load(f)
    positions = data.get('positions', {})
    print(f'Positions: {len(positions)}')
    for sym, pos in positions.items():
        pnl = pos.get('unrealized_pnl_pct', 0)
        print(f\"  - {sym}: {pos.get('quantity',0)} @ {pos.get('entry_price',0)} (P&L: {pnl:+.2f}%)\")
" 2>/dev/null || echo "Could not parse current_state.json"
else
    echo "current_state.json not found"
fi
echo ""

# Check 7: Recent log activity
echo "### 7. Recent Activity ###"
echo "Stock signals log (last 5 lines):"
tail -5 logs/stock-signals.log 2>/dev/null | sed 's/^/   /'
echo ""
echo "Executor log (last 5 lines):"
tail -5 logs/executor.log 2>/dev/null | sed 's/^/   /'
echo ""

# Summary
echo "========================================"
echo "VERIFICATION SUMMARY"
echo "========================================"
echo ""
echo "Expected for trading:"
echo "  ✅ Morning briefing file exists"
echo "  ✅ stock_signals.json has signals with status=NEW"
echo "  ✅ crypto_signals.json has positions"
echo "  ✅ quant_signals.json shows merged stats"
echo "  ✅ NEW signals > 0 in merged file"
echo ""
echo "If any ❌ above, check the corresponding log file."