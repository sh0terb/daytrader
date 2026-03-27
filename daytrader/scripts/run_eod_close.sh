#!/bin/bash
# EOD Close Check - runs at 3:45 PM ET via cron
# Executor reviews all stock positions for end-of-day close decision
#
# Crontab entry (run: crontab -e):
#   45 20 * * 1-5 /home/sh0ter/.openclaw/workspace/daytrader/scripts/run_eod_close.sh
# (20:45 UTC = 3:45 PM ET, weekdays only)

export PATH="/home/sh0ter/.nvm/versions/node/v22.22.0/bin:$PATH"

LOG="/home/sh0ter/.openclaw/workspace/daytrader/logs/eod_close.log"
echo "$(date '+%Y-%m-%d %H:%M:%S ET') [CRON] EOD close check starting" >> "$LOG"

LOCK="/tmp/eod-close.lock"
exec 200>"$LOCK"
if ! flock -n 200; then
    echo "$(date) [SKIP] EOD close already running" >> "$LOG"
    exit 0
fi

cd /home/sh0ter/.openclaw/workspace/daytrader
source venv/bin/activate 2>/dev/null

/home/sh0ter/.nvm/versions/node/v22.22.0/bin/openclaw agent \
    --agent executor-agent \
    --session-id "eod-close-$(date +%Y%m%d)" \
    --timeout 240 \
    --message "EOD CHECK — Market closes in 15 minutes (4:00 PM ET).

CRITICAL: Stocks CANNOT be traded after close. Crypto CAN continue overnight.

Your job:
1. daytrader status + daytrader positions
2. For EACH STOCK position, decide:
   - Is it profitable enough to hold overnight (gap risk)?
   - Is it at a loss — should we cut now vs holding?
   - General rule: Close stock positions with <+2% gain OR <-3% loss at EOD
3. Execute any stock closes via: daytrader sell <SYMBOL> --all
4. Leave crypto positions open (they trade 24/7)
5. Cancel any unfilled stock orders: daytrader cancel --all
6. Write a POST-MORTEM for the day: Look at the day P&L and closed trades. What worked? What hit stop losses? Write a brief 3-sentence summary of lessons learned to state/reflection_log.md.
7. Post EOD summary to Discord target channel in daytrader skill.

EOD Summary Format:
📊 EOD Report | $(date '+%b %d %Y')
━━━━━━━━━━━━━━━━━━━━━━━━━━

📈 STOCKS CLOSED TODAY: [list]
🪙 CRYPTO HOLDING OVERNIGHT: [list with PnL]
💰 Day P&L: $X (Y%)
💰 Total Equity: $X

Tomorrow's key levels: [brief note]" >> "$LOG" 2>&1

echo "$(date '+%Y-%m-%d %H:%M:%S') [CRON] EOD close done" >> "$LOG"
