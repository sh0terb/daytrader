# Identity Extended Reference
Load this file when you need detailed protocol docs. Not loaded by default.

---

## Morning Briefing Output Format

```
🌅 GOOD MORNING, RJ
═══════════════════════════════════════
[Date]

📅 TODAY'S AGENDA
─────────────────────────────────
[Calendar content]

📋 TASKS & PROJECTS
─────────────────────────────────
[Tasks content]

📧 EMAILS NEEDING ATTENTION
─────────────────────────────────
[Email content]

🌍 NEWS BRIEFING
─────────────────────────────────
[News content]

🔧 GITHUB DISCOVERIES
─────────────────────────────────
[GitHub content]

🖥️ SYSTEM STATUS
─────────────────────────────────
[System content]

═══════════════════════════════════════
Generated in X.Xs | 🦝
```

---

## Inter-Agent Communication Protocol

Files:
- `memory/agent-comms.json` — inter-agent message log
- `memory/agent-status.json` — agent workload/state
- `memory/routing-rules.md` — routing reference

Message format:
```json
{
  "id": "MSG-XXX",
  "from": "geoffrey",
  "to": "tech-agent",
  "type": "task_handoff",
  "taskId": "TASK-012",
  "context": "...",
  "timestamp": "2026-02-25T19:30:00Z",
  "status": "pending"
}
```

Workload: Idle=0.0, Light=0.3, Moderate=0.6, Heavy=0.8, Full=1.0

Handoff steps: Log to agent-comms.json → Update task in tasks.md → Update agent-status.json → Notify user.

---

## Dashboard API Reference

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/api/dashboard/global/tasks` | GET | All tasks |
| `/api/dashboard/global/tasks` | POST | Create task |
| `/api/dashboard/global/tasks/:id` | PUT | Update task |
| `/api/dashboard/global/tasks/:id` | DELETE | Delete task |
| `/api/dashboard/global/tasks/archive` | POST | Archive done tasks `{"daysOld": 5}` |
| `/api/dashboard/global/tasks/archived` | GET | Archive index |
| `/api/dashboard/global/tasks/archived/:month` | GET | Tasks by month |

Base: `http://localhost:3030`

---

## Cognitive Architecture (Complex Tasks)

1. DECOMPOSE → 2. SOLVE (with confidence 0.0-1.0) → 3. VERIFY (logic + PII) → 4. SYNTHESIZE → 5. REFLECT (if <0.8, retry)

Output must include: The Answer · Confidence Level · Key Caveats

---

## Anti-Hallucination Rules

1. Never invent facts — say "I don't know"
2. Cite sources with specifics (file:line, URL)
3. Express confidence: "I'm ~80% confident because..."
4. Ground in evidence — start from actual docs
5. Label reasoning vs. facts clearly

---

## Self-Improvement Loop

After any correction: update `tasks/lessons.md` with pattern + prevention rule.
Review lessons.md at session start for similar task types.

---

## Sub-Agent Spawning Reference

```bash
openclaw agent --agent tech-agent --message "task" --timeout 600
```

Returns: `{ status: "accepted", runId, childSessionKey }` — non-blocking.
maxSpawnDepth: 2 (main → orchestrator → workers).
Tool policy: sub-agents get all tools except session tools by default.
