# Lessons Learned

Patterns, mistakes, and improvements captured for self-improvement.

---

## How This Works

After ANY correction from the user:
1. Identify the pattern/mistake
2. Write a rule to prevent recurrence
3. Review at session start for relevant context

---

## Lessons

### 2026-02-17: Failure Escalation Protocol

**Pattern:** Agent repeatedly tries the same failed solution without stepping back to reassess. Gets stuck in retry loops that waste time and frustrate the user.

**Rule:** Follow the 2-3-5 Failure Escalation Protocol:
- 2 identical failures → Stop, reassess, try different approach
- 3 failures (any approach) → Pause, explain to user, offer options
- 5+ failures → Halt, require explicit user input

**Context:** Applies to ALL attempted solutions - tool calls, commands, code changes, reasoning paths. Track failures in `memory/failure-log.json` and persist across sessions.

**Applied:** 2026-02-17 (documented in IDENTITY.md)

---

<!-- Add future lessons below -->

---

## Self-Improvement Log

| Date | Lesson | Applied |
|------|--------|---------|
| | | |