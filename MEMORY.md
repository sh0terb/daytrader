# MEMORY.md - Long-Term Memory

## System Overview

**Host:** server0fd00m - Ubuntu headless server running OpenClaw Gateway
**Primary Agent:** Geoffrey - Executive Assistant AI
**User:** RJ (Ronnie White Jr.) - Lawyer, tech enthusiast, entrepreneur

---

## Infrastructure Status

### OpenClaw Gateway
- **Status:** ✅ Operational
- **Version:** 2026.2.13
- **Default Agent:** geoffrey
- **Heartbeat:** 30 minutes

### Agents Configured
| Agent | Model | Heartbeat | Status |
|-------|-------|-----------|--------|
| geoffrey | glm-5:cloud | ✅ 30min | Active |
| legal-agent | glm-5:cloud | ⏳ 1h (pending restart) | Ready |
| tech-agent | kimi-k2.5:cloud | ⏳ 1h (pending restart) | Ready |
| ops-agent | glm-5:cloud | ⏳ 1h (pending restart) | Ready |
| focus-agent | glm-5:cloud | ⏳ 30min (pending restart) | Ready |

### Paired Nodes
| Node | Platform | Status | Version |
|------|----------|--------|---------|
| t0wer0fd00m | Linux | ✅ Connected | 2026.2.15 |
| temp-d00m | Linux | ✅ Connected | 2026.2.13 |
| janus-node | Linux | ⚠️ Paired, Disconnected | - |

### Discord Integration
- **Bot:** ge0ffery (ID: 1468141636654731297)
- **Guild:** 1465473118138142966
- **Channels:** 24 across 5 categories
- **Status:** ✅ Functional (message tool working)
- **Archive Jobs:**
  - Every 6h: Active channels (ge0ffrey, tech-dev, tech-general, legal-general, legal-cases)
  - Weekly (Sun 4 AM ET): Low-activity channels (19 others)
- **Retention Policies:**
  - Legal channels: 3-year retention (1095 days) - legal-*, compliance
  - General channels: 1-year retention (365 days) - all others
  - Config: `memory/discord/retention-config.json`
  - Log: `memory/discord/retention-log.json`

### Janus Dashboard
- **Status:** ✅ Connected to OpenClaw
- **URL:** http://127.0.0.1:3030
- **Project:** OpenClaw Command Center dashboard (Phase 1-3 complete)

### Cron Jobs
| Job | Schedule | Status |
|-----|----------|--------|
| Discord Archive (Active) | Every 6 hours | ✅ Configured |
| Discord Archive (Weekly) | Sundays 4 AM ET | ✅ Configured |
| Discord Retention | Sundays 5 AM ET | ⏳ Pending gateway restart |
| Dashboard Status | Every 10 min | ✅ Running |

---

## Active Projects

### 1. OpenClaw Dashboard (Janus)
- **Status:** Phase 1-3 complete, Phase 4-6 pending
- **File:** `tasks/openclaw-dashboard-implementation.md`
- **Last Progress:** Node pairing resolved, env vars working

### 2. Discord Organization
- **Status:** Structure complete, archiving cron job has errors
- **Categories:** Legal, Tech, Ops, Executive, System (24 channels)

---

## Infrastructure TODO

### Priority 1 - Blocking Issues
- [ ] Fix rclone token for Google Drive backup (`sh0terb-drive:` token expired)
- [ ] Fix Discord archive cron job (HTTP 400 errors)
- [ ] Investigate why Discord bot shows "running: false"

### Session Lock Management (Added 2026-03-06)
- **Automatic cleanup:** Every 15 minutes via cron (`session-lock-cleanup.sh`)
- **Manual cleanup:** `openclaw doctor --fix` or `find ~/.openclaw/agents -name "*.lock" -delete`
- **Stale threshold:** 30 minutes (default)
- **Max hold time:** 5 minutes (operations should not hold locks longer)
- **Root causes:** Agent crashes, timeouts, killed processes without graceful shutdown
- **Prevention:** Periodic cleanup + graceful shutdown handling

### Corrupted Session Recovery (Added 2026-03-06)
- **Symptom:** Tool calls fail with "Tool not found" despite model/tools being functional
- **Cause:** Session file accumulates failed tool calls, corrupting context
- **Diagnosis:** Check session file size (>1MB = likely corrupted)
- **Fix:**
  ```bash
  # Archive corrupted session
  mv ~/.openclaw/agents/<agent>/sessions/<session-id>.jsonl \
     ~/.openclaw/agents/<agent>/sessions/archive-$(date +%Y%m%d-%H%M%S).jsonl
  # Reset sessions.json
  echo '{"sessions":{}}' > ~/.openclaw/agents/<agent>/sessions/sessions.json
  # Clear locks
  rm -f ~/.openclaw/agents/<agent>/sessions/*.lock
  ```
- **Prevention:** Monitor session file sizes, reset agents that accumulate errors
- **Daily Maintenance:** `daytrader/scripts/reset-sessions.sh` runs at 4 AM ET via cron

### Priority 2 - Configuration
- [ ] Enable heartbeat for other agents (legal-agent, tech-agent, ops-agent, focus-agent)
- [x] Set up retention policies (3-year for legal, 1-year for general) ✅ 2026-02-21
- [ ] Configure heartbeat monitoring for #bot-status, #exec-calendar, #legal-cases

### Priority 3 - Enhancement
- [x] Sub-agent routing based on channel → **Manual spawn rule**
- [ ] Create MEMORY.md (this file) ✅ Done

### Agent Routing Rules
| Request Type | Route To | Model |
|--------------|----------|-------|
| Coding/scripting | tech-agent (spawn) | kimi-k2.5:cloud |
| Legal research | legal-agent (spawn) | glm-5:cloud |
| Operations/finance | ops-agent (spawn) | glm-5:cloud |
| Focus/productivity | focus-agent (spawn) | glm-5:cloud |

---

## Lessons Learned

### 2026-02-17: Failure Escalation Protocol
When hitting repeated failures, follow the 2-3-5 rule:
- 2 identical failures → Stop, reassess, try different approach
- 3 failures (any approach) → Pause, explain to user, offer options
- 5+ failures → Halt, require explicit user input

See `tasks/lessons.md` for full details.

---

## Security Notes

- PII redaction on all external API calls
- legal-agent has browser/exec tools denied for PII protection
- #legal-discovery should be local-only processing
- Encrypted local archive + Google Drive "RWJ" backup via rclone (when working)

---

## Key Files

| File | Purpose |
|------|---------|
| `IDENTITY.md` | Agent persona, routing rules, security protocols |
| `USER.md` | User profile and preferences |
| `tasks/openclaw-dashboard-implementation.md` | Janus dashboard project plan |
| `tasks/lessons.md` | Lessons learned from corrections |
| `memory/failure-log.json` | Persistent failure tracking |

---

*Last updated: 2026-03-06*
