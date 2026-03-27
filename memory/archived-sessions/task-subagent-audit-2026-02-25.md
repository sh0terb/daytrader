# Task & Subagent System Audit

**Generated:** 2026-02-25 19:35 UTC
**Author:** Geoffrey

---

## Executive Summary

The current task and subagent system has **significant gaps** in inter-agent communication, task routing, and cross-channel coordination. This audit documents what exists, what's missing, and recommendations for improvement.

---

## 1. Current Architecture

### 1.1 Task Recording

**Location:** `~/.openclaw/workspace/tasks/`

| File | Purpose | Status |
|------|---------|--------|
| `tasks.md` | Global task queue with priorities and assignees | ✅ Active |
| `projects.md` | Active and completed projects | ✅ Active |
| `focus.md` | Current focus items and recent activity | ✅ Active |
| `todo.md` | Simple todo list | ⚠️ Underutilized |
| `lessons.md` | Lessons learned | ✅ Active |

**Task Format:**
```markdown
### TASK-XXX: Task Title
- **Status:** Todo | In Progress | Done | Blocked
- **Priority:** Critical | High | Medium | Low
- **Assigned:** agent-name
- **Project:** PRJ-XXX
- **Description:** ...
```

**Problems:**
1. Tasks are manually updated - no automatic status tracking
2. No notification system when task status changes
3. No dependency tracking between tasks
4. No time tracking or effort estimation

### 1.2 Agent Directory Structure

**Location:** `~/.openclaw/agents/`

```
agents/
├── geoffrey/
│   ├── agent/ (auth, models)
│   └── sessions/
├── main/
│   ├── agent/
│   └── sessions/
├── tech-agent/
│   ├── agent/
│   └── sessions/
└── ops-agent/
    ├── agent/
    └── sessions/
```

**Problems:**
1. No per-agent identity files or specializations
2. No agent capability registry
3. Sessions are stored but not cross-referenced
4. No agent status tracking (idle/busy/error)

### 1.3 Memory System

**Location:** `~/.openclaw/workspace/memory/` and `~/.openclaw/memory/`

| File | Purpose | Status |
|------|---------|--------|
| `memory/failure-log.json` | Track repeated failures | ⚠️ Empty |
| `memory/dashboard-state.json` | Dashboard state | ✅ Active |
| `memory/discord/` | Discord archives | ✅ Active |
| `memory/*.sqlite` | Per-agent SQLite databases | ❓ Unknown usage |

**Problems:**
1. SQLite databases exist but unclear how they're used
2. No inter-agent message log
3. No handoff tracking beyond `focus.md`

---

## 2. Inter-Agent Communication

### 2.1 Current State

**What exists:**
- `tasks/focus.md` - "Pending Handoffs" section (manually updated)
- Agent hierarchy defined in `IDENTITY.md`
- Subagent spawning via `openclaw subagents spawn`

**What's missing:**

| Feature | Status | Impact |
|---------|--------|--------|
| Message queue | ❌ Missing | No async communication |
| Handoff protocol | ⚠️ Partial | Lost context on transfers |
| Status broadcasting | ❌ Missing | Agents don't know each other's state |
| Shared blackboard | ❌ Missing | No shared working memory |
| Event log | ❌ Missing | No audit trail of inter-agent actions |

### 2.2 Inter-Agent Communication Log

The "Six Core Modules" implementation includes a `CommsLog` component, but it only tracks:
- Model usage
- Token counts
- Latency
- Status codes

**Not tracked:**
- Agent-to-agent messages
- Task handoffs
- Routing decisions
- Spawn/terminate events

---

## 3. Task Routing

### 3.1 Current Routing Logic

**Defined in IDENTITY.md:**

```
Message arrives → Geoffrey evaluates → Decision:
├── Handle directly (executive tasks, simple queries)
└── Spawn subagent (specialized work needed)
    ├── #tech-* → spawn tech-agent
    ├── #legal-* → spawn legal-agent
    ├── #ops-* → spawn ops-agent
    └── #exec-* → handle directly
```

**Problems:**

1. **Channel-based only:** Routing is purely by channel prefix
2. **No content analysis:** Tasks aren't analyzed for optimal agent fit
3. **No re-routing:** If a task is misrouted, there's no correction mechanism
4. **No load balancing:** Can't distribute work across agents

### 3.2 Cross-Channel Task Routing

**Current behavior:** None. Tasks stay in the channel where they were created.

**Example problem:**
- User says "fix the server" in `#legal-general`
- Geoffrey handles it directly or spawns a subagent
- But task is not automatically moved to `#tech-infra` for tracking
- No visibility for tech team (if there were humans)

**Missing features:**
- Task origin tracking (which channel/agent created it)
- Automatic reassignment based on task type
- Cross-channel task visibility
- Handoff with context preservation

---

