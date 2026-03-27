# ACP Coding Skill — Final Status
**Updated:** 2026-03-22 22:00 EDT
**Status:** ✅ ALL PHASES + ALL ENHANCEMENTS COMPLETE

---

## Complete Script Inventory (11 scripts, 2405 lines)

| Script | Lines | Purpose |
|--------|-------|---------|
| `orchestrate.sh` | 288 | Entry point: parse → dirty worktree check → branch → plan → approval |
| `dispatch.sh` | 363 | Post-approval router: !approve/!reject/!fix/!retry/!skip-qa/!abort |
| `execute.sh` | 388 | Decompose plan → work units → spawn up to 2 dev agents |
| `qa-validate.sh` | 258 | QA review → test gen → verdict (PASS/WARN/FAIL) |
| `doc-gen.sh` | 157 | Auto-generate docs/changelog for changed files |
| `commit-and-pr.sh` | 246 | Conventional commit → push → gh pr create |
| `cleanup.sh` | 120 | Stale session + old state file cleanup |
| `test-pipeline.sh` | 314 | Integration test suite — 41/41 passing |
| `manage-state.py` | 115 | Task state CRUD |
| `parse-trigger.py` | 89 | Trigger extraction |
| `opencode-session.sh` | 67 | (deprecated) |

## Full Pipeline Flow

```
acp build "..." --repo /path
    → orchestrate.sh (parse → stash dirty → branch → plan → approval gate)
        → HARD STOP: awaiting !approve / !reject

!approve <id>
    → dispatch.sh
        → execute.sh (decompose → dev agents → file locking → progress)
        → qa-validate.sh (review → tests → verdict)
        → doc-gen.sh (docstrings + changelog — non-blocking)
        → commit-and-pr.sh (commit → push → PR)

!retry <id> [unit]  — retry failed work units → QA → docs → commit
!fix <id>           — re-execute after QA fail → re-QA → docs → commit
!skip-qa <id>       — skip QA → commit
!reject <id>        — delete branch, cancel
!abort <id>         — cancel at any stage
```

## Cron Jobs

| Job | Schedule | ID |
|-----|----------|----|
| `acp-coding-cleanup` | Daily 3 AM ET | `580ba31e-e55f-468f-b5e9-b9f21180bb7e` |

## Tests: 41/41 Passing ✅

Covers: trigger parsing, state CRUD, state machine transitions, dispatch patterns,
Opencode server health, session lifecycle, git ops (branch/commit/diff/stash/cleanup),
script syntax validation (all 8 scripts), cleanup dry-run.
