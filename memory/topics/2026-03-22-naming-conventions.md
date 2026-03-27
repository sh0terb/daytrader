# Memory File Naming Conventions

**Date:** 2026-03-22  
**Status:** Active Standard

---

## Core Rules

All memory files **must** follow: `YYYY-MM-DD-descriptive-slug.md`

- Date prefix is **mandatory** on all files
- Slug uses **lowercase-kebab-case** only
- Slugs should be **human-readable** and **descriptive** (not timestamps)
- Max slug length: 40 characters

---

## By Directory

| Directory | Pattern | Example |
|-----------|---------|---------|
| `daily/YYYY/MM/` | `YYYY-MM-DD-descriptive-slug.md` | `2026-03-22-daytrader-session-summary.md` |
| `topics/` | `YYYY-MM-DD-topic-name.md` | `2026-03-22-focus-patterns.md` |
| `projects/` | `YYYY-MM-DD-project-name.md` | `2026-02-21-lobsterboard-implementation.md` |
| `templates/` | `template-type.md` (no date, static) | `daily-log.md` |
| `discord/` | `channel-YYYY-MM-DD.md` | `ge0ffrey-2026-03-22.md` |
| `index/` | `index-YYYY-MM-DD.md` or `README.md` | `index-2026-03-22.md` |

---

## Auto-Generated Session Files

Session reset captures should be named:
- `YYYY-MM-DD-session-reset.md` (single)
- `YYYY-MM-DD-session-reset-a.md`, `-b.md`, `-c.md` (multiple same day)

---

## Anti-Patterns (Forbidden)

❌ `2026-03-04.md` — no description  
❌ `2026-03-03-0443.md` — timestamp instead of description  
❌ `2026-03-02-the-user-wants-me-to-generate-.md` — truncated AI-generated garbage  
❌ `focus-patterns.md` — missing date prefix  
❌ `lobsterBoard-implementation.md` — camelCase, missing date  

---

## Validation

Run `scripts/validate-memory-names.sh` to check compliance.

---

*Last updated: 2026-03-22*
