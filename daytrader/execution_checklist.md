# DayTrader Execution Checklist

## 1. CIRCUIT BREAKER CHECK
- [ ] Verify CB status in state.json
- [ ] If RED: HALT ALL TRADING
- [ ] If YELLOW: REDUCE position sizes by 50%
- [ ] If GREEN: Proceed with normal execution

## 2. CRISIS MANAGEMENT (Execute First)
- [ ] Identify expiring options (TODAY)
- [ ] Emergency exit positions >-30% loss
- [ ] Close positions violating rules
- [ ] Reduce overweight positions

## 3. PORTFOLIO REBALANCING
- [ ] Ensure max 10 positions total
- [ ] Reduce any position >$100 to <$100
- [ ] Trim overweight crypto positions
- [ ] Verify no duplicate symbols

## 4. SIGNAL EXECUTION
- [ ] Execute all exit signals first
- [ ] Execute trim signals second
- [ ] Execute new entry signals last
- [ ] Verify signals against current state

## 5. MOMENTUM MANAGEMENT
- [ ] Check 15m momentum for all holdings
- [ ] If negative momentum: prepare exit
- [ ] If positive momentum: hold
- [ ] Crypto: exit on negative momentum

## 6. SCALP OPPORTUNITIES
- [ ] Review scalp signals
- [ ] Execute only if: CB=GREEN, positions<10, buying power available
- [ ] Set tight stops for scalp positions
- [ ] Limit scalp size to $20-30 per position

## 7. FINAL VERIFICATION
- [ ] Count total positions (max 10)
- [ ] Verify all positions <$100
- [ ] Check buying power >$100
- [ ] Confirm no rule violations
- [ ] Update trading log

## EXECUTION ORDER:
1. Crisis exits (expiring options, >-30% losses)
2. Rule violations (overweight, duplicates)
3. Existing exit signals
4. Trim signals
5. New entries (if capacity)
6. Scalp opportunities (last priority)