# ACP Coding Skill — Implementation Plan
**Created:** 2026-03-22
**PRD:** `PRD/openclaw-acp-coding-skill.md` (v3.0-Final)
**Status:** 🔄 In Progress — Phase 0

---

## Phase 0: Opencode Server + Git Custom Tools ✅ / 🔄
**Goal:** Stand up the Opencode headless server and register the Git tools.

- [ ] Add `~/.opencode/bin` to PATH (shell profile)
- [ ] Create global Git tools at `~/.config/opencode/tools/git.ts`
- [ ] Set up systemd service `opencode-serve.service` with `OPENCODE_SERVER_PASSWORD`
- [ ] Verify tools load via `GET http://localhost:4096/experimental/tool/ids`
- [x] Smoke test each Git tool via Opencode server API ✅ (git_create_branch confirmed working)

## Phase 1: ACP Coding Skill + Trigger Parsing ✅
**Goal:** Create the OpenClaw skill that tech-agent loads to handle `acp` commands.

- [x] Create `~/.openclaw/skills/acp-coding/SKILL.md`
- [x] Define command parsing — `scripts/parse-trigger.py` (all 4 commands + --repo flag tested)
- [x] Configure acpx plugin in `openclaw.json` (permissionMode, timeoutSeconds, queueOwnerTtlSeconds)
- [x] Add `acp-coding` skill entry to `openclaw.json` with model config
- [x] State management — `scripts/manage-state.py` (create/read/update/list/cleanup)
- [x] Session helper — `scripts/opencode-session.sh` (async send + poll)
- [x] Tech-agent IDENTITY.md updated with ACP trigger section and model table
- [x] `memory/acp-tasks/` directory created

## Phase 2: Plan Generation + Human Approval Gate ✅
**Goal:** Analyze repo → generate plan → block on approval.

- [x] Branch creation via `git_create_branch` tool (in orchestrate.sh)
- [x] Plan generation via Opencode session with text-only system override
- [x] SSE-based session.idle detection for reliable completion polling
- [x] Discord approval gate format (`!approve <id>` / `!reject <id>`) written to output file
- [x] Task state file (`memory/acp-tasks/<task-id>.json`) create/update lifecycle
- [x] `acp plan` stop-after-plan behavior (marks completed, no approval gate)
- [x] Full `orchestrate.sh` integration test passing end-to-end

## Phase 3: Dev-Agent Execution ✅
**Goal:** Execute approved plan via dev-agent(s) through Opencode.

- [x] Task decomposition logic (fast model decomposes plan → JSON work units)
- [x] Dev-agent dispatch via Opencode sessions (max 2 concurrent, sequential with file locking)
- [x] File collision prevention (bash associative array → JSON serialization → Python check)
- [x] Progress tracking → Discord updates (discord-out.txt append)
- [x] Error handling (timeout/retry with state tracking, failure logging)
- [x] Bug fixes: lock serialization race, state update atomicity, UNIT_COUNT validation, lock release on failure

## Phase 4: QA Validation ✅
**Goal:** Quality gate before commit.

- [x] QA-agent spawn post-execution (new Opencode session with gemini-3.1-pro)
- [x] Test generation (QA prompt asks for 3-5 new tests)
- [x] Run tests + review via Opencode (reads changed files, runs test suites)
- [x] Discord report (PASS/PASS_WITH_WARNINGS/FAIL with full report)
- [x] Pass/fail gate logic (FAIL → offer !fix, !skip-qa, !abort)

## Phase 5: Commit, Push & PR ✅
**Goal:** Ship it.

- [x] Conventional commit message generation via fast model
- [x] `git_commit_changes` via Opencode git tool
- [x] `git_push_branch` via Opencode git tool
- [x] `gh pr create` with plan as PR body (temp file for escaping)
- [x] Existing PR detection (handles re-push gracefully)
- [x] Discord notification with PR link, commit SHA, QA verdict
- [x] Local branch cleanup (checkout main after push)
- [x] Full pipeline dispatcher: dispatch.sh (!approve → execute → QA → commit/PR)

## Phase 6: Hardening ✅
**Goal:** Make it reliable.

- [x] Systemd service for Opencode (done in Phase 0)
- [x] Doc-agent integration: `scripts/doc-gen.sh` — auto-generates docs/changelog for changed files (non-blocking)
- [x] Failure logging → `memory/acp-failure-log.json` (in all scripts)
- [x] Edge cases: dirty worktree detection + auto-stash, branch checkout safety, existing PR detection
- [x] Opencode session cleanup: `scripts/cleanup.sh` (max-age-days, dry-run support)
- [x] Cron job: `acp-coding-cleanup` runs daily at 3 AM ET (7-day retention)
- [x] Full dispatch script: `scripts/dispatch.sh` routes all post-approval commands
- [x] `!retry <task_id> [unit_id]` command for individual failed work unit retries
- [x] Integration test: `scripts/test-pipeline.sh` — 41 tests covering parsing, state machine, git ops, server health, cleanup
- [x] SKILL.md updated with scripts reference, dispatch commands, and doc-gen

---

## Config Changes Tracker

| File | Change | Status |
|------|--------|--------|
| `openclaw.json` → `plugins.entries.acpx` | Add config block | ⏳ |
| `openclaw.json` → `skills.entries` | Add acp_coding entry | ⏳ |
| `~/.config/opencode/tools/git.ts` | Git custom tools | ⏳ |
| `~/.openclaw/skills/acp-coding/SKILL.md` | Skill definition | ⏳ |
| Shell profile (`~/.bashrc`) | Add `~/.opencode/bin` to PATH | ⏳ |
| Systemd | `opencode-serve.service` | ⏳ |

---

## Notes
- Opencode v1.2.27 at `~/.opencode/bin/opencode`
- `@opencode-ai/plugin` v1.2.15 available in `~/.opencode/node_modules`
- Global tools location: `~/.config/opencode/tools/`
- Opencode server default port: 4096, auth: HTTP Basic
- `subagents.tools.deny: ["sessions_spawn"]` — all orchestration stays with tech-agent (correct)

## Confirmed Opencode Model IDs (provider: google)
| Role | Model Name | Opencode ID |
|------|-----------|-------------|
| Orchestration / Planning (fast) | Gemini 3 Flash | `gemini-3-flash-preview` |
| Orchestration / Planning (smart) | Gemini 3.1 Pro | `gemini-3.1-pro-preview` |
| Dev Agent execution | Claude Sonnet 4.6 Thinking | `antigravity-claude-sonnet-4-5-thinking` |
| Complex planning / QA | Claude Opus 4.6 Thinking | `antigravity-claude-opus-4-5-thinking` |

All used as: `{"providerID": "google", "modelID": "<id>"}`

---

## Phase 2 Integration Test Results (2026-03-22)
- **End-to-end test PASSED** ✅ — `acp plan` trigger → parse → Opencode session → plan generated (2971 chars) → state file written → Discord output file ready
- **Root cause of prior timeouts:** `prompt_async` doesn't dispatch when a prior pending message exists; `POST /message` (sync) is reliable
- **Model system override** works to prevent tool-call exploration loops — plan generated in ~8s
- **Correct API pattern:** `POST /session/:id/message` with `max-time`, returns `{info, parts}` object directly