## 4. Ensuring Tasks Reach the Right Agent

### 4.1 Current Mechanism

**Strengths:**
- Channel prefixes provide clear routing hints
- `tasks/tasks.md` has "Assigned" field
- `tasks/focus.md` tracks pending handoffs

**Weaknesses:**
- No automatic assignment algorithm
- No skill/capability matching
- No workload awareness
- No conflict resolution

### 4.2 Failure Scenarios

| Scenario | Current Handling | Recommended Fix |
|----------|-----------------|-----------------|
| Task created in wrong channel | Stays there | Auto-route based on content |
| Agent is overloaded | Not detected | Workload tracking |
| Agent lacks capability | Fails silently | Capability registry |
| Agent crashes mid-task | No recovery | Checkpoint + recovery |
| Task needs multiple agents | Unclear coordination | Multi-agent protocol |

---

## 5. Recommendations

### 5.1 Inter-Agent Communication System

**Create:** `memory/agent-comms.json`

```json
{
  "messages": [
    {
      "id": "MSG-001",
      "from": "geoffrey",
      "to": "tech-agent",
      "type": "task_handoff",
      "taskId": "TASK-003",
      "context": "User reported Discord archive failing...",
      "timestamp": "2026-02-25T19:30:00Z",
      "status": "delivered|pending|acknowledged"
    }
  ]
}
```

**Message types:**
- `task_handoff` - Transfer task ownership
- `status_update` - Agent status change
- `request_help` - Request assistance
- `broadcast` - General announcement
- `acknowledgment` - Confirm receipt

### 5.2 Task Routing Engine

**Create:** `memory/routing-rules.md`

```markdown
# Task Routing Rules

## Content-Based Routing

| Keywords | Route To | Priority |
|----------|----------|----------|
| server, docker, deploy | tech-agent | High |
| invoice, budget, payment | ops-agent | Medium |
| case, client, motion | legal-agent | High |
| calendar, schedule, focus | geoffrey | Medium |

## Load Balancing

- Check `agent-status.json` before assignment
- If agent is "busy", queue task or assign to backup

## Escalation

- If task unassigned for >1 hour, escalate to geoffrey
- If task stuck for >24 hours, alert user
```

### 5.3 Agent Status Tracking

**Create:** `memory/agent-status.json`

```json
{
  "agents": {
    "geoffrey": {
      "status": "active",
      "currentTask": "TASK-012",
      "workload": 0.7,
      "lastHeartbeat": "2026-02-25T19:30:00Z"
    },
    "tech-agent": {
      "status": "idle",
      "currentTask": null,
      "workload": 0.0,
      "lastHeartbeat": "2026-02-25T19:25:00Z"
    },
    "ops-agent": {
      "status": "busy",
      "currentTask": "TASK-006",
      "workload": 0.9,
      "lastHeartbeat": "2026-02-25T19:28:00Z"
    }
  }
}
```

### 5.4 Task Lifecycle Management

**Enhanced task format:**

```markdown
### TASK-012: Fix Discord Archive Cron Jobs
- **Status:** In Progress
- **Priority:** High
- **Assigned:** tech-agent
- **Origin:** #legal-general (user: sh0ter)
- **Created:** 2026-02-17T10:00:00Z
- **Due:** 2026-02-28T00:00:00Z
- **Dependencies:** TASK-004
- **History:**
  - 2026-02-17: Created by geoffrey in #legal-general
  - 2026-02-18: Routed to tech-agent (content match: "discord")
  - 2026-02-20: Status changed to In Progress
- **Context:** User reported archive jobs returning HTTP 400...
- **Checkpoints:**
  - 2026-02-21: Increased timeout to 600s
```

### 5.5 Implementation Priority

| Priority | Task | Effort |
|----------|------|--------|
| P0 | Create `agent-comms.json` and update on every handoff | Low |
| P0 | Create `agent-status.json` and update on heartbeats | Low |
| P1 | Add routing rules based on content keywords | Medium |
| P1 | Enhance task format with origin, history, dependencies | Medium |
| P2 | Create agent capability registry | Medium |
| P2 | Implement workload tracking | High |
| P3 | Multi-agent task coordination | High |

---

## 6. Summary

**What works:**
- Task files (`tasks.md`, `projects.md`, `focus.md`) exist and are used
- Agent hierarchy is defined in IDENTITY.md
- Basic subagent spawning works
- Channel-based routing provides clear organization

**What doesn't work:**
- No inter-agent communication tracking
- No automatic task routing based on content
- No workload awareness
- No handoff protocol with context preservation
- No recovery from misrouted tasks

**Immediate fixes needed:**
1. Create `agent-comms.json` for inter-agent messaging
2. Create `agent-status.json` for workload tracking
3. Add routing rules based on task content
4. Enhance task format with origin tracking and history

---

*Audit complete. Recommendations ready for review.*