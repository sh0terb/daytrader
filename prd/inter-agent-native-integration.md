# Inter-Agent System: Native OpenClaw Integration

**Created:** 2026-02-28
**Status:** Planning
**Priority:** High
**Project:** PRJ-003 Enhancement

---

## Overview

The PRJ-003 Inter-Agent System was built using shell scripts before we understood OpenClaw's native multi-agent capabilities. This document outlines how to upgrade our system to use native `sessions_spawn`, per-agent tool restrictions, and the orchestrator pattern.

---

## Current State (Shell-Based)

### Scripts Created (PRJ-003)
| Script | Purpose | Native Alternative |
|--------|---------|-------------------|
| `route-command.sh` | Route tasks to agents | `sessions_spawn` with `agentId` |
| `multi-agent-task.sh` | Parent/child tasks | Orchestrator pattern (`maxSpawnDepth: 2`) |
| `failure-recovery.sh` | Handle agent failures | Sub-agent timeout + announce |
| `keyword-extractor.sh` | Extract routing keywords | Keep (pre-processing) |
| `routing-scorer.sh` | Score agents | Keep (routing logic) |
| `routing-decision.sh` | Make routing decision | Keep (routing logic) |
| `agent-status.json` | Track workload | Use `sessions_list` |
| `checkpoint-manager.sh` | Task checkpointing | Keep (task persistence) |

### What We Built
- Content-based routing via keyword extraction
- Workload-aware agent selection
- Checkpointing and failure recovery
- Google Tasks sync
- Cost tracking

---

## Native OpenClaw Capabilities

### 1. Sub-Agent Spawning (`sessions_spawn`)

```json
{
  "task": "Fix the bug in TaskManager.tsx",
  "agentId": "tech-agent",
  "model": "kimi-k2.5:cloud",
  "thinking": "medium",
  "runTimeoutSeconds": 600,
  "thread": true,
  "mode": "run"
}
```

**Benefits:**
- Non-blocking (returns immediately)
- Automatic result announcement back to requester
- Built-in timeout handling
- Thread binding for follow-ups
- Proper session isolation

### 2. Orchestrator Pattern (`maxSpawnDepth: 2`)

```json5
{
  agents: {
    defaults: {
      subagents: {
        maxSpawnDepth: 2,
        maxChildrenPerAgent: 5,
        maxConcurrent: 8,
        runTimeoutSeconds: 900,
      },
    },
  },
}
```

**Enables:**
- Geoffrey (main) → spawns specialized agent
- Specialized agent → spawns worker agents
- Cascade stop when parent stops
- Announce chain: worker → orchestrator → main

### 3. Per-Agent Tool Restrictions

```json5
{
  agents: {
    list: [
      {
        id: "geoffrey",
        default: true,
        name: "Executive Assistant",
        workspace: "~/.openclaw/workspace",
        sandbox: { mode: "off" },
        subagents: {
          allowAgents: ["*"],  // Can spawn any agent
        },
      },
      {
        id: "legal-agent",
        name: "Legal Research Agent",
        workspace: "~/.openclaw/workspace-legal",
        sandbox: { mode: "non-main" },
        tools: {
          deny: ["browser", "exec", "gateway", "nodes"],
          allow: ["read", "write", "edit", "message", "web_search", "web_fetch"],
        },
      },
      {
        id: "tech-agent",
        name: "Technology Agent",
        workspace: "~/.openclaw/workspace",
        tools: { profile: "coding" },
        subagents: {
          allowAgents: ["*"],
        },
      },
      {
        id: "ops-agent",
        name: "Operations Agent",
        workspace: "~/.openclaw/workspace",
        tools: {
          allow: ["read", "write", "edit", "exec", "message", "cron", "gateway"],
          deny: ["browser"],
        },
      },
      {
        id: "focus-agent",
        name: "Focus/Productivity Agent",
        workspace: "~/.openclaw/workspace",
        tools: {
          allow: ["read", "write", "message", "web_search"],
          deny: ["exec", "browser", "gateway"],
        },
      },
    ],
  },
}
```

