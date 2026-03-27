# State Management System

A lightweight state persistence system for maintaining agent context and data across sessions.

## Overview

This system provides file-based state persistence using JSON files stored in the `state/` directory. It's designed to maintain:

- **Current State**: Active context and session data
- **Agent State**: Agent configuration and capabilities
- **Tasks**: Task tracking for work items

## Directory Structure

```
state/
├── current_state.json    # Active session state
├── agent_state.json      # Agent configuration
├── tasks.json           # Task tracking
└── tools/
    └── state_manager.py  # State management CLI tool
```

## State Files

### current_state.json

```json
{
  "lastUpdated": "2025-01-13T00:00:00Z",
  "status": "active",
  "currentTask": "maintaining_state_persistence",
  "context": {
    "userName": "Bob",
    "projectName": "Project Alpha",
    "projectDeadline": "2025-09-30"
  }
}
```

### agent_state.json

```json
{
  "agentId": "stateful-agent-001",
  "name": "Stateful Assistant",
  "version": "1.0.0",
  "stateFormat": "2.0",
  "persistentMemory": true,
  "capabilities": [
    "state-persistence",
    "context-awareness",
    "multi-turn-conversation",
    "task-tracking"
  ]
}
```

### tasks.json

```json
{
  "activeTasks": [
    {
      "id": "task-001",
      "description": "Initialize state persistence system",
      "status": "completed",
      "priority": "high"
    }
  ],
  "completedTasks": [],
  "lastTaskUpdate": "2025-01-13T00:00:00Z"
}
```

## Usage

### CLI Tool

```bash
# Get current state
python state/tools/state_manager.py state --get

# Set a context value
python state/tools/state_manager.py context --set userName "Alice"

# Add a task
python state/tools/state_manager.py task --add "New task description"

# Complete a task
python state/tools/state_manager.py task --complete task-001
```

### Programmatic Usage

```python
from state_manager import StateManager

sm = StateManager()

# Get context
user = sm.get_context("userName")

# Set context
sm.set_context("currentProject", "New Project")

# Add task
sm.add_task({
    "description": "Implement feature X",
    "status": "pending",
    "priority": "high"
})
```

## Features

- **Lightweight**: Simple JSON file-based storage
- **Type-safe**: JSON serialization preserves data types
- **Timestamped**: Automatic timestamping of updates
- **CLI-friendly**: Easy to use from command line
- **Python API**: Clean programmatic interface

## Context Variables

The following context variables are tracked:

| Variable | Description | Example Value |
|----------|-------------|---------------|
| userName | User's name | "Bob" |
| projectName | Current project name | "Project Alpha" |
| projectDeadline | Project deadline | "2025-09-30" |

## Task Management

Tasks have the following properties:

- `id`: Auto-generated unique identifier
- `description`: Task description
- `status`: pending, in-progress, or completed
- `priority`: low, medium, or high

---

*Last updated: 2025-01-13*