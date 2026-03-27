#!/bin/bash
# Start My Day - Morning Briefing
# Runs at 9:00 AM EST every weekday
# Sends consolidated morning briefing to #exec-focus

export PATH="/home/sh0ter/.nvm/versions/node/v22.22.0/bin:$PATH"

LOCK_FILE="/tmp/start-my-day.lock"
exec 200>"$LOCK_FILE"
if ! flock -n 200; then
    echo "$(date '+%Y-%m-%d %H:%M:%S') [SKIP] Start My Day already running"
    exit 0
fi

echo "$(date '+%Y-%m-%d %H:%M:%S') [START] Morning briefing starting"

/home/sh0ter/.nvm/versions/node/v22.22.0/bin/openclaw agent \
    --agent geoffrey \
    --session-id "start-my-day" \
    --timeout 300 \
    --message "MORNING BRIEFING - $(date '+%%A, %%B %%d, %%Y')

Run the Start My Day protocol:

1. **Calendar** - Check Google Calendar for today's events using the gog skill
2. **Tasks** - Check tasks/focus.md and tasks/tasks.md for priorities
3. **Email** - Summarize unread emails needing attention today (privacy mode: sender + subject only for legal accounts)
4. **Weather** - Get weather for Syracuse, NY using the weather skill
5. **System Status** - Check gateway and node health
6. **Project Updates** - Summarize active project status from tasks/projects.md

Format as:
🌅 GOOD MORNING, RJ
═══════════════════════════════════════
[Date]

📅 TODAY'S AGENDA
─────────────────────────────────
[Calendar events with prep notes]

📋 TASKS & PROJECTS
─────────────────────────────────
[Overdue + Today's priorities from tasks]

📧 EMAILS NEEDING ATTENTION
─────────────────────────────────
[Urgent emails summary]

☀️ WEATHER
─────────────────────────────────
[Weather for the day]

🖥️ SYSTEM STATUS
─────────────────────────────────
[Gateway + Node health]

═══════════════════════════════════════
Generated in X.Xs | 🦝

Post this to Discord channel #exec-focus (1465473118943445056) using the message tool."

echo "$(date '+%Y-%m-%d %H:%M:%S') [END] Morning briefing complete"