# PRD: Inter-Agent Communication and Task Routing System

**Version:** 1.0.0
**Created:** 2026-02-25
**Author:** Geoffrey (Executive Assistant)
**Status:** Draft for Review
**Project:** PRJ-003 (Inter-Agent System)

---

## Executive Summary

This PRD defines a comprehensive inter-agent communication and task routing system that enables seamless coordination between AI agents in the OpenClaw environment. The system addresses gaps identified in the 2026-02-25 audit, including lack of inter-agent messaging, workload awareness, and content-based routing.

**Key Deliverables:**
1. Inter-agent message queue with structured logging
2. Content-based task routing engine
3. Agent capability registry
4. Workload balancing system
5. Multi-agent coordination protocol
6. Recovery and checkpointing mechanisms

**Timeline:** 2-4 weeks
**Impact:** 80% reduction in misrouted tasks, real-time agent coordination, improved task completion rates

---

## Problem Statement

### Current State

The OpenClaw agent system currently operates with:
- Channel-based routing only (no content analysis)
- No inter-agent communication tracking
- No workload awareness or balancing
- Manual task assignment without capability matching
- No recovery mechanism for failed handoffs
- Limited visibility into agent state

### Pain Points

1. **Misrouted Tasks:** Tasks created in wrong channels stay there, requiring manual intervention
2. **Lost Context:** Handoffs between agents lose critical context
3. **Workload Imbalance:** Some agents overloaded while others idle
4. **No Visibility:** User can't see which agent is working on what
5. **Coordination Gaps:** Multi-agent tasks have no coordination protocol
6. **No Recovery:** Failed handoffs or crashed agents leave tasks in limbo

### Business Impact

| Issue | Impact | Frequency |
|-------|--------|-----------|
| Misrouted tasks | 2-4 hour delays | 3-5x per week |
| Lost context | Re-explanation overhead | Every handoff |
| Workload imbalance | Slower completion | 2-3x per week |
| No visibility | User frustration | Daily |

---

## Goals & Success Metrics

### Primary Goals

1. **Eliminate Misrouted Tasks:** Auto-route based on content analysis
2. **Preserve Context:** Structured handoff protocol with full context transfer
3. **Balance Workload:** Real-time workload tracking and intelligent assignment
4. **Enable Coordination:** Multi-agent task coordination with clear ownership
5. **Provide Visibility:** Dashboard showing all agent states and task assignments

### Success Metrics

| Metric | Current | Target | Measurement |
|--------|---------|--------|-------------|
| Misrouted tasks | 30% | <5% | Task audit log |
| Handoff context loss | 80% | <10% | Context checklist completion |
| Workload variance | 0.8 | <0.3 | Agent workload std dev |
| Task completion time | 4h avg | 2h avg | Time tracking |
| User satisfaction | N/A | 4.5/5 | Periodic survey |
| Agent utilization | Unknown | 60-80% | Dashboard metrics |

---

## User Stories

### Primary Persona: RJ
- Solo law firm owner, tech entrepreneur
- Uses multiple AI agents for different domains
- Needs seamless coordination without manual oversight
- Values efficiency and accountability

### User Stories

**US-001: Automatic Task Routing**
> As RJ, when I create a task in any channel, I want it automatically routed to the best agent so I don't have to think about which agent to use.

**US-002: Context Preservation**
> As RJ, when a task is handed off between agents, I want the context preserved so I don't have to re-explain the situation.

**US-003: Workload Visibility**
> As RJ, when I check the dashboard, I want to see which agents are busy and what they're working on so I know my requests are being handled.

**US-004: Multi-Agent Coordination**
> As RJ, when I have a complex task requiring multiple skills, I want agents to coordinate automatically without my intervention.

**US-005: Task Recovery**
> As RJ, when an agent fails or times out, I want the task recovered and reassigned so nothing falls through the cracks.

**US-006: Origin Tracking**
> As RJ, when I review a task, I want to see its full history including who created it, where, and all routing decisions so I understand the context.

---

## Functional Requirements

### FR-001: Inter-Agent Message Queue

**Priority:** P0 (Critical)

**Description:** A structured message queue for inter-agent communication.

**Requirements:**
- Asynchronous message delivery between agents
- Message types: task_handoff, status_update, request_help, broadcast, acknowledgment
- Priority levels for message urgency
- Delivery status tracking (pending, delivered, acknowledged, failed)
- Message retention for 7 days
- Full-text search capability

