#!/bin/bash
# Weekly Planning - Sunday Evening Review
# Runs at 6:00 PM EST on Sundays
# Reviews calendar, tasks, emails for week ahead

export PATH="/home/sh0ter/.nvm/versions/node/v22.22.0/bin:$PATH"

LOCK_FILE="/tmp/weekly-planning.lock"
exec 200>"$LOCK_FILE"
if ! flock -n 200; then
    echo "$(date '+%Y-%m-%d %H:%M:%S') [SKIP] Weekly planning already running"
    exit 0
fi

echo "$(date '+%Y-%m-%d %H:%M:%S') [START] Weekly planning starting"

/home/sh0ter/.nvm/versions/node/v22.22.0/bin/openclaw agent \
    --agent geoffrey \
    --session-id "weekly-planning" \
    --timeout 300 \
    --message "WEEKLY PLANNING - $(date '+%%A, %%B %%d, %%Y')

Review and plan for the week ahead:

1. **Calendar Review** - Check Google Calendar for the next 7 days using the gog skill
2. **Task Review** - Review tasks/tasks.md, identify blockers, flag conflicts
3. **Email Review** - Check for important unread emails
4. **Project Review** - Summarize status of active projects from tasks/projects.md
5. **Week Plan** - Create prioritized plan with:
   - Key meetings and prep needed
   - Focus items for each day
   - Potential conflicts or issues
   - Reminders about deadlines

Format as:
📋 WEEKLY PLAN - [Week of Date]
═══════════════════════════════════════

📅 UPCOMING WEEK
─────────────────────────────────
[Day-by-day calendar overview]

🎯 TOP PRIORITIES
─────────────────────────────────
[3-5 key items for the week]

⚠️ BLOCKERS & CONFLICTS
─────────────────────────────────
[Any scheduling conflicts or blockers]

📌 REMINDERS & DEADLINES
─────────────────────────────────
[Important deadlines this week]

═══════════════════════════════════════
Prepared by Geoffrey 🦝

Post this to Discord channel #exec-focus (1465473118943445056) using the message tool."

echo "$(date '+%Y-%m-%d %H:%M:%S') [END] Weekly planning complete"