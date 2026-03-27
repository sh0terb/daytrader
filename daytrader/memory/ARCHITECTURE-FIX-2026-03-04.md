# DayTrader Architecture Fix - Signal Flow Restructuring

## Changes Implemented (2026-03-04 21:XX EST)

### 1. Separate Signal Files

**Problem:** Stock and crypto signals were overwriting each other in `quant_signals.json`

**Solution:** Created separate signal files:
- `state/crypto_signals.json` - Crypto positions and new signals (from Quant Agent)
- `state/stock_signals.json` - Stock/ETF signals (from Stock Signals Agent)
- `state/quant_signals.json` - MERGED signals (read by Executor)

### 2. Updated Scripts

**run_stock_signals.sh:**
- Now writes to `state/stock_signals.json` (not quant_signals.json)
- Proper JSON structure with signal_id, status, direction, confidence, etc.

**run_quant.sh:**
- Now writes to `state/crypto_signals.json` (not quant_signals.json)
- Proper JSON structure with positions and new_signals

**run_executor.sh:**
- Runs `merge_signals.sh` before processing
- Reads merged `quant_signals.json` with both crypto and stock signals
- Updated prompt to understand dual-source signals

**run_morning_briefing.sh:**
- Explicit instruction to write watchlist file
- Uses write tool to save `memory/morning-briefing-YYYY-MM-DD.md`

### 3. New Scripts

**scripts/merge_signals.py:**
- Python script that merges crypto_signals.json and stock_signals.json
- Combines into unified quant_signals.json for executor
- Preserves positions from current_state.json
- Adds stats for monitoring

**scripts/merge_signals.sh:**
- Shell wrapper for merge_signals.py
- Called by run_executor.sh before each run

### 4. Updated System Prompts

**executor-system.md:**
- Added section on signal sources (dual-source)
- Signal structure documentation
- Execution priority rules
- Market hours restrictions for stocks

### 5. Signal Format

**Stock Signal (NEW format):**
```json
{
  "signal_id": "SIG-NVDA-20260304154500",
  "instrument": "NVDA",
  "direction": "LONG",
  "confidence": 88,
  "entry_price": 875.60,
  "stop_loss": 850.00,
  "take_profit_1": 900.00,
  "take_profit_2": 950.00,
  "status": "NEW",
  "confluence_factors": ["RSI oversold", "MACD crossover", "Volume surge"],
  "notes": "AI leader, highest conviction"
}
```

**Merged quant_signals.json:**
```json
{
  "timestamp": "2026-03-04T16:30:00Z",
  "signals": [...],  // All NEW signals
  "positions": {...}, // Existing positions
  "crypto_signals": [...], // NEW crypto signals only
  "stock_signals": [...], // NEW stock signals only
  "stats": {
    "total_signals": 4,
    "new_signals": 4,
    "positions_count": 3
  },
  "circuit_breaker": {"tier": "green"}
}
```

## Cron Job Sequence (Current)

| Schedule | Job | Output |
|----------|-----|--------|
| 08:00 EST | Pre-market analysis | premarket.log |
| 08:30 EST | Morning briefing | briefing.log |
| every 3 min | Quant agent (crypto) | quant.log |
| every 5 min | Researcher agent | researcher.log |
| every 5 min | Executor agent | executor.log |
| every 5 min (09:30-16:00) | Stock signals | stock-signals.log |
| 16:05 EST | End-of-day recap | eod-recap.log |

## Signal Flow (New Architecture)

```
┌─────────────────┐     ┌─────────────────┐
│  Quant Agent    │     │ Stock Signals   │
│  (every 3 min)  │     │ (every 5 min)   │
└────────┬────────┘     └────────┬────────┘
         │                       │
         ▼                       ▼
┌─────────────────┐     ┌─────────────────┐
│crypto_signals   │     │stock_signals    │
│    .json        │     │    .json        │
└────────┬────────┘     └────────┬────────┘
         │                       │
         └───────────┬───────────┘
                     │
                     ▼
            ┌─────────────────┐
            │  merge_signals   │
            │     .py          │
            └────────┬────────┘
                     │
                     ▼
            ┌─────────────────┐
            │quant_signals    │
            │    .json        │
            └────────┬────────┘
                     │
                     ▼
            ┌─────────────────┐
            │  Executor Agent │
            │  (every 5 min)  │
            └─────────────────┘
```

## Verification for Tomorrow (2026-03-05)

### Morning Checks (08:30-09:30 EST)

```bash
# Check morning briefing was saved
ls -la /home/sh0ter/.openclaw/workspace/daytrader/memory/morning-briefing-2026-03-05.md

# Check stock signals are being generated
tail -f /home/sh0ter/.openclaw/workspace/daytrader/logs/stock-signals.log
```

### Market Open Checks (09:35-10:00 EST)

```bash
# Check stock signals file has content
cat /home/sh0ter/.openclaw/workspace/daytrader/state/stock_signals.json | jq '.signals'

# Check merged file has both crypto and stock
cat /home/sh0ter/.openclaw/workspace/daytrader/state/quant_signals.json | jq '.stats'

# Check executor is processing NEW signals
tail -f /home/sh0ter/.openclaw/workspace/daytrader/logs/executor.log | grep -i "signal\|stock\|execute"
```

### Trade Execution Verification

```bash
# Check for BUY orders in executor log
grep -i "buy\|sell\|order" /home/sh0ter/.openclaw/workspace/daytrader/logs/executor.log | tail -20

# Check positions in current_state.json
cat /home/sh0ter/.openclaw/workspace/daytrader/state/current_state.json | jq '.positions'
```

## Expected Behavior Tomorrow

1. **08:00 EST:** Pre-market analysis runs
2. **08:30 EST:** Morning briefing generates watchlist, SAVES FILE
3. **09:30 EST:** Market opens
4. **09:35 EST:** Stock signals generate, write to stock_signals.json
5. **09:36 EST:** Quant signals generate, write to crypto_signals.json
6. **09:37 EST:** Merge script combines both → quant_signals.json
7. **09:38 EST:** Executor reads merged file, sees NEW stock signals, EXECUTES
8. **09:45 EST:** Verify positions include stock/ETF if signals had 70%+ confidence

## Files Modified

- `scripts/run_stock_signals.sh` - Updated to write stock_signals.json
- `scripts/run_quant.sh` - Updated to write crypto_signals.json
- `scripts/run_executor.sh` - Added merge step, updated prompt
- `scripts/run_morning_briefing.sh` - Explicit file writing instruction
- `prompts/executor-system.md` - Added dual-source signal documentation
- `state/stock_signals.json` - Created (empty)
- `state/crypto_signals.json` - Created (empty)
- `scripts/merge_signals.py` - Created
- `scripts/merge_signals.sh` - Created

---
Implementation: 2026-03-04 21:30 EST