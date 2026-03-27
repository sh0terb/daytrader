# Janus Dashboard Task System Enhancement

**Created:** 2026-02-28
**Status:** Planning
**Priority:** High
**Project:** Janus Dashboard

---

## Problem Statement

The Janus dashboard task system has several issues:

1. **Tasks not reliably parsed** - Parser only recognizes `TASK-XXX` format, missing `IMPL-XXX`, `MIGR-XXX`, `PRJ-XXX`
2. **No filters or search** - Tasks displayed as flat list with no filtering capabilities
3. **No archival** - Completed tasks remain in main view indefinitely
4. **No work product viewer** - No way to view attached files or work products from tasks

---

## Requirements

### REQ-1: Fix Task Parsing
**Priority:** P0
**Description:** Task parser must recognize all task ID formats.

**Formats to support:**
- `TASK-XXX` - General tasks
- `IMPL-XXX` - Implementation tasks
- `MIGR-XXX` - Migration tasks
- `PRJ-XXX` - Project items (already supported in projects.md)

**Implementation:**
- Update `parseTasksMd()` regex pattern
- Add `category` field based on prefix
- Ensure backward compatibility

### REQ-2: Add Filters and Search
**Priority:** P0
**Description:** All tabs in the dashboard should have filter and search capabilities.

**Filters needed:**
- Status filter: Todo, In Progress, Blocked, Done, Archived
- Priority filter: Critical, High, Medium, Low
- Assigned filter: Agent dropdown
- Project filter: Project dropdown
- Date range filter: Created, Due, Completed

**Search:**
- Full-text search across title, description, action, blocker
- Real-time filtering as user types
- Highlight matching text

**Tabs to update:**
- Tasks tab
- Projects tab
- Agents tab
- Sessions tab
- Logs tab

### REQ-3: Task Archival
**Priority:** P1
**Description:** Completed tasks should be archived after a configurable period.

**Archival logic:**
- Default: Archive tasks with status "Done" after 7 days
- Configurable retention period
- Move to `tasks/archive/YYYY-MM-DD.md` file
- Archive button for manual archival
- "View Archive" toggle in UI
- Restore from archive capability

**Archive file format:**
```markdown
# Archived Tasks - YYYY-MM-DD

_Archived from tasks.md on YYYY-MM-DD_

## Completed Tasks

### TASK-001: Task Title
...
```

### REQ-4: Work Product Viewer
**Priority:** P1
**Description:** Task list should include a viewer for work products.

**Features:**
- Detect file paths in task description/action fields
- Preview panel for common file types:
  - Markdown files (rendered)
  - Code files (syntax highlighted)
  - Images (displayed inline)
  - JSON/YAML (formatted)
- Expandable viewer in task card
- Full-screen viewer option
- Link to open in external editor

**Implementation:**
- Add `workProducts` field to Task interface
- Parse file paths from description/action
- Create `WorkProductViewer` component
- Add API endpoint: `GET /api/dashboard/file?path=...`

---

## Implementation Plan

### Phase 1: Fix Task Parsing (P0)
| Task | Description | Est. Time |
|------|-------------|-----------|
| JANUS-001 | Update parseTasksMd regex | 1h |
| JANUS-002 | Add category field | 30m |
| JANUS-003 | Test with existing tasks.md | 30m |

### Phase 2: Filters and Search (P0)
| Task | Description | Est. Time |
|------|-------------|-----------|
| JANUS-004 | Create FilterBar component | 2h |
| JANUS-005 | Add status/priority filters | 1h |
| JANUS-006 | Add assigned/project filters | 1h |
| JANUS-007 | Implement search functionality | 2h |
| JANUS-008 | Apply to all tabs | 2h |

### Phase 3: Task Archival (P1)
| Task | Description | Est. Time |
|------|-------------|-----------|
| JANUS-009 | Create archive logic | 2h |
| JANUS-010 | Add archive API endpoints | 1h |
| JANUS-011 | Add archive UI components | 2h |
| JANUS-012 | Add restore functionality | 1h |

### Phase 4: Work Product Viewer (P1)
| Task | Description | Est. Time |
|------|-------------|-----------|
| JANUS-013 | Create WorkProductViewer component | 3h |
| JANUS-014 | Add file preview API endpoint | 2h |
| JANUS-015 | Integrate with TaskManager | 1h |
| JANUS-016 | Add syntax highlighting | 1h |

