# Agent Routing Rules

## Primary Routes

### Geoffrey (Orchestrator)
- **Trigger**: All messages via Discord
- **Action**: Handle directly OR spawn specialized agent
- **Condition**: Spawn when specialized knowledge needed

### Tech Agent (Technology)
- **Trigger**: #tech-* channels, `!tech` commands
- **Keywords**: code, bug, deploy, docker, server, infrastructure
- **Can Spawn**: dev-agent, devops-agent, qa-agent, doc-agent

### Legal Agent (Legal Practice)
- **Trigger**: #legal-* channels, `!legal` commands
- **Keywords**: case, client, motion, brief, discovery, contract
- **Cannot Spawn**: No subagents (hand back to Geoffrey)

### Ops Agent (Operations)
- **Trigger**: #ops-* channels, `!ops` commands
- **Keywords**: invoice, vendor, budget, hiring, compliance
- **Can Spawn**: finance-agent, hr-agent, compliance-agent

### Focus Agent (Productivity)
- **Trigger**: #exec-focus channel, `!focus` commands
- **Keywords**: pomodoro, focus, productivity, ADHD, task
- **Cannot Spawn**: Coaching role only

### Media Agent (Content)
- **Trigger**: Media-related requests
- **Keywords**: social, content, graphics, video, marketing
- **Cannot Spawn**: Content production only

---

## Routing Logic

```
Message arrives
  ↓
Check channel prefix
  ↓
├── #tech-* → tech-agent
├── #legal-* → legal-agent
├── #ops-* → ops-agent
├── #exec-* → geoffrey (or focus-agent)
├── #bot-* → geoffrey (system)
└── Direct → geoffrey
  ↓
Keyword analysis
  ↓
Workload check (agent-status.json)
  ↓
If agent available → Spawn
If agent busy → Queue or use backup
```

---

## Workload Thresholds

| Workload | Status | Action |
|----------|--------|--------|
| 0.0 | Idle | Available for any task |
| 0.3 | Light | Available |
| 0.6 | Moderate | Available, may queue |
| 0.8 | Heavy | Use backup agent |
| 1.0 | Full | Must queue or decline |

---

## Backup Routing

| Primary | Backup |
|---------|--------|
| tech-agent | geoffrey (basic tech) |
| legal-agent | geoffrey (triage only) |
| ops-agent | geoffrey (scheduling) |
| dev-agent | tech-agent |
| devops-agent | tech-agent |
| qa-agent | dev-agent |

---

## Handoff Protocol

When handing off:

1. Log to `agent-comms.json`:
```json
{
  "id": "MSG-XXX",
  "from": "geoffrey",
  "to": "tech-agent",
  "type": "task_handoff",
  "taskId": "TASK-123",
  "context": "Brief description",
  "timestamp": "ISO-8601",
  "status": "pending"
}
```

2. Update `agent-status.json`:
- Decrease sender workload
- Increase receiver workload

3. Notify user:
- "I'm handing this to tech-agent. They'll continue from here."

---

## Specialized Keywords

### Tech Keywords
- code, bug, fix, error, deploy, docker, container
- server, database, api, endpoint, build, test
- infrastructure, devops, ci/cd, pipeline

### Legal Keywords
- case, client, motion, brief, discovery, contract
- agreement, filing, deadline, privilege, confidential
- research, precedent, statute, regulation

### Operations Keywords
- invoice, payment, budget, finance, expense
- vendor, contractor, hiring, onboarding
- compliance, deadline, license, renewal

---

## Escalation Path

```
Agent gets stuck (2 failures)
  ↓
Try alternative approach
  ↓
Still stuck (3 failures)
  ↓
Report to Geoffrey with options
  ↓
5+ failures → Require user input
```