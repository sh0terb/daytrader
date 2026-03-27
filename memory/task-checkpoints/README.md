# Task Checkpoints Directory

This directory stores task checkpoints for recovery and context preservation.

## Purpose

- **Recovery:** Restore task state after agent failure
- **Context Preservation:** Maintain context across handoffs
- **Audit Trail:** Track task progress over time

## Structure

```
task-checkpoints/
├── TASK-001/
│   ├── checkpoint-2026-02-25T19-30-00.json
│   ├── checkpoint-2026-02-25T19-35-00.json
│   └── latest.json -> checkpoint-2026-02-25T19-35-00.json
├── TASK-002/
│   └── ...
└── README.md (this file)
```

## Checkpoint Format

```json
{
  "taskId": "TASK-001",
  "checkpointId": "CP-2026-0225-1930",
  "timestamp": "2026-02-25T19:30:00Z",
  "agent": "geoffrey",
  "state": {
    "status": "in_progress",
    "progress": 0.6,
    "completedSteps": ["step1", "step2"],
    "pendingSteps": ["step3", "step4"],
    "context": {
      "files": ["/path/to/file"],
      "notes": "Working on...",
      "blockers": []
    }
  }
}
```

## Retention Policy

- Keep last 10 checkpoints per task
- Archive checkpoints older than 7 days
- Delete checkpoints for completed tasks after 24 hours

## Created

2026-02-25 by geoffrey (IMPL-004)