**Data Structure:**
```json
{
  "id": "MSG-2026-0001",
  "from": "geoffrey",
  "to": "tech-agent",
  "type": "task_handoff",
  "priority": "high",
  "taskId": "TASK-012",
  "context": {
    "summary": "User reported server issue...",
    "files": ["/var/log/syslog"],
    "conversationHistory": [...],
    "blockers": [],
    "suggestedApproach": "Check Docker logs first"
  },
  "timestamp": "2026-02-25T19:30:00Z",
  "status": "delivered",
  "acknowledgedAt": "2026-02-25T19:31:00Z"
}
```

**API Endpoints:**
```
POST /api/agent-comms/send
GET  /api/agent-comms/receive?agent=<id>
POST /api/agent-comms/acknowledge/<messageId>
GET  /api/agent-comms/status/<messageId>
```

---

### FR-002: Content-Based Task Routing Engine

**Priority:** P0 (Critical)

**Description:** Automatic task routing based on content analysis.

**Requirements:**
- Keyword extraction and classification
- Multi-keyword scoring algorithm
- Confidence threshold for routing decisions
- Override capability for user-specified routing
- Routing reason logging for audit trail
- Support for custom routing rules

**Routing Algorithm:**
```
1. Extract keywords from task content
2. Score each agent based on keyword matches
3. Check agent workload (reject if >0.8)
4. If confidence > 0.7, auto-route
5. If confidence 0.4-0.7, route to best match + log uncertainty
6. If confidence < 0.4, route to geoffrey for manual routing
```

**Routing Rules File:** `memory/routing-rules.md` (already created)

---

### FR-003: Agent Capability Registry

**Priority:** P1 (High)

**Description:** A registry of agent capabilities for intelligent task matching.

**Requirements:**
- Capability definitions for each agent
- Skill level ratings (1-5)
- Dependency mapping (which capabilities require others)
- Dynamic capability updates based on learned performance
- Query API for task-capability matching

**Data Structure:**
```json
{
  "agentId": "tech-agent",
  "capabilities": [
    {
      "name": "coding",
      "level": 5,
      "lastUsed": "2026-02-25T19:00:00Z",
      "successRate": 0.95
    },
    {
      "name": "debugging",
      "level": 4,
      "lastUsed": "2026-02-24T15:00:00Z",
      "successRate": 0.88
    }
  ],
  "preferredModel": "kimi-k2.5:cloud",
  "maxConcurrentTasks": 2
}
```

---

### FR-004: Workload Balancing System

**Priority:** P1 (High)

**Description:** Real-time workload tracking and intelligent task distribution.

**Requirements:**
- Real-time workload calculation (0.0 - 1.0)
- Task complexity estimation
- Agent availability tracking
- Automatic load balancing
- Backup agent assignment when primary is busy
- Workload history for capacity planning

**Workload Calculation:**
```python
def calculate_workload(agent):
    active_tasks = get_active_tasks(agent)
    total_workload = 0.0
    
    for task in active_tasks:
        complexity = estimate_complexity(task)
        progress = task.progress
        total_workload += complexity * (1 - progress)
    
    return min(total_workload, 1.0)
```

**Status Updates:**
- On task assignment: workload += task_complexity
- On task completion: workload -= task_complexity
- On heartbeat: verify workload accuracy

---

### FR-005: Multi-Agent Coordination Protocol

**Priority:** P1 (High)

**Description:** Protocol for coordinating tasks that require multiple agents.

**Requirements:**
- Parent/child task relationships
- Dependency tracking between subtasks
- Coordinator agent assignment
- Progress aggregation
- Failure propagation
- Completion synchronization

**Coordination Flow:**
```
1. Geoffrey identifies multi-agent task
2. Geoffrey creates parent task (coordinator)
3. Geoffrey creates subtasks for each agent
4. Geoffrey logs dependencies in parent task
5. Geoffrey broadcasts task start to all agents
6. Agents update subtask progress
7. Geoffrey monitors and aggregates progress
8. On completion, Geoffrey closes parent task
```

**Data Structure:**
```json
{
  "taskId": "TASK-020",
  "type": "multi-agent",
  "coordinator": "geoffrey",
  "subtasks": [
    {"taskId": "TASK-021", "agent": "tech-agent", "status": "in_progress"},
    {"taskId": "TASK-022", "agent": "legal-agent", "status": "pending", "dependsOn": ["TASK-021"]}
  ],
  "overallProgress": 0.3
}
```

