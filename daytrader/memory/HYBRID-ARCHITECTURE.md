# DayTrader Hybrid Architecture

## Overview

DayTrader now uses a **hybrid architecture** that combines OpenClaw agents for research and signal generation with direct Alpaca API execution for reliable order placement.

```
┌─────────────────────────────────────────────────────────────────────┐
│                        OPENCLAW AGENTS (RESEARCH)                   │
├─────────────┬─────────────┬─────────────┬─────────────────────────┤
│ quant-agent │ researcher  │ executor    │ stock-signals           │
│ (every 3m)  │ (scheduled)  │ (fallback)  │ (market hours only)     │
│             │              │             │                         │
│ Generates:  │ Generates:  │ Can execute │ Generates:              │
│ • Crypto    │ • Research   │ via OpenClaw│ • Stock signals        │
│   signals   │   reports    │   gateway   │ • ETF analysis         │
│ • Position  │ • News       │             │ • Pre-market movers     │
│   analysis  │   sentiment  │             │                         │
└──────┬──────┴──────┬──────┴──────┬──────┴───────────┬─────────────┘
       │             │             │                  │
       ▼             ▼             ▼                  ▼
┌─────────────────────────────────────────────────────────────────────┐
│                         SIGNAL FILES (JSON)                         │
│                                                                     │
│  state/crypto_signals.json    state/stock_signals.json              │
│  state/quant_signals.json     state/current_state.json              │
│                                                                     │
│  Format:                                                            │
│  {                                                                  │
│    "new_signals": [{                                                │
│      "signal_id": "SIG-DOGE-20260306-073200",                       │
│      "instrument": "DOGEUSD",                                       │
│      "direction": "LONG_SCALP",                                     │
│      "confidence": 72,                                              │
│      "status": "NEW",        <-- Signal executor looks for NEW/     │
│      "entry_price": 0.165,    <-- EXECUTE_NOW status                │
│      "stop_loss": 0.159,                                            │
│      "take_profit": 0.172                                           │
│    }]                                                               │
│  }                                                                  │
└──────────────────────────────┬──────────────────────────────────────┘
                               │
                               ▼
┌─────────────────────────────────────────────────────────────────────┐
│                     SIGNAL EXECUTOR (PYTHON)                        │
│                                                                     │
│  scripts/signal_executor.py --loop (or cron every 3 min)           │
│                                                                     │
│  Features:                                                          │
│  • Reads signals from JSON (bypasses OpenClaw gateway)              │
│  • Calculates position sizing (aggressive mode when behind target) │
│  • Executes via Alpaca API directly                                │
│  • Handles PARTIAL_EXIT, ADD, LONG, SHORT signals                  │
│  • Crypto-aware (GTC time-in-force, proper symbol formatting)      │
│  • Updates signal status after execution                            │
└──────────────────────────────┬──────────────────────────────────────┘
                               │
                               ▼
┌─────────────────────────────────────────────────────────────────────┐
│                        ALPACA API (EXECUTION)                       │
│                                                                     │
│  • Market orders for execution                                     │
│  • Limit orders for crypto entries                                 │
│  • Bracket orders (future)                                         │
│  • Position management (TP/SL)                                    │
│                                                                     │
│  Account: Paper trading ($100 starting equity)                     │
│  Status: ✅ Working                                                 │
└─────────────────────────────────────────────────────────────────────┘
```

## Why This Works Better

| Problem | Agent-Only Solution | Hybrid Solution |
|---------|---------------------|------------------|
| Gateway down | ❌ No execution | ✅ Executor runs independently |
| Tool failures | ❌ "Tool not found" | ✅ Direct API call |
| Latency | ❌ 3-5 min agent delay | ✅ < 1 sec execution |
| Reliability | ❌ Depends on OpenClaw | ✅ Alpaca API + OpenClaw agents |

## Signal Flow

1. **Quant/Stock agents** generate signals and write to JSON
2. **Signal executor** (cron every 3 min) checks JSON for pending signals
3. **If status=NEW/EXECUTE_NOW**: Execute via Alpaca API
4. **Update signal status** to EXECUTED with order ID
5. **Log execution** to daytrader/logs/signal_executor.log

## Position Sizing Logic

```python
# Scalp positions: 3% of equity
# Swing positions: 5% of equity
# Aggressive multiplier: 1.25x when behind 5% target

if equity < target:
    position_size *= 1.25  # More aggressive when behind

# Limit to available cash
position_size = min(position_size, cash * 0.95)
```

## Cron Jobs

```bash
# Every 3 min - Execute pending signals
*/3 * * * * run_executor_direct.sh

# Every 3 min - Generate crypto signals (quant agent)
*/3 * * * * run_quant.sh

# Market hours only - Generate stock signals
*/5 9-16 * * 1-5 run_stock_signals.sh
```

## Files

| File | Purpose |
|------|---------|
| `scripts/signal_executor.py` | Direct Alpaca execution |
| `scripts/run_executor_direct.sh` | Cron wrapper |
| `state/crypto_signals.json` | Crypto signals (quant agent) |
| `state/stock_signals.json` | Stock signals (stock agent) |
| `state/current_state.json` | Account state from Alpaca |

## Monitoring

```bash
# Check signal executor logs
tail -f logs/signal_executor.log

# Check pending signals
python3 scripts/signal_executor.py --check

# Run execution once
python3 scripts/signal_executor.py --execute

# Run continuous loop
python3 scripts/signal_executor.py --loop --interval 60
```

---

Last updated: 2026-03-06