---

## Technical Details

### Updated Task Parser

```typescript
function parseTasksMd(content: string): any[] {
    const tasks: any[] = [];
    const lines = content.split('\n');
    let currentTask: any = null;
    let currentSection = '';

    // Updated regex to match all task formats
    const taskRegex = /^### ((TASK|IMPL|MIGR|PRJ)-\d+):?\s*(.+)?/;

    for (const line of lines) {
        if (line.startsWith('## ')) {
            currentSection = line.replace('## ', '').trim();
        }
        else if (line.match(taskRegex)) {
            if (currentTask) tasks.push(currentTask);
            const match = line.match(taskRegex);
            if (match) {
                const prefix = match[2]; // TASK, IMPL, MIGR, PRJ
                currentTask = {
                    id: match[1],
                    section: currentSection,
                    title: match[3]?.trim() || match[1],
                    category: prefix.toLowerCase() // task, impl, migr, prj
                };
            }
        }
        else if (currentTask && line.startsWith('- **')) {
            const propMatch = line.match(/- \*\*(.+?):?\*\*\s*(.+)/);
            if (propMatch) {
                const key = propMatch[1].toLowerCase().replace(/\s+/g, '_');
                currentTask[key] = propMatch[2].trim();
            }
        }
    }
    if (currentTask) tasks.push(currentTask);
    return tasks;
}
```

### FilterBar Component

```tsx
interface FilterBarProps {
    filters: {
        status?: string[];
        priority?: string[];
        assigned?: string[];
        project?: string[];
        search?: string;
    };
    onFilterChange: (filters: FilterBarProps['filters']) => void;
}

function FilterBar({ filters, onFilterChange }: FilterBarProps) {
    // Status dropdown, Priority dropdown, Assigned dropdown, Project dropdown
    // Search input with real-time filtering
    // Clear filters button
}
```

### Archive API Endpoints

```
POST /api/dashboard/global/tasks/archive
  - Body: { taskId: string }
  - Moves task to archive file

GET /api/dashboard/global/tasks/archived
  - Returns archived tasks from archive files

POST /api/dashboard/global/tasks/restore
  - Body: { taskId: string, archiveDate: string }
  - Restores task from archive
```

### File Preview API

```
GET /api/dashboard/file?path=/path/to/file.md
  - Returns file content with type detection
  - Supports: text, markdown, code, json, yaml, image
```

---

## UI Mockups

### Task List with Filters

```
┌─────────────────────────────────────────────────────────────┐
│ Global Task Manager                          [+ Create Task] │
├─────────────────────────────────────────────────────────────┤
│ [🔍 Search tasks...                                        ] │
│                                                             │
│ Status: [All ▼]  Priority: [All ▼]  Assigned: [All ▼]      │
│ Project: [All ▼]  Date: [All ▼]                             │
│                                                             │
│ ┌─────────────────────────────────────────────────────────┐ │
│ │ ### IMPL-039: Update Dashboard to Show Agent Status    │ │
│ │ Section: Phase 4  |  Priority: P1  |  Status: In Progress│
│ │ Assigned: tech-agent  |  Project: PRJ-003               │ │
│ │                                                         │ │
│ │ Description: Integrate agent status display into Janus │ │
│ │ Work Products: 📄 /prd/inter-agent-native-integration.md│ │
│ │               📄 /scripts/route-command.sh              │ │
│ │                                                         │ │
│ │ [View Files ▼]  [Status: In Progress ▼]  [Archive]     │ │
│ └─────────────────────────────────────────────────────────┘ │
└─────────────────────────────────────────────────────────────┘
```

---

## Dependencies

- Janus dashboard must be rebuilt (TypeScript errors fixed first)
- File preview requires security considerations (path traversal prevention)
- Archive requires file system write permissions

---

## Success Criteria

1. All task formats (TASK, IMPL, MIGR, PRJ) appear in dashboard
2. Filters work correctly across all tabs
3. Search returns relevant results in real-time
4. Completed tasks automatically archive after 7 days
5. Work products are viewable from task list

---

*Last updated: 2026-02-28*