---

### FR-006: Recovery and Checkpointing

**Priority:** P2 (Medium)

**Description:** Mechanisms for recovering from agent failures and lost context.

**Requirements:**
- Automatic checkpointing every 5 minutes
- Task state serialization
- Agent failure detection (missed heartbeats)
- Automatic task reassignment on failure
- Context recovery from last checkpoint
- Manual rollback capability

**Checkpoint Structure:**
```json
{
  "taskId": "TASK-012",
  "checkpointId": "CP-2026-0225-1930",
  "timestamp": "2026-02-25T19:30:00Z",
  "state": {
    "status": "in_progress",
    "progress": 0.6,
    "completedSteps": [...],
    "pendingSteps": [...],
    "context": {...}
  }
}
```

**Recovery Protocol:**
```
1. Detect agent failure (missed heartbeat >5 min)
2. Update agent-status.json (status → error)
3. Find last checkpoint for active task
4. Reassign task to backup agent
5. Send recovery message with checkpoint context
6. Log recovery in agent-comms.json
```

---

### FR-007: Task Origin and History Tracking

**Priority:** P2 (Medium)

**Description:** Complete audit trail for every task from creation to completion.

**Requirements:**
- Origin tracking (channel, user, timestamp)
- Routing decision logging
- Status change history
- Handoff history with context
- Checkpoint history
- Completion summary

**History Format:**
```markdown
### TASK-012: Fix Discord Archive Cron Jobs
- **Origin:** #legal-general (user: sh0ter)
- **Created:** 2026-02-17T10:00:00Z by geoffrey
- **Routing History:**
  - 2026-02-17 10:00: Created in #legal-general
  - 2026-02-17 10:05: Routed to tech-agent (content match: "discord, cron")
  - 2026-02-17 10:10: Acknowledged by tech-agent
- **Status History:**
  - 2026-02-17 10:00: Todo
  - 2026-02-17 10:10: In Progress
  - 2026-02-18 15:00: Blocked (waiting for API key)
  - 2026-02-20 09:00: In Progress
  - 2026-02-21 10:00: Done
- **Handoff History:**
  - 2026-02-17 10:05: geoffrey → tech-agent (context: "User reported...")
```

---

## Non-Functional Requirements

### Performance

| Metric | Target |
|--------|--------|
| Routing decision time | <100ms |
| Message delivery time | <500ms |
| Workload calculation | <50ms |
| Dashboard refresh | <1s |
| Checkpoint overhead | <10ms |

### Reliability

- 99.9% message delivery success rate
- No message loss on agent failure
- Automatic recovery within 5 minutes
- Data persistence across gateway restarts

### Scalability

- Support for 10+ concurrent agents
- Support for 100+ concurrent tasks
- Support for 1000+ messages per day
- Minimal performance degradation at scale

### Security

- No sensitive data in message logs
- PII redaction in handoff context
- Agent authentication required
- Audit trail integrity

---

## Configuration Schema

```yaml
# inter-agent-config.yaml

# Message Queue Settings
messageQueue:
  retentionDays: 7
  maxQueueSize: 1000
  deliveryTimeout: 30s
  retryAttempts: 3

# Routing Settings
routing:
  confidenceThreshold: 0.7
  workloadThreshold: 0.8
  enableAutoRouting: true
  logAllDecisions: true

# Workload Settings
workload:
  updateInterval: 60s
  checkpointInterval: 300s
  heartbeatTimeout: 300s

# Recovery Settings
recovery:
  enabled: true
  autoReassign: true
  maxReassignAttempts: 2
  backupAgentPolicy: "nearest-capability"

# Agent Capabilities
agents:
  geoffrey:
    capabilities:
      - coordination
      - scheduling
      - monitoring
    maxWorkload: 0.8
    backupFor: [tech-agent, ops-agent, legal-agent]
    
  tech-agent:
    capabilities:
      - coding: 5
      - debugging: 4
      - infrastructure: 4
    maxWorkload: 0.9
    backupFor: [ops-agent]
    
  legal-agent:
    capabilities:
      - legal-research: 5
      - drafting: 4
      - case-management: 4
    maxWorkload: 0.7
    
  ops-agent:
    capabilities:
      - finance: 3
      - vendor-management: 4
      - compliance: 3
    maxWorkload: 0.8
```

---

## Implementation Phases

### Phase 1: Foundation (Week 1)

**Goal:** Implement core infrastructure for inter-agent communication.

