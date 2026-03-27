# Current Focus

## Week of March 9, 2026

### Priority 1: Google Workspace Integration (gws)
- **Status:** Planning → In Progress
- **Task:** TASK-018
- **Why:** Morning briefings, email checks, and calendar are all blind without it
- **Steps:**
  1. Install `@googleworkspace/cli`
  2. Auth setup on machine with browser → export credentials
  3. Import credentials to server
  4. Update IDENTITY.md to use gws for briefings
- **Impact:** Unlocks calendar, email, morning briefing

### Priority 2: Media Agent Phase 4
- **Tasks:** TASK-009 (Scheduled Reports), TASK-010 (Config/Docs)
- **Status:** Phases 1-3 + Setup complete, Phase 4 remaining
- **Blockers:** None

### Priority 3: Dashboard Status Check
- **Project:** PRJ-001 (Janus Dashboard)
- **Status:** All JANUS tasks marked Done, but phases 4-6 listed as pending
- **Action:** Sync reality with project status, verify builds work

---

## Housekeeping (2026-03-08)
- Trimmed IDENTITY.md: 22KB → 4.5KB
- Trimmed HEARTBEAT.md: 2.4KB → 667B
- Converted all cron jobs to isolated sessions
- Moved verbose protocol docs to `memory/identity-extended.md`

---

## Files Created (Media Agent)

```
skills/media-agent/
├── __init__.py          # Main Media Agent module
├── commands.py          # Discord command handler
├── config.yaml          # Configuration file
├── SKILL.md             # Skill documentation
├── organize_existing.py # One-time organization script
└── lib/
    ├── qbittorrent.py   # qBittorrent API client
    ├── organizer.py     # File renaming logic
    ├── media_mover.py   # Post-download processing
    ├── poster_generator.py # Poster/thumbnail generation
    └── plex.py          # Plex integration
```

## Commands Ready

| Command | Description |
|---------|-------------|
| `!status` | Show active downloads with ETAs |
| `!search <query>` | Search for torrents |
| `!download <id>` | Download from results |
| `!add <url>` | Download from magnet/URL |
| `!cancel <id>` | Cancel download |
| `!pause <id>` / `!resume <id>` | Pause/Resume |
| `!space` | Show disk space |

---

*Last updated: 2026-03-09*