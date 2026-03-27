# OpenClaw DayTrader - QUICK FIX GUIDE

## 🚨 IMMEDIATE ISSUE: Invalid API Credentials

Your DayTrader system is running but cannot access market data or execute trades due to invalid Alpaca API credentials.

## ⚡ QUICK FIX (5 minutes)

### Option 1: Use the Credential Helper (Easiest)
```bash
cd /home/sh0ter/.openclaw/workspace/daytrader
./update_credentials.sh
```

### Option 2: Manual Update
```bash
cd /home/sh0ter/.openclaw/workspace/daytrader
nano .env
```

Replace these lines:
```
ALPACA_API_KEY=YOUR_ACTUAL_PAPER_KEY_HERE
ALPACA_SECRET_KEY=YOUR_ACTUAL_PAPER_SECRET_HERE
```

### Option 3: Get Free Paper Trading Keys
1. Visit: https://alpaca.markets/paper-trading
2. Sign up (free, no credit card needed)
3. Copy your API key and secret
4. Use Option 1 or 2 above to update

## ✅ Verify the Fix

After updating credentials:

```bash
# Test credentials
python3 validate_credentials.py

# If working, restart system
bash scripts/stop_all.sh
bash scripts/start_all.sh

# Monitor for success
tail -f logs/quant.log
```

**You should see market data appearing instead of 401 errors!**

## �� Current System Status

- ✅ System processes: **RUNNING**
- ✅ Monitoring agents: **ACTIVE**
- ❌ API authentication: **FAILED (401 Unauthorized)**
- ❌ Market data access: **BLOCKED**
- ❌ Trading capability: **DISABLED**

## 🎯 Expected Behavior After Fix

Once credentials are valid, you'll see:
- Real-time stock/crypto movers
- Account balance updates
- Position tracking
- Automated trading signals
- AI-powered market analysis

## 📞 Need Help?

- Full guide: `cat CRITICAL_ISSUE_FIX.md`
- Run credential helper: `./update_credentials.sh`
- View logs: `tail -f logs/*.log`
- Dashboard: `bash scripts/show_dashboard.sh`

**The system is ready to trade - it just needs your API credentials!**