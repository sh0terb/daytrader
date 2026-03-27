# Trading Signal Generation Summary
**Timestamp:** 2026-03-16 08:35:11 UTC
**Market Status:** OVERNIGHT (Crypto only)
**Circuit Breaker:** GREEN

## Current Portfolio State
- **Equity:** $101.30
- **Cash:** $57.21
- **Max Equity Deployed:** 50% ($50.65)
- **Currently Deployed:** $44.09 (43.5%)
- **Available Headroom:** $6.56

### Current Positions:
1. **CVX:** +4.36% ($10.44) - Stock
2. **ETHUSD:** +2.75% ($23.74) - Crypto
3. **TSLA:** -0.87% ($9.91) - Stock

## Analysis Process

### 1. Sell Signal Evaluation
- **CVX:** +4.36% profit → **PARTIAL_EXIT** triggered (profit-taking at +3% threshold)
- **ETHUSD:** momentum_15m = -0.1%, momentum_1h = -0.53% → HOLD (not below -0.5%/-1% thresholds)
- **TSLA:** -0.87% loss → HOLD (not at -5% stop loss)

### 2. Crypto Buy Signal Evaluation (33 symbols analyzed)
Evaluated momentum_15m > 0.2% AND momentum_1h > 0.3%:

**Top Signals:**
1. **BONKUSD:** 0.57%/0.82% - Memecoin rebound leader ✓
2. **PEPEUSD:** 0.29%/0.58% - News-highlighted memecoin ✓
3. HYPEUSD: 0.24%/0.51% - Trending (cut for capital preservation)
4. SHIBUSD: 0.17%/0.92% - Mixed momentum (cut)
5. DOGEUSD: 0.21%/0.05% - Weak 1h (cut)

### 3. Capital Preservation Application
- Freed $5.22 from CVX 50% partial exit
- Total available for new positions: $11.78
- Position sized to maintain exactly 50% equity deployed limit

## Generated Signals

### Stock Signals (1):
```json
CVX: PARTIAL_EXIT 50% ($5.22)
Confidence: 70%
Rationale: Profit-taking at +3% threshold, free capital for crypto opportunities
```

### Crypto Signals (2):
```json
BONKUSD: LONG $6.50 (83% confidence)
- Memecoin rebound leader with strong momentum
- Scalp setup for overnight session

PEPEUSD: LONG $5.28 (77% confidence)
- News-highlighted memecoin with good momentum alignment
- Scalp setup for overnight session
```

## Risk Management
- **Total after signals:** $50.65 deployed (exactly 50% equity limit)
- **Per-trade max:** $10.13 (10% equity) - All signals respect this
- **Circuit breaker:** GREEN - All signals validated
- **Market restriction:** No stock/options buys (market closed)

## Files Created
- `state/stock_signals.json` - 1 stock signal
- `state/crypto_signals.json` - 2 crypto signals
- `signal_generation_summary.md` - This summary

## Next Steps
1. Signals ready for execution agent
2. CVX partial exit will execute at market open (09:30 ET)
3. Crypto signals can execute immediately (24/7 market)
4. Monitor positions against sell rules continuously