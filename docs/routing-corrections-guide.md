# Routing Corrections Guide

**Project:** PRJ-003 (Inter-Agent Communication System)
**Created:** 2026-02-28
**Purpose:** How to use and understand the agent routing correction system

---

## Overview

The Inter-Agent Routing System automatically routes tasks to the most appropriate agent based on content analysis. When routing decisions need correction, the system learns from feedback to improve future routing.

---

## Automatic Routing

### How It Works

1. **Keyword Extraction**: The system extracts keywords from task content
2. **Agent Scoring**: Each agent receives a score based on keyword matches
3. **Workload Check**: Agents with workload ≥ 0.8 are skipped
4. **Confidence Calculation**: Confidence score determines routing action

### Confidence Thresholds

| Confidence | Action |
|------------|--------|
| ≥ 0.7 | Auto-route to best match |
| 0.4 - 0.7 | Route with suggestion logged |
| < 0.4 | Route to Geoffrey for manual review |

### Keyword Categories

| Category | Keywords | Primary Agent |
|----------|----------|---------------|
| **Tech** | server, docker, deploy, kubernetes, code, bug, fix, debug, api, database, sql, infrastructure, devops | tech-agent |
| **Legal** | case, client, motion, brief, legal, court, precedent, statute, regulation, filing, deposition, discovery | legal-agent |
| **Ops** | invoice, budget, payment, finance, vendor, contract, procurement, compliance, hr, hiring | ops-agent |
| **Coord** | calendar, schedule, meeting, appointment, status, monitor, coordinate, assign, route | geoffrey |
| **Focus** | focus, adhd, productivity, accountability, habit, routine, distraction | focus-agent |

---

## Manual Routing Corrections

### Explicit Route Command

To explicitly route a task to a specific agent, use:

```
route to <agent>
```

**Examples:**
- `route to tech-agent` — Route current task to tech-agent
- `route to legal-agent` — Route current task to legal-agent
- `route to ops-agent` — Route current task to ops-agent

### When to Use Manual Routing

- Task content is ambiguous
- Multiple domains involved (e.g., legal tech)
- Specific expertise required
- Previous routing was incorrect

---

## Learning from Corrections

### Implicit Learning

The system automatically learns from manual reassignments:

1. When you reassign a task, the system records the correction
2. Keywords from the task are identified
3. Weights are adjusted:
   - **Decreased** for the agent you reassigned FROM
   - **Increased** for the agent you reassigned TO

### Weight Adjustment

| Action | Weight Change |
|--------|---------------|
| Correct routing | +0.1 to matched keyword |
| Incorrect routing | -0.1 to matched keyword |

**Weight Limits:**
- Minimum: 0.5
- Maximum: 2.0
- Default: 1.0

### Viewing Current Weights

```bash
# Show all learned weights
./scripts/weight-adjuster.sh --show-weights

# Show weights for specific agent
./scripts/weight-adjuster.sh --show-weights tech-agent
```

### Resetting Weights

```bash
# Reset specific agent's weights
./scripts/weight-adjuster.sh --reset tech-agent

# Reset all weights
./scripts/weight-adjuster.sh --reset
```

---

## Routing Correction Log

All corrections are logged in `memory/routing-corrections.json`:

```json
{
  "corrections": [
    {
      "id": "CORR-2026-0001",
      "timestamp": "2026-02-28T10:00:00Z",
      "taskId": "TASK-020",
      "fromAgent": "ops-agent",
      "toAgent": "tech-agent",
      "keywords": ["server", "docker"],
      "type": "explicit"
    }
  ]
}
```

### Correction Types

| Type | Description |
|------|-------------|
| `explicit` | User directly requested reassignment |
| `implicit` | System detected manual reassignment |

---

## Workflow Examples

### Example 1: Explicit Routing

```
User: "Fix the Docker container issue"
System: Routes to tech-agent (confidence: 0.95)
User: "Actually route to ops-agent instead"
System: 
  - Logs correction
  - Adjusts weights: "docker" keyword +0.1 for ops-agent, -0.1 for tech-agent
  - Routes to ops-agent
```

### Example 2: Implicit Learning

```
User: Creates task in #legal-general: "Deploy the new contract template"
System: Routes to tech-agent (keyword: "deploy")
User: Manually reassigns to legal-agent
System:
  - Detects reassignment
  - Logs implicit correction
  - Adjusts weights: "deploy" keyword adjusted for both agents
```

### Example 3: Low Confidence

```
User: "Review the invoice for the server maintenance"
System: 
  - Keywords: invoice (ops), server (tech)
  - Confidence: 0.52 (ambiguous)
  - Routes to ops-agent (higher score)
  - Logs uncertainty
```

---

## Best Practices

### For Task Creators

1. **Be specific** — Include domain-specific keywords
2. **Use channel appropriately** — Tasks in #tech-dev will naturally route to tech-agent
3. **Correct routing** — Use "route to X" when routing is wrong
4. **Don't override frequently** — Let the system learn

### For Agents

1. **Check routing confidence** — Low confidence may indicate ambiguity
2. **Report misrouted tasks** — Help improve the system
3. **Update keywords** — If you notice missing keywords for your domain

---

## Troubleshooting

### Task routed to wrong agent repeatedly

1. Check current weights: `./scripts/weight-adjuster.sh --show-weights`
2. Make explicit correction: "route to <correct-agent>"
3. Verify weight adjustment was applied

### No routing decision made

- Check agent workload in `memory/agent-status.json`
- If all agents have workload ≥ 0.8, task will route to geoffrey for manual assignment

### Routing corrections not learning

- Verify `memory/routing-corrections.json` is writable
- Check correction was logged after manual reassignment
- Run `./scripts/implicit-learning.sh <task-id> <new-agent> <old-agent>` to force learning

---

## Files Reference

| File | Purpose |
|------|---------|
| `scripts/route-command.sh` | Handle explicit route commands |
| `scripts/keyword-extractor.sh` | Extract keywords from content |
| `scripts/routing-scorer.sh` | Score agents and determine routing |
| `scripts/implicit-learning.sh` | Learn from manual reassignments |
| `scripts/weight-adjuster.sh` | Adjust and view routing weights |
| `memory/routing-corrections.json` | Correction log and learned weights |
| `memory/agent-capabilities.json` | Agent capability definitions |

---

## Related Documentation

- [IDENTITY.md](../IDENTITY.md) — Agent routing rules
- [routing-rules.md](../memory/routing-rules.md) — Detailed routing rules
- [agent-capabilities.json](../memory/agent-capabilities.json) — Capability registry

---

*Last updated: 2026-02-28 by geoffrey*