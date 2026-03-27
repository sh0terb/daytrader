# Global Task Queue

Tasks tracked across all OpenClaw agents. Agents can read, create, and update tasks.

**Archival policy:** Completed tasks remain visible for 5 days, then move to `archive/YYYY-MM.md`.

---

## Active

### Media Agent Project (PRD: tasks/media-agent-prd.md)

- **TASK-001:** qBittorrent API Client [Done]
  - Created Python wrapper for qBittorrent WebUI API (port 8090)
  - Implemented authentication, torrent listing, search, and download methods
  - Added error handling and retry logic
  - Assigned: geoffrey
  - Completed: 2026-03-02
  - Priority: High
  - Phase: 1 (Foundation)

- **TASK-002:** Discord Command Interface [Done]
  - Implemented `!search`, `!download`, `!status`, `!cancel`, `!pause`, `!resume`, `!add`, `!space` commands
  - Notifications to #media channel
  - Assigned: geoffrey
  - Completed: 2026-03-02
  - Priority: High
  - Phase: 1 (Foundation)

- **TASK-003:** Download Monitoring [Done]
  - Poll qBittorrent for torrent status every 5 minutes
  - Track progress, ETA, download speed, seed ratio
  - Alert on stalled downloads (>1hr no progress)
  - Assigned: geoffrey
  - Completed: 2026-03-02
  - Priority: High
  - Phase: 1 (Foundation)

- **TASK-004:** File Renaming Logic [Done]
  - Parse filenames for resolution, audio codec, year
  - Detect media type (movie vs TV)
  - Apply naming conventions
  - Assigned: geoffrey
  - Completed: 2026-03-02
  - Priority: Medium
  - Phase: 2 (File Management)

- **TASK-005:** Category-Based File Routing [Done]
  - Map qBittorrent categories to destination folders
  - Check available space before moving
  - Assigned: geoffrey
  - Completed: 2026-03-02
  - Priority: Medium
  - Phase: 2 (File Management)

- **TASK-006:** Post-Download Processing [Done]
  - Detect completed downloads, rename and copy to destination
  - Verify file integrity, report to Discord
  - Assigned: geoffrey
  - Completed: 2026-03-02
  - Priority: Medium
  - Phase: 2 (File Management)

- **TASK-007:** Thumbnail Generation [Pending]
  - Use FFmpeg to extract frame at 10% into video
  - Create 300x450px thumbnails for Plex
  - Assigned: geoffrey
  - Priority: Low
  - Phase: 3 (Plex Integration)

- **TASK-008:** Plex Integration [Pending]
  - Trigger library scans after file moves
  - Assigned: geoffrey
  - Priority: Low
  - Phase: 3 (Plex Integration)

- **TASK-009:** Scheduled Reports [Pending]
  - Daily summary at 9:00 AM
  - Download status and disk space alerts
  - Assigned: geoffrey
  - Priority: Low
  - Phase: 4 (Polish)

- **TASK-010:** Configuration & Documentation [Pending]
  - Create config.yaml, document commands
  - Add error handling and recovery procedures
  - Assigned: geoffrey
  - Priority: Low
  - Phase: 4 (Polish)

- **TASK-011:** One-Time Organization [Done]
  - Organized existing files in downloads folder
  - Renamed and moved to appropriate folders
  - Assigned: geoffrey
  - Completed: 2026-03-02
  - Priority: High
  - Phase: (Setup)

### Other Active Tasks

### TASK-003: Fix Discord Archive Cron Jobs
- **Status:** In Progress
- **Priority:** High
- **Assigned:** tech-agent
- **Project:** PRJ-002 (Discord Integration)
- **Created:** 2026-02-17
- **Description:** Archive jobs returning HTTP 400 errors. Need to debug and fix.
- **Progress:** Timeout increased to 600s, scope reduced to 5 active channels
- **Update 2026-03-08:** Converted from `main` to `isolated` sessions to reduce context bloat

### TASK-007: Investigate Discord Bot Running Status
- **Status:** Todo
- **Priority:** Low
- **Assigned:** tech-agent
- **Project:** PRJ-002 (Discord Integration)
- **Created:** 2026-02-17
- **Description:** Discord bot shows `running: false` in status. Investigate if expected behavior.

### TASK-017: Investigate Janus Quota Tracking Inaccuracy
- **Status:** Todo
- **Priority:** Low
- **Assigned:** tech-agent
- **Project:** PRJ-001 (Janus Dashboard)
- **Created:** 2026-02-25
- **Description:** Janus dashboard quota limits appear inaccurate.
- **Scope:** Review quota calculation, check key switching impact, compare with actual API usage

### TASK-018: Switch to gws for Google Workspace Integration
- **Status:** Done
- **Priority:** Medium
- **Assigned:** geoffrey
- **Project:** PRJ-002 (Google Integration)
- **Created:** 2026-03-09
- **Completed:** 2026-03-09
- **Description:** Replace gog skill with @googleworkspace/cli (gws) for Gmail, Calendar, Drive integration.
- **Delivered:**
  - Installed `@googleworkspace/cli` globally
  - Authenticated 4 accounts (sh0terb, ronnie.white.jr.esq, rwhitejr-rwjesq, rwjassistant)
  - Created gws skill at `skills/gws/SKILL.md`
  - Updated IDENTITY.md and TOOLS.md with gws references
  - Tested `gmail +triage` and `calendar +agenda` helper commands
- **Note:** Multi-account via env var (upstream issue #78 pending native support)

---

## Completed (Recently)

### TASK-011: Fix Subagent Spawning Issue [Done]
- **Completed:** 2026-02-25
- **Resolution:** Use `openclaw subagents spawn` with model, prompt, name, and timeout parameters.

### TASK-012 through TASK-016: Inter-Agent Communication Foundation [Done]
- **Completed:** 2026-02-25
- **Resolution:** Created `agent-comms.json`, `agent-status.json`, updated `IDENTITY.md` with protocol, created `routing-rules.md`.

### IMPL-001 through IMPL-040: Inter-Agent System Implementation [Done]
- **Completed:** 2026-02-25 to 2026-02-28
- **Resolution:** Full implementation — SQLite schema, routing engine, recovery system, cost tracking, Google Tasks sync, dashboard integration.

### MIGR-001 through MIGR-009: Native Spawning & Channel Bindings [Done]
- **Completed:** 2026-02-28
- **Resolution:** Updated agent configurations, IDENTITY.md, channel bindings confirmed.

### JANUS-001 through JANUS-005: Dashboard Task Enhancements [Done]
- **Completed:** 2026-02-28
- **Resolution:** Task ID parsing, FilterBar, search, archival endpoints, WorkProductViewer.

---

*Last updated: 2026-03-09 | Archive: `tasks/archive/` | Threshold: 5 days*