### 4. Tool Groups (Shorthands)

| Group | Tools |
|-------|-------|
| `group:runtime` | `exec`, `bash`, `process` |
| `group:fs` | `read`, `write`, `edit`, `apply_patch` |
| `group:sessions` | `sessions_list`, `sessions_history`, `sessions_send`, `sessions_spawn` |
| `group:memory` | `memory_search`, `memory_get` |
| `group:ui` | `browser`, `canvas` |
| `group:automation` | `cron`, `gateway` |
| `group:messaging` | `message` |
| `group:nodes` | `nodes` |

### 5. Auth Isolation

Each agent has its own auth store:
```
~/.openclaw/agents/<agentId>/agent/auth-profiles.json
```

Credentials are **not shared** between agents by default.

---

## Proposed Architecture Upgrade

### Phase 1: Configuration Update

1. **Update `openclaw.jsonc`** with per-agent configurations:
   - Define each agent with appropriate tool restrictions
   - Set `maxSpawnDepth: 2` for orchestrator pattern
   - Configure sub-agent defaults (model, timeout, concurrency)

2. **Create agent workspaces:**
   ```
   ~/.openclaw/workspace-legal/  (legal-agent)
   ~/.openclaw/workspace-tech/   (tech-agent, or share main workspace)
   ~/.openclaw/workspace-ops/    (ops-agent)
   ```

### Phase 2: Update Routing System

1. **Replace `route-command.sh`** with native `sessions_spawn`:
   - Keep keyword extraction and scoring
   - Use `sessions_spawn` to delegate to selected agent
   - Automatic result announcement

2. **Update `multi-agent-task.sh`** for orchestrator pattern:
   - Parent task uses `sessions_spawn` with `mode: "session"` + `thread: true`
   - Child tasks spawned by orchestrator agent
   - Use `sessions_list` and `sessions_history` for coordination

### Phase 3: Update Status Tracking

1. **Replace manual `agent-status.json`** with `sessions_list`:
   - Query active sessions for each agent
   - Derive workload from session count and state
   - More accurate real-time data

2. **Keep checkpoint system** for task persistence:
   - Checkpoints still useful for long-running tasks
   - Integrate with native session management

### Phase 4: Update IDENTITY.md

Replace shell-based spawning with native tool usage:

```markdown
### How to Spawn a Subagent:

**Native (Preferred):**
Use the sessions_spawn tool:
\`\`\`json
{
  "task": "Fix the bug in TaskManager.tsx",
  "agentId": "tech-agent",
  "model": "kimi-k2.5:cloud",
  "runTimeoutSeconds": 600
}
\`\`\`

**Legacy (Shell Scripts):**
Use routing scripts for complex multi-step workflows:
- ./scripts/route-command.sh --task "..." --agent tech-agent
```

---

## Configuration Changes Required

### 1. Update `openclaw.jsonc`

```json5
{
  agents: {
    defaults: {
      subagents: {
        maxSpawnDepth: 2,
        maxChildrenPerAgent: 5,
        maxConcurrent: 8,
        runTimeoutSeconds: 900,
        model: "glm-5:cloud",
        thinking: "low",
      },
    },
    list: [
      {
        id: "geoffrey",
        default: true,
        name: "Executive Assistant",
        workspace: "~/.openclaw/workspace",
        sandbox: { mode: "off" },
        subagents: { allowAgents: ["*"] },
      },
      {
        id: "legal-agent",
        name: "Legal Research Agent",
        workspace: "~/.openclaw/workspace",
        sandbox: { mode: "non-main" },
        tools: {
          deny: ["browser", "nodes", "gateway"],
          allow: ["read", "write", "edit", "message", "web_search", "web_fetch"],
        },
      },
      {
        id: "tech-agent",
        name: "Technology Agent",
        workspace: "~/.openclaw/workspace",
        tools: { profile: "coding" },
        subagents: { allowAgents: ["*"] },
      },
      {
        id: "ops-agent",
        name: "Operations Agent",
        workspace: "~/.openclaw/workspace",
        tools: {
          allow: ["group:fs", "group:runtime", "message", "cron", "gateway"],
          deny: ["browser"],
        },
      },
      {
        id: "focus-agent",
        name: "Focus/Productivity Agent",
        workspace: "~/.openclaw/workspace",
        tools: {
          allow: ["read", "write", "message", "web_search"],
          deny: ["exec", "browser", "gateway"],
        },
      },
    ],
  },
}
```

### 2. Bindings for Channel Routing

```json5
{
  bindings: [
    // Discord channel bindings
    { agentId: "tech-agent", match: { provider: "discord", peer: { id: "1472125582757331094" } } },  // #tech-dev
    { agentId: "tech-agent", match: { provider: "discord", peer: { id: "1472125580781682792" } } },  // #tech-general
    { agentId: "legal-agent", match: { provider: "discord", peer: { id: "1472125540336140289" } } },  // #legal-general
    { agentId: "legal-agent", match: { provider: "discord", peer: { id: "1472125541246173276" } } },  // #legal-cases
  ],
}
```

---

## Migration Plan

### Tasks

| Task | Priority | Description |
|------|----------|-------------|
| MIGR-001 | P0 | Update `openclaw.jsonc` with agent configurations |
| MIGR-002 | P0 | Test `sessions_spawn` with tech-agent |
| MIGR-003 | P1 | Update IDENTITY.md with native spawning instructions |
| MIGR-004 | P1 | Create `scripts/spawn-agent.sh` wrapper using `sessions_spawn` |
| MIGR-005 | P1 | Update `routing-decision.sh` to use native spawning |
| MIGR-006 | P2 | Replace `agent-status.json` with `sessions_list` queries |
| MIGR-007 | P2 | Update dashboard to use `sessions_list` for agent status |
| MIGR-008 | P2 | Add Discord channel bindings for auto-routing |
| MIGR-009 | P3 | Create agent auth profiles (isolated per-agent auth) |

---

## Benefits of Native Integration

1. **Reliability**: Native spawning handles timeouts, failures, and retries automatically
2. **Visibility**: `sessions_list` and `/subagents` command show active runs
3. **Thread Binding**: Sub-agents can be bound to Discord threads for follow-ups
4. **Result Announcement**: Automatic result delivery back to requester chat
5. **Tool Isolation**: Per-agent tool restrictions prevent accidental data access
6. **Auth Isolation**: Each agent has separate auth profiles
7. **Orchestrator Pattern**: `maxSpawnDepth: 2` enables hierarchical delegation
8. **Cascade Stop**: Stopping a parent automatically stops children

---

## What to Keep

The following scripts remain useful:

1. **`keyword-extractor.sh`** - Pre-processing for routing decisions
2. **`routing-scorer.sh`** - Agent scoring algorithm
3. **`routing-decision.sh`** - Decision logic (updated to use native spawning)
4. **`checkpoint-manager.sh`** - Task persistence for long-running tasks
5. **`failure-recovery.sh`** - Fallback if native timeout insufficient
6. **`google-tasks-sync.sh`** - External integration
7. **`cost-tracker.sh`** - Cost attribution

---

## References

- [Sub-agents Documentation](https://docs.openclaw.ai/tools/subagents)
- [Agent Send Documentation](https://docs.openclaw.ai/tools/agent-send)
- [ACP Agents Documentation](https://docs.openclaw.ai/tools/acp-agents)
- [Multi-Agent Sandbox & Tools](https://docs.openclaw.ai/tools/multi-agent-sandbox-tools)

---

*Last updated: 2026-02-28*