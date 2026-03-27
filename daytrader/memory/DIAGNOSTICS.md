# DayTrader Agents Diagnostics

## Known Issues and Fixes

### 1. Session Corruption ("Tool not found")
**Symptom:** Agent says "NO TOOLS EXIST in this session" or "Tool not found: read"

**Cause:** Session file accumulates errors/corruption over time

**Fix:**
```bash
# Reset agent session
rm -rf ~/.openclaw/agents/quant-agent/sessions/archive-$(date +%Y%m%d)
mv ~/.openclaw/agents/quant-agent/sessions/*.jsonl ~/.openclaw/agents/quant-agent/sessions/archive-$(date +%Y%m%d)/ 2>/dev/null
rm -f ~/.openclaw/agents/quant-agent/sessions/*.lock
echo '{"sessions":{}}' > ~/.openclaw/agents/quant-agent/sessions/sessions.json
```

**Prevention:** Weekly cron to reset sessions

### 2. Cron Overlap (Multiple Instances)
**Symptom:** Multiple `openclaw-agent` processes running, agents never finish

**Cause:** 3-minute cron starts new instance before previous finishes

**Fix:** The scripts use `flock` locks to prevent overlap. If locks are stale:
```bash
rm -f /tmp/quant-agent.lock /tmp/executor.lock
```

### 3. Stale Session Locks
**Symptom:** Agent says "SKIP - already running" but no process exists

**Cause:** Lock file not cleaned up after agent crash

**Fix:**
```bash
# Check for running processes first
ps aux | grep openclaw-agent

# If none running, clear locks
rm -f ~/.openclaw/agents/*/sessions/*.lock
rm -f /tmp/*.lock
```

### 4. Tool Capability Restrictions
**Symptom:** Agent says tools are denied or unavailable

**Cause:** Agent capability settings restrict tools

**Fix:** Run with `--capabilities=all` or check openclaw.json for toolPolicy

### 5. Gateway Connection Issues
**Symptom:** Agent can't connect to gateway

**Fix:**
```bash
# Check gateway status
openclaw gateway status

# Restart if needed
openclaw gateway restart
```

## Health Check Script

```bash
# Check agent health
check_daytrader_health() {
    echo "=== Processes ==="
    ps aux | grep -E "quant|executor|daytrader" | grep -v grep
    
    echo "=== Locks ==="
    ls -la /tmp/*.lock 2>/dev/null || echo "No locks"
    
    echo "=== Sessions ==="
    ls -la ~/.openclaw/agents/quant-agent/sessions/*.jsonl 2>/dev/null | tail -5
    
    echo "=== Latest Signals ==="
    cat ~/daytrader/state/crypto_signals.json | jq '.timestamp, .new_signals[].signal_id'
    
    echo "=== Gateway ==="
    openclaw gateway status | head -5
}
```

## Cron Schedule (Optimized)

```cron
# Every 5 minutes with overlap protection (was 3 min)
*/5 * * * * /home/sh0ter/.openclaw/workspace/daytrader/scripts/run_quant.sh >> /home/sh0ter/.openclaw/workspace/daytrader/logs/quant.log 2>&1
*/5 * * * * /home/sh0ter/.openclaw/workspace/daytrader/scripts/run_executor_direct.sh >> /home/sh0ter/.openclaw/workspace/daytrader/logs/signal_executor.log 2>&1
*/5 * * * * /home/sh0ter/.openclaw/workspace/daytrader/scripts/position_manager.py >> /home/sh0ter/.openclaw/workspace/daytrader/logs/position_manager.log 2>&1
```

## Session Cleanup Cron

```cron
# Weekly session reset (Sunday 3 AM)
0 3 * * 0 rm -rf ~/.openclaw/agents/quant-agent/sessions/archive-* && mv ~/.openclaw/agents/quant-agent/sessions/*.jsonl ~/.openclaw/agents/quant-agent/sessions/archive-$(date +\%Y\%m\%d)/ 2>/dev/null
```

---

Last updated: 2026-03-06