| Task | Description | Effort |
|------|-------------|--------|
| TASK-012 ✅ | Create agent-comms.json | Done |
| TASK-013 ✅ | Create agent-status.json | Done |
| TASK-014 ✅ | Update IDENTITY.md with protocol | Done |
| TASK-015 ✅ | Create routing-rules.md | Done |
| TASK-017 | Implement message queue API | 2 days |
| TASK-018 | Implement workload tracking API | 1 day |
| TASK-019 | Update dashboard to show agent status | 1 day |

### Phase 2: Routing Engine (Week 2)

**Goal:** Implement content-based routing and capability matching.

| Task | Description | Effort |
|------|-------------|--------|
| TASK-020 | Implement keyword extraction | 1 day |
| TASK-021 | Implement scoring algorithm | 1 day |
| TASK-022 | Implement capability registry | 1 day |
| TASK-023 | Implement routing decision logging | 0.5 day |
| TASK-024 | Integrate with agent-comms | 0.5 day |

### Phase 3: Coordination & Recovery (Week 3)

**Goal:** Implement multi-agent coordination and recovery.

| Task | Description | Effort |
|------|-------------|--------|
| TASK-025 | Implement parent/child task relationships | 1 day |
| TASK-026 | Implement checkpointing | 1 day |
| TASK-027 | Implement failure detection | 0.5 day |
| TASK-028 | Implement automatic reassignment | 1 day |
| TASK-029 | Implement history tracking | 0.5 day |

### Phase 4: Polish & Testing (Week 4)

**Goal:** Test, refine, and document the system.

| Task | Description | Effort |
|------|-------------|--------|
| TASK-030 | End-to-end testing | 2 days |
| TASK-031 | Performance optimization | 1 day |
| TASK-032 | Documentation update | 1 day |
| TASK-033 | User acceptance testing | 1 day |

---

## Decisions Made

### 1. Message Persistence
**Decision:** SQLite
**Rationale:** Faster queries, indexing, better for large volumes, supports complex queries for audit trails.
**Implementation:** Create `memory/agent-comms.db` with tables for messages, agents, and audit logs.

### 2. Routing Learning
**Decision:** Yes, learn from corrections
**Rationale:** Improves routing accuracy over time, adapts to user patterns.
**Implementation:** 
- Log routing corrections in `memory/routing-corrections.json`
- Track keyword→agent success rates
- Adjust routing weights based on feedback
- User can explicitly correct routing: "route to X instead"

### 3. External Integration
**Decision:** One-way sync from dashboard to Google Tasks
**Rationale:** User currently uses Google Tasks, want visibility without managing multiple systems.
**Implementation:**
- Agent with `gog` skill syncs tasks to Google Tasks
- Sync direction: Dashboard → Google Tasks (one-way)
- Task status changes in dashboard reflected in Google Tasks
- Configuration: Which task lists to sync

### 4. Mobile Support
**Decision:** Display agent status in #n0tifications or #bot-status channel
**Rationale:** User already monitors these channels, no need for separate mobile interface.
**Implementation:**
- Heartbeat messages to #bot-status showing agent states
- Task assignment notifications to #n0tifications
- Summary format optimized for mobile viewing
- On-demand status query via Discord command

### 5. Cost Tracking
**Decision:** Yes, track per-agent costs
**Rationale:** Enables cost attribution, budgeting, and optimization.
**Implementation:**
- Log model usage per agent (model, tokens, cost)
- Track costs per task and project
- Dashboard shows cost breakdown
- Monthly cost reports

---

## Open Questions

**Resolved:** All original open questions have been answered.

### Follow-Up Questions

1. **Google Tasks Sync Scope:** All tasks should sync to Google Tasks.
   - **Bi-directional sync** ONLY for tasks that require human action (user is assigned)
   - One-way sync (Dashboard → Google Tasks) for all other tasks
   - Implementation: Check task assignment, enable two-way sync if user is assignee

2. **Cost Budget Thresholds:** No limits for now.
   - Janus dashboard is supposed to manage quota and key switching
   - Current quota limits appear inaccurate - needs investigation
   - Defer cost thresholds until quota tracking is accurate

3. **Routing Correction Feedback:** Both methods supported.
   - **Explicit:** "route to X instead" command
   - **Implicit:** System detects manual task reassignment and learns
   - Both feed into routing weights for future decisions

4. **Status Update Frequency:** Three modes:
   - **Heartbeat:** Express update on every heartbeat (status changes)
   - **Hourly:** Scheduled summary of all agent states
   - **On demand:** User can query status anytime via command

