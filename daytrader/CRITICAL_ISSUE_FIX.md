# DayTrader System - Critical Issue Fix

## Problem Summary

The DayTrader automated trading system is experiencing complete API authentication failures due to **invalid Alpaca API credentials**.

### Current State
- **Status**: System running but non-functional
- **Impact**: Cannot access market data, execute trades, or retrieve account information
- **Error**: `401 Unauthorized` on all Alpaca API calls
- **Root Cause**: Placeholder credentials in `.env` file

### Evidence from Logs
```
⚠ API error https://paper-api.alpaca.markets/v2/clock: 401 Client Error: Unauthorized
⚠ API error https://data.alpaca.markets/v1beta1/screener/stocks/movers: 401 Client Error: Unauthorized
⚠ API error https://paper-api.alpaca.markets/v2/positions: 401 Client Error: Unauthorized
```

## Solution Required

### Immediate Action Needed

**You must obtain valid Alpaca API credentials:**

1. **Sign up for Alpaca Markets**: https://alpaca.markets
2. **Get your API keys**:
   - Paper trading keys (for testing): https://alpaca.markets/paper-trading
   - Live trading keys (for real money): https://alpaca.markets/live-trading
3. **Update the credentials** using one of these methods:

### Method 1: Automated Update (Recommended)
```bash
cd /home/sh0ter/.openclaw/workspace/daytrader
./update_credentials.sh
```

### Method 2: Manual Update
```bash
cd /home/sh0ter/.openclaw/workspace/daytrader
nano .env
```

Update these lines:
```env
ALPACA_API_KEY=YOUR_ACTUAL_PAPER_KEY_HERE
ALPACA_SECRET_KEY=YOUR_ACTUAL_PAPER_SECRET_HERE
```

### Method 3: Environment Variables
```bash
export ALPACA_API_KEY="YOUR_ACTUAL_KEY"
export ALPACA_SECRET_KEY="YOUR_ACTUAL_SECRET"
```

### After Updating Credentials

1. **Validate the credentials**:
```bash
cd /home/sh0ter/.openclaw/workspace/daytrader
python3 validate_credentials.py
```

2. **Restart the system**:
```bash
cd /home/sh0ter/.openclaw/workspace/daytrader
bash scripts/stop_all.sh
bash scripts/start_all.sh
```

3. **Verify functionality**:
```bash
# Check if data is now being retrieved
tail -f logs/quant.log

# Check account info
tail -f logs/account.log

# Check positions
tail -f logs/position_manager.log
```

## Alternative: Paper Trading Mode

If you don't have Alpaca credentials yet, you can:

1. **Sign up for free paper trading** at https://alpaca.markets/paper-trading
2. **Paper trading is completely free** and uses simulated money
3. **No real money required** to test the system

## Current System Status

- ✅ System processes running
- ✅ Monitoring agents active
- ✅ AI components operational (with some model config warnings)
- ❌ **API authentication failing**
- ❌ **No market data access**
- ❌ **No trading capability**

## Additional Issues Noted

The logs also show some AI model configuration issues:
- Model fallback errors for `anthropic/glm-5:cloud`
- Timeout issues with `janus/kimi-k2.5:cloud`
- These are secondary issues and won't prevent trading once credentials are fixed

## Summary

**The system is ready to trade but needs valid API credentials.** Once you provide real Alpaca API keys (paper trading keys are free), the system should immediately start:
- Retrieving market data
- Analyzing trading signals
- Managing positions
- Executing trades (in paper mode initially)

**Next Step: Obtain and configure your Alpaca API credentials.**