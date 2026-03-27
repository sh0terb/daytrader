#!/bin/bash
# Morning Briefing - runs at 9:25 AM ET via cron
# Triggers researcher-agent to do pre-market analysis before open
#
# Crontab entry (run: crontab -e):
#   25 14 * * 1-5 /home/sh0ter/.openclaw/workspace/daytrader/scripts/run_morning_briefing.sh
# (14:25 UTC = 9:25 AM ET, weekdays only)

export PATH="/home/sh0ter/.nvm/versions/node/v22.22.0/bin:$PATH"

LOG="/home/sh0ter/.openclaw/workspace/daytrader/logs/morning_briefing.log"
echo "$(date '+%Y-%m-%d %H:%M:%S ET') [CRON] Morning briefing starting" >> "$LOG"

LOCK="/tmp/morning-briefing.lock"
exec 200>"$LOCK"
if ! flock -n 200; then
    echo "$(date) [SKIP] Morning briefing already running" >> "$LOG"
    exit 0
fi

cd /home/sh0ter/.openclaw/workspace/daytrader
source venv/bin/activate 2>/dev/null

# Sync state from Alpaca before briefing
python3 scripts/alpaca_trader.py sync >> "$LOG" 2>&1

/home/sh0ter/.nvm/versions/node/v22.22.0/bin/openclaw agent \
    --agent researcher-agent \
    --session-id "morning-briefing-$(date +%Y%m%d)" \
    --timeout 300 \
    --message "MORNING BRIEFING - Market opens in ~5 minutes.

Run your FULL morning checklist:
1. daytrader status — account snapshot
2. Quote all crypto + stock watchlist (SPY, QQQ, NVDA, TSLA, AAPL, CVX, PLTR)
3. Web search: overnight crypto moves, pre-market stock movers, macro events today
4. Check any open positions against their targets
5. Write briefing to memory/morning-briefing-$(date +%Y-%m-%d).md
6. Post full briefing to Discord channel stocks-agent

Format Discord post as:
🌅 Morning Briefing | $(date '+%A %b %d')
━━━━━━━━━━━━━━━━━━━━━━━━━━━━

🪙 CRYPTO OVERNIGHT
[key crypto moves since yesterday close]

📈 PRE-MARKET STOCKS  
[SPY/QQQ futures, notable pre-market movers]

📰 TODAY'S CATALYSTS
[Fed, earnings, geopolitical events]

🎯 WATCHLIST SETUPS
[top 2-3 assets with actionable setups at open]

Open positions: [list all with current PnL]" >> "$LOG" 2>&1

echo "$(date '+%Y-%m-%d %H:%M:%S') [CRON] Morning briefing done" >> "$LOG"