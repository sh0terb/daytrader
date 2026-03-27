# Inter-Agent Communication System - User Guide

**Version:** 1.0
**Created:** 2026-02-25
**Author:** geoffrey

---

## Overview

The Inter-Agent Communication System enables intelligent task routing, workload balancing, and coordination between multiple AI agents. This guide covers how to use the system effectively.

---

## Quick Reference

### Commands

| Command | Description | Example |
|---------|-------------|---------|
| `route to <agent>` | Route task to specific agent | "route to tech-agent" |
| `agent status` | Show all agent status | "agent status" |
| `agent workload` | Show workload distribution | "agent workload" |
| `reroute <task> to <agent>` | Reassign task | "reroute TASK-001 to legal-agent" |

---

## Agent Capabilities

### geoffrey (Executive Assistant)
- **Best for:** Coordination, scheduling, monitoring, routing
- **Keywords:** calendar, schedule, meeting, coordinate, assign, route
- **Backup for:** All other agents

### tech-agent (Technology Specialist)
- **Best for:** Coding, debugging, infrastructure, databases
- **Keywords:** server, docker, deploy, code, bug, fix, debug, database
- **Model:** kimi-k2.5:cloud

### legal-agent (Legal Specialist)
- **Best for:** Legal research, drafting, case management
- **Keywords:** case, motion, brief, legal, court, precedent, statute
- **Model:** glm-5:cloud

### ops-agent (Operations Specialist)
- **Best for:** Finance, vendor management, compliance, HR
- **Keywords:** invoice, budget, payment, finance, vendor, compliance
- **Model:** glm-5:cloud

### focus-agent (Focus/ADHD Coach)
- **Best for:** ADHD coaching, accountability, productivity
- **Keywords:** focus, adhd, productivity, accountability, habit
- **Model:** glm-5:cloud

---

## Routing Corrections

### Explicit Correction
Use when you want to override the routing decision:

```
route to <agent>
reroute to <agent>
assign to <agent>
give this to <agent>
```

Example:
```
route to tech-agent
```

### Implicit Learning
The system automatically learns from:
- Manual task reassignments
- Task completion patterns
- Keyword associations

---

## Status Updates

### Discord Channels
- **#bot-status:** Hourly summaries, status updates
- **#n0tifications:** Task assignments, completions

### Status Indicators
| Emoji | Status | Meaning |
|-------|--------|---------|
| 🟢 | active | Working on tasks |
| ���� | idle | Available for assignment |
| 🟠 | busy | At capacity |
| 🔴 | error | Experiencing issues |
| ⚫ | offline | Not responding |

---

## Task Assignment

### Automatic Routing
Tasks are automatically routed based on:
1. **Keyword matching** - Content analysis for relevant terms
2. **Capability matching** - Agent skill levels
3. **Workload balancing** - Current agent load
4. **Confidence scoring** - How certain the routing is

### Confidence Thresholds
- **≥70%:** Auto-route to best agent
- **40-70%:** Suggest route, wait for confirmation
- **<40%:** Route to geoffrey for manual review

---

## Google Tasks Integration

### One-Way Sync (All Tasks)
All tasks from the dashboard are synced to Google Tasks automatically.

### Bi-Directional Sync (Human Tasks)
Tasks marked as requiring human action sync both ways:
- Changes in Google Tasks → Dashboard
- Changes in Dashboard → Google Tasks

### Marking Tasks as Human-Actionable
- Assign to "sh0ter" or "user"
- Add `@human` tag in description
- Put in special project

---

## Cost Tracking

### Per-Agent Costs
Each agent tracks:
- Total tokens used
- Total cost (USD)
- Tasks completed
- Average cost per task

### Viewing Costs
```
cost report agent
cost report project
cost summary
cost daily
```

---

## Recovery

### Automatic Recovery
If an agent fails (misses heartbeat for 10+ minutes):
1. System detects failure
2. Tasks reassigned to backup agent
3. Checkpoint restored for context
4. Recovery message logged

### Manual Recovery
```
./failure-recovery.sh recover <agent>
```

---

## File Locations

| File | Purpose |
|------|---------|
| `memory/agent-comms.json` | Message log (JSON) |
| `memory/agent-comms.db` | Message log (SQLite) |
| `memory/agent-status.json` | Agent workload tracking |
| `memory/agent-capabilities.json` | Capability definitions |
| `memory/routing-corrections.json` | Learning corrections |
| `memory/cost-tracking.json` | Cost attribution |
| `memory/task-checkpoints/` | Task checkpoints |

---

## Troubleshooting

### Task Not Routing Correctly
1. Check agent workload: `agent workload`
2. Use explicit routing: `route to <agent>`
3. System will learn from correction

### Agent Shows Offline
1. Check last heartbeat in agent-status.json
2. Run recovery: `./failure-recovery.sh recover <agent>`
3. Check agent logs

### Costs Too High
1. Run `cost report agent` to see breakdown
2. Consider using cheaper models for simple tasks
3. Review task complexity before assignment

---

*Last Updated: 2026-02-25*
*Maintained by: geoffrey*