# Infrastructure Task Tracker

Active infrastructure tasks with progress tracking.

---

## Active Tasks

### 1. Fix rclone Google Drive Backup
- **Status:** BLOCKED - Requires user action
- **Issue:** OAuth token expired for `sh0terb-drive:` remote
- **Action Needed:** Run `rclone config reconnect sh0terb-drive:` to re-authenticate
- **Priority:** High - blocks backup functionality

### 2. Gateway Restart Required
- **Status:** PENDING USER ACTION
- **Reason:** Heartbeat configuration changes need gateway restart to take effect
- **Action Needed:** Run `openclaw gateway restart` or enable restart in config
- **Changes Pending:**
  - legal-agent: heartbeat every 1h
  - tech-agent: heartbeat every 1h
  - ops-agent: heartbeat every 1h
  - focus-agent: heartbeat every 30m

### 3. Set Up Retention Policies
- **Status:** DONE ✓ (2026-02-18 by ops-agent)
- **Requirements:**
  - 3-year retention for privileged channels (legal-*) ✓
  - 1-year retention for general channels ✓
- **Implementation:** `/home/sh0ter/.openclaw/workspace/memory/discord/retention-config.json` created
- **Pending:** Retention script to actually delete old files (retention-log.json is empty)

### 4. Sub-agent Routing Based on Channel
- **Status:** NEEDS VERIFICATION
- **Note:** IDENTITY.md has channel-based routing rules documented
- **Check:** Is this implemented in OpenClaw config or just documentation?

---

## Completed

- [x] Create MEMORY.md - Long-term memory file created
- [x] Agent configurations - All 5 agents configured with appropriate tools
- [x] Janus OpenClaw connection - Working and connected
- [x] Discord organization structure - 24 channels across 5 categories
- [x] Failure Escalation Protocol - Implemented in IDENTITY.md
- [x] Discord archive cron job - Fixed timeout (600s), reduced scope to 5 active channels
- [x] Weekly Discord archive job - Created for 19 low-activity channels (Sundays 4 AM ET)
- [x] Heartbeat configuration - Added to legal-agent, tech-agent, ops-agent, focus-agent (pending restart)

---

## Notes

### rclone Backup
The `sh0terb-drive:` remote has an expired OAuth token. Error:
```
couldn't fetch token - maybe it has expired? - refresh with "rclone config reconnect sh0terb-drive:"
```

User needs to run this command interactively to re-authenticate with Google Drive.

### Discord Archive Jobs
Two cron jobs now handle Discord archiving:
1. **Every 6 hours:** Active channels (ge0ffrey, tech-dev, tech-general, legal-general, legal-cases)
2. **Weekly (Sundays 4 AM ET):** Low-activity channels (19 other channels)

---

*Last updated: 2026-02-18*