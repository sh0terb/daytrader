# HEARTBEAT.md

## Active Checks (Every 30 min)

### Session Lock Health
- Check for stale locks: `find ~/.openclaw/agents -name "*.lock" -newer /tmp -mmin +30 2>/dev/null`
- Alert in #exec-focus if locks older than 30 min exist OR count > 5

### Dashboard State
- Read `memory/dashboard-state.json` — compare lastState
- Notify #exec-focus only on state changes (IDLE→ACTIVE or ACTIVE→IDLE)
- Skip notification if state unchanged

## Alert Conditions (when detected)
- Urgent/flagged email → Alert #exec-focus
- Calendar conflict → Alert #exec-focus
- Task deadline < 24h → Alert #exec-focus

## Quiet Hours
Stay quiet (HEARTBEAT_OK) from 23:00–08:00 unless urgent OR checking crypto prices (crypto trades 24/7).