---

## Additional Decisions Needed

1. **Task Assignment Detection:** How do we identify "tasks that require human action"?
   - **All of the above:**
     - Tasks assigned to "sh0ter" or "user"
     - Tasks with specific label/tag (e.g., `@human`, `needs-human`)
     - Tasks in certain projects configured for human involvement
   - Implementation: Check all three conditions, enable bi-directional sync if any match

2. **Quota Tracking Investigation:** Should we create a task to investigate why Janus quota limits are inaccurate?
   - **Decision:** Yes, create task but mark as **low priority**
   - Task created: TASK-017 (see tasks/tasks.md)

---

## Implementation Tasks

### Immediate (Phase 1)
- [ ] TASK-017: Investigate Janus quota tracking inaccuracy (Low Priority)

### From Decisions
- [ ] Create SQLite database schema for agent-comms
- [ ] Implement routing correction logging
- [ ] Implement Google Tasks bi-directional sync for human-actionable tasks
- [ ] Implement cost tracking per agent
- [ ] Implement Discord status updates (heartbeat/hourly/on-demand)

---

## Dependencies

### Existing Infrastructure

- `tasks/tasks.md` - Task queue
- `IDENTITY.md` - Agent definitions
- `openclaw agent --agent <id>` - Agent context switching
- Dashboard Control UI

### New Infrastructure

- `memory/agent-comms.json` - Message queue (created)
- `memory/agent-status.json` - Status tracking (created)
- `memory/routing-rules.md` - Routing rules (created)
- `memory/agent-capabilities.json` - Capability registry (to create)
- `memory/task-checkpoints/` - Checkpoint storage (to create)

### API Requirements

- REST API for message queue operations
- WebSocket events for real-time status updates
- Dashboard integration for agent status display

---

## Appendix A: Agent Capability Matrix

| Agent | Coding | Debug | Infra | Legal | Finance | Coord |
|-------|--------|-------|-------|-------|---------|-------|
| geoffrey | 2 | 2 | 2 | 3 | 3 | 5 |
| tech-agent | 5 | 4 | 4 | 1 | 1 | 2 |
| legal-agent | 1 | 1 | 1 | 5 | 2 | 2 |
| ops-agent | 2 | 2 | 3 | 2 | 4 | 3 |
| focus-agent | 1 | 1 | 1 | 1 | 1 | 4 |

---

## Appendix B: Message Flow Diagram

```
┌─────────────────────────────────────────────────────────────────┐
│                     INTER-AGENT MESSAGE FLOW                    │
├─────────────────────────────────────────────────────────────────┤
│                                                                 │
│  1. Task Created                                                │
│     ┌─────────┐                                                 │
│     │  User   │ ──creates task──▶ tasks/tasks.md               │
│     └─────────┘                                                 │
│           │                                                     │
│           ▼                                                     │
│  2. Routing Decision                                            │
│     ┌──────────┐                                                │
│     │ geoffrey │ ◀──reads── tasks/tasks.md                     │
│     └──────────┘                                                │
│           │                                                     │
│           ├──analyze content──▶ routing-rules.md               │
│           │                                                     │
│           ├──check workload──▶ agent-status.json               │
│           │                                                     │
│           ▼                                                     │
│  3. Task Handoff                                                │
│     ┌──────────┐     ┌─────────────┐                           │
│     │ geoffrey │ ───▶│agent-comms │                           │
│     └──────────┘     └─────────────┘                           │
│           │                │                                    │
│           │                ▼                                    │
│           │         ┌─────────────┐                            │
│           │         │ tech-agent  │                            │
│           │         └─────────────┘                            │
│           │                                                     │
│           ▼                                                     │
│  4. Status Update                                               │
│     ┌─────────────┐                                             │
│     │agent-status │ ◀──updates── tech-agent (heartbeat)        │
│     └─────────────┘                                             │
│           │                                                     │
│           ▼                                                     │
│  5. Completion                                                  │
│     ┌─────────────┐                                             │
│     │ tasks.md    │ ◀──marks done── tech-agent                 │
│     └─────────────┘                                             │
│                                                                 │
└─────────────────────────────────────────────────────────────────┘
```

---

**Document Status:** Draft - Ready for Review
**Next Step:** User review and prioritization
**Estimated Implementation:** 2-4 weeks

---

*🦝 Geoffrey - Executive Assistant AI*