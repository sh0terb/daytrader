# Implementation Plan: Inter-Agent Communication System

**Project:** PRJ-003 (Inter-Agent System)
**Created:** 2026-02-25
**Status:** Ready for Assignment
**Based on:** `prd/inter-agent-system-prd.md`

---

## Overview

This implementation plan breaks down the PRD into actionable tasks organized by phase and priority. Tasks are assigned to appropriate agents based on capabilities.

---

## Phase 1: Foundation (Week 1)

**Goal:** Implement core infrastructure for inter-agent communication.

### Sprint 1.1: Database & Core Files

| Task ID | Description | Assigned | Priority | Est. Effort |
|---------|-------------|----------|----------|-------------|
| IMPL-001 | Create SQLite database schema for agent-comms | tech-agent | P0 | 2h |
| IMPL-002 | Migrate existing agent-comms.json to SQLite | tech-agent | P0 | 1h |
| IMPL-003 | Create agent-capabilities.json schema | geoffrey | P1 | 1h |
| IMPL-004 | Create task-checkpoints/ directory structure | geoffrey | P1 | 0.5h |

### Sprint 1.2: Workload Tracking

| Task ID | Description | Assigned | Priority | Est. Effort |
|---------|-------------|----------|----------|-------------|
| IMPL-005 | Implement workload calculation function | geoffrey | P0 | 2h |
| IMPL-006 | Update agent-status.json on task assignment | geoffrey | P0 | 1h |
| IMPL-007 | Implement heartbeat status update | geoffrey | P1 | 1h |

### Sprint 1.3: Discord Integration

| Task ID | Description | Assigned | Priority | Est. Effort |
|---------|-------------|----------|----------|-------------|
| IMPL-008 | Create status message formatter for Discord | geoffrey | P1 | 1h |
| IMPL-009 | Implement #bot-status hourly summary | geoffrey | P1 | 2h |
| IMPL-010 | Implement on-demand status command | geoffrey | P2 | 1h |

---

## Phase 2: Routing Engine (Week 2)

**Goal:** Implement content-based routing and capability matching.

### Sprint 2.1: Keyword Extraction

| Task ID | Description | Assigned | Priority | Est. Effort |
|---------|-------------|----------|----------|-------------|
| IMPL-011 | Implement keyword extraction from task content | tech-agent | P0 | 3h |
| IMPL-012 | Create keyword-to-agent scoring algorithm | tech-agent | P0 | 2h |
| IMPL-013 | Implement confidence threshold logic | tech-agent | P0 | 1h |

### Sprint 2.2: Capability Registry

| Task ID | Description | Assigned | Priority | Est. Effort |
|---------|-------------|----------|----------|-------------|
| IMPL-014 | Create agent-capabilities.json with all agents | geoffrey | P1 | 1h |
| IMPL-015 | Implement capability matching function | tech-agent | P1 | 2h |
| IMPL-016 | Create capability query API | tech-agent | P2 | 2h |

### Sprint 2.3: Routing Corrections

| Task ID | Description | Assigned | Priority | Est. Effort |
|---------|-------------|----------|----------|-------------|
| IMPL-017 | Create routing-corrections.json schema | geoffrey | P1 | 0.5h |
| IMPL-018 | Implement explicit "route to X" command handler | geoffrey | P1 | 2h |
| IMPL-019 | Implement implicit learning from manual reassignments | tech-agent | P2 | 3h |
| IMPL-020 | Implement routing weight adjustment | tech-agent | P2 | 2h |

---

## Phase 3: Coordination & Recovery (Week 3)

**Goal:** Implement multi-agent coordination and recovery.

### Sprint 3.1: Multi-Agent Tasks

| Task ID | Description | Assigned | Priority | Est. Effort |
|---------|-------------|----------|----------|-------------|
| IMPL-021 | Implement parent/child task relationships | geoffrey | P1 | 3h |
| IMPL-022 | Create dependency tracking in tasks.md | geoffrey | P1 | 2h |
| IMPL-023 | Implement progress aggregation for multi-agent tasks | geoffrey | P1 | 2h |

### Sprint 3.2: Checkpointing

| Task ID | Description | Assigned | Priority | Est. Effort |
|---------|-------------|----------|----------|-------------|
| IMPL-024 | Implement task state serialization | tech-agent | P1 | 2h |
| IMPL-025 | Create checkpoint save function (every 5 min) | tech-agent | P1 | 2h |
| IMPL-026 | Implement checkpoint recovery function | tech-agent | P1 | 2h |

### Sprint 3.3: Failure Detection & Recovery

| Task ID | Description | Assigned | Priority | Est. Effort |
|---------|-------------|----------|----------|-------------|
| IMPL-027 | Implement missed heartbeat detection | geoffrey | P1 | 2h |
| IMPL-028 | Implement automatic task reassignment | geoffrey | P1 | 2h |
| IMPL-029 | Create recovery message with context | geoffrey | P2 | 1h |

---

## Phase 4: Google Tasks & Cost Tracking (Week 4)

**Goal:** Implement external integrations and cost tracking.

### Sprint 4.1: Google Tasks Integration

| Task ID | Description | Assigned | Priority | Est. Effort |
|---------|-------------|----------|----------|-------------|
| IMPL-030 | Implement Google Tasks one-way sync (all tasks) | geoffrey | P1 | 3h |
| IMPL-031 | Detect human-actionable tasks | geoffrey | P1 | 1h |
| IMPL-032 | Implement bi-directional sync for human tasks | geoffrey | P1 | 3h |
| IMPL-033 | Create sync conflict resolution | geoffrey | P2 | 2h |

### Sprint 4.2: Cost Tracking

| Task ID | Description | Assigned | Priority | Est. Effort |
|---------|-------------|----------|----------|-------------|
| IMPL-034 | Create cost-tracking.json schema | geoffrey | P1 | 1h |
| IMPL-035 | Implement per-agent cost logging | geoffrey | P1 | 2h |
| IMPL-036 | Implement per-task cost attribution | geoffrey | P2 | 2h |
| IMPL-037 | Create cost summary report function | geoffrey | P2 | 1h |

### Sprint 4.3: Polish & Documentation

| Task ID | Description | Assigned | Priority | Est. Effort |
|---------|-------------|----------|----------|-------------|
| IMPL-038 | Update IDENTITY.md with final system docs | geoffrey | P2 | 1h |
| IMPL-039 | Update dashboard to show agent status | tech-agent | P1 | 3h |
| IMPL-040 | Create user guide for routing corrections | geoffrey | P2 | 1h |

---

## Task Assignment Summary

### By Agent

| Agent | Tasks | Total Effort |
|-------|-------|--------------|
| geoffrey | IMPL-003, 004, 005, 006, 007, 008, 009, 010, 014, 017, 018, 021, 022, 023, 027, 028, 029, 030, 031, 032, 033, 034, 035, 036, 037, 038, 040 | ~35h |
| tech-agent | IMPL-001, 002, 011, 012, 013, 015, 016, 019, 020, 024, 025, 026, 039 | ~28h |

### By Priority

| Priority | Count | Total Effort |
|----------|-------|--------------|
| P0 | 8 | 13h |
| P1 | 22 | 45h |
| P2 | 10 | 19h |

---

## Dependencies

```
IMPL-001 ──► IMPL-002
IMPL-003 ──► IMPL-015
IMPL-011 ──► IMPL-012 ──► IMPL-013
IMPL-017 ──► IMPL-018
IMPL-019 ──► IMPL-020
IMPL-024 ──► IMPL-025 ──► IMPL-026
IMPL-027 ──► IMPL-028 ──► IMPL-029
IMPL-030 ──► IMPL-032
IMPL-031 ──► IMPL-032
IMPL-034 ──► IMPL-035 ──► IMPL-036
```

---

## First Tasks to Assign

### tech-agent (SQLite work)
- IMPL-001: Create SQLite database schema for agent-comms
- IMPL-002: Migrate existing agent-comms.json to SQLite

### geoffrey (Core tracking)
- IMPL-003: Create agent-capabilities.json schema
- IMPL-004: Create task-checkpoints/ directory structure
- IMPL-005: Implement workload calculation function

---

*Plan created: 2026-02-25*
*Ready for subagent assignment*