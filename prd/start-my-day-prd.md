# PRD: Start My Day - Morning Briefing Skill

**Version:** 0.1.0 (Draft)
**Created:** 2026-02-25
**Author:** Geoffrey (with RJ)
**Status:** Draft for Review

---

## Executive Summary

A morning briefing skill that consolidates daily priorities, calendar, tasks, news, and actionable items into a single, efficient summary. Triggered by natural language phrases like "start my day" or "let's get started."

---

## Problem Statement

**Current State:**
- User must check multiple sources manually each morning
- Information is scattered across calendar, email, task systems, news sources
- No unified view of priorities and action items
- Time lost to context-switching between tools

**Pain Points:**
1. Morning routine is fragmented and inefficient
2. Important emails may be missed or delayed
3. Task/project status requires manual review
4. News consumption is unstructured
5. System health is reactive, not proactive

**Opportunity:**
Consolidate all morning-relevant information into a single, actionable briefing that takes <2 minutes to consume but provides complete situational awareness.

---

## Goals & Success Metrics

### Primary Goals
1. **Efficiency:** Reduce morning information-gathering time by 80%
2. **Completeness:** Surface all time-sensitive items requiring attention
3. **Actionability:** Provide drafts, suggestions, and clear next steps
4. **Personalization:** Learn user preferences over time

### Success Metrics
| Metric | Target | Measurement |
|--------|--------|-------------|
| Briefing consumption time | <2 min | User feedback |
| Actionable items surfaced | 95%+ relevant | User rating |
| Email response rate | Same-day for priority items | Tracking |
| User satisfaction | 4.5/5 rating | Periodic survey |
| Daily usage | 80%+ of weekdays | Invocation logs |

---

## User Stories

### Primary Persona: RJ
- Solo law firm owner, tech enthusiast, entrepreneur
- Busy professional with ADHD (needs structured, concise information)
- Values efficiency and actionable insights
- Multiple projects across legal, tech, and business domains

### User Stories

**US-001: Daily Agenda**
> As RJ, when I start my day, I want to see my calendar events for today so I can prepare mentally and avoid surprises.

**US-002: Task Priorities**
> As RJ, when I start my day, I want to see my most important tasks with deadlines so I know what to focus on first.

**US-003: Email Summary with Drafts**
> As RJ, when I start my day, I want to see urgent emails that need replies, with pre-written drafts, so I can respond quickly.

**US-004: News Briefing**
> As RJ, when I start my day, I want curated news in my areas of interest (politics, tech, AI, legal) so I stay informed without doom-scrolling.

**US-005: GitHub Discoveries**
> As RJ, when I start my day, I want to see interesting or trending GitHub projects relevant to my interests so I can discover useful tools.

**US-006: System Health**
> As RJ, when I start my day, I want to know if my systems are healthy so I can address issues proactively.

**US-007: Project Status**
> As RJ, when I start my day, I want a brief status of active projects so I know where things stand.

---

## Functional Requirements

### Trigger Phrases
The skill activates when the user says any of:
- "start my day"
- "let's get started"
- "good morning" (with context)
- "morning briefing"
- "start the day"
- Customizable aliases

### Core Modules

#### 1. Calendar Module
**Priority: P0 (Essential)**

**Inputs:**
- Google Calendar via `gog` skill
- Configured calendar IDs (work, personal, etc.)

**Outputs:**
```
📅 TODAY'S AGENDA
────────────────────────────��────
09:00 - 10:00  Client Call: Smith Case
12:00 - 13:00  Lunch w/ Sarah
15:00 - 16:30  Deposition Prep
─────────────────────────────────
3 events | Next event in 2h 15m
```

**Features:**
- Events for today with times
- Travel time warnings (if applicable)
- Conflicts highlighted
- Prep time suggestions for important meetings
- Links to join video calls

**Configuration:**
```yaml
calendar:
  sources:
    - id: "primary"
      label: "Work"
    - id: "personal"
      label: "Personal"
      optional: true
  lookAhead: "24h"
  showTravelTime: true
```

---

#### 2. Task/Project Module
**Priority: P0 (Essential)**

**Inputs:**
- `tasks/tasks.md` - Global task queue (local)
- `tasks/projects.md` - Active projects (local)
- `tasks/focus.md` - Current focus items (local)
- **Google Tasks API** - Cloud-synced tasks (via `gog` skill or CLI)
- `MEMORY.md` - Long-term memory/context

**Google Tasks Integration Options:**

| Option | Type | Pros | Cons |
|--------|------|------|------|
| **gog skill** | CLI | Already integrated, Google Workspace | Requires auth setup |
| **gtasks-terminal** | CLI | Advanced features, multi-account | Python dependency |
| **Tasks.org** | Android app | Open source, Google Tasks sync | Mobile-only |

**Recommendation:** Use existing `gog` skill for Google Tasks API access. Tasks.org can be used on Android for mobile task entry, syncing back to Google Tasks which Geoffrey can read.

**Alternative: Open-Source Task Management**

For users preferring privacy-first, self-hosted solutions:

| Tool | Platform | Sync | API |
|------|----------|------|-----|
| **Taskwarrior** | CLI | Taskserver/Inthe.AM | REST API |
| **Tasks.org** | Android | Google Tasks, DAVx5, CalDAV | Open source |
| **Vikunja** | Web/CLI | Self-hosted | REST API |
| **Super Productivity** | Cross-platform | WebDAV, Nextcloud | REST API |

**Outputs:**
```
📋 TASKS & PROJECTS
─────────────────────────────────
🔴 CRITICAL
  • TASK-012: File motion (Due: TODAY)
  • TASK-008: Client response (Overdue: 2 days)

🟡 HIGH PRIORITY
  • TASK-015: Review contract draft
  • PRJ-003: Janus Dashboard (85% complete)

📌 FOCUS TODAY
  Previous: Tech meeting prep
  Suggested: Clear overdue items first
─────────────────────────────────
2 overdue | 5 due this week
```

**Features:**
- Priority-sorted task list
- Overdue items highlighted
- Project progress summaries
- Focus item from previous day
- AI-suggested priorities
- **Google Tasks sync** (read from cloud tasks)
- **Mobile entry** (via Tasks.org on Android)

**Configuration:**
```yaml
tasks:
  # Local task management
  local:
    showOverdue: true
    overdueThreshold: "2d"
    projectProgress: true
    suggestFocus: true
    
  # Google Tasks integration (optional)
  google:
    enabled: true
    tasklists:
      - "default"  # Main task list
      - "work"     # Work tasks
    sync: "read"  # read-only or read-write
    
  # Alternative: Taskwarrior (optional)
  taskwarrior:
    enabled: false
    binary: "/usr/bin/task"
    
  # Mobile sync via Tasks.org
  tasksOrg:
    syncProvider: "google-tasks"  # or "davx5", "caldav"
```

---

#### 3. Email Module
**Priority: P0 (Essential)**

**Inputs:**
- Gmail via `gog` skill
- Configured labels/filters
- Priority senders list

**Privacy Considerations for Legal Work:**

| Account Type | Data Access | PII Handling | Draft Generation |
|--------------|-------------|--------------|------------------|
| **Personal** | Full content | Can include details | Yes, with context |
| **Work/Legal** | Sender + Subject only | Strip PII | No drafts (confidential) |
| **Work/Legal** | Summary mode | AI-generated summary | Summarized context only |

**Legal Work Email Handling:**
- **Default:** Display sender and subject only (no content)
- **On-Demand Summary:** User can request a summary with PII stripped
- **No Auto-Drafts:** Legal emails require careful review before drafting

**PII Stripping for On-Demand Summaries:**
When user requests a summary of a legal email, the system will:
1. Extract key information (topic, urgency, action required)
2. Redact all PII: client names, case numbers, dates, dollar amounts, opposing parties
3. Provide a sanitized summary suitable for context
4. Never store or log the original content

**Outputs:**

**Personal Account (Full Access):**
```
📧 EMAILS NEEDING ATTENTION (Personal)
─────────────────────────────────
🔴 URGENT (2)
  1. Sarah Chen - Contract Review Request
     📝 Draft: "Hi Sarah, I've reviewed the contract..."
     
  2. Court Clerk - Filing Deadline Reminder
     📝 Draft: "Thank you for the reminder. I will..."

🟡 FOLLOW-UP (3)
  • John Smith - Meeting reschedule request
─────────────────────────────────
5 threads | 2 with drafts ready
```

**Work/Legal Account (Privacy Mode):**
```
📧 EMAILS NEEDING ATTENTION (Work - Confidential)
─────────────────────────────────
🔴 NEW MESSAGES (3)
  1. [CLIENT] - Re: Case matter
     ⚠️ Content not displayed (confidential)
     
  2. [OPPOSING COUNSEL] - Document request
     ⚠️ Content not displayed (confidential)
     
  3. [COURT] - Filing reminder
     ⚠️ Content not displayed (confidential)

🟡 FOLLOW-UP (2)
  • [VENDOR] - Invoice #1234
  • [BAR ASSOCIATION] - CLE reminder
─────────────────────────────────
5 new threads | Review in secure client
```

**With PII-Stripped Summary (Optional):**
```
📧 EMAILS NEEDING ATTENTION (Work - Summary)
─────────────────────────────────
🔴 URGENT (2)
  1. [Client A] - Meeting request regarding ongoing matter
     📝 Summary: Client requests meeting to discuss case status.
     🔒 PII redacted: names, case numbers, dates
     
  2. [Opposing Counsel] - Document production
     📝 Summary: Request for documents related to [redacted].
     🔒 PII redacted: case details, client names
─────────────────────────────────
```

**Features:**
- Priority inbox summary
- Unread count by category
- AI-generated reply drafts (personal accounts only)
- **Legal email privacy: sender + subject only**
- **Optional PII stripping for summaries**
- Quick-action suggestions
- Sender priority learning

**Configuration:**
```yaml
email:
  accounts:
    - name: "personal"
      email: "user@gmail.com"
      mode: "full"  # Full access with drafts
      
    - name: "work"
      email: "user@lawfirm.com"
      mode: "privacy"  # sender + subject only
      
  # Privacy settings
  privacy:
    legalAccounts:
      - "work"
    defaultMode: "privacy"  # privacy, summary, or full
    summaryMode: "pii-stripped"  # When mode is "summary"
    draftGeneration: false  # Disable for legal accounts
    
  maxItems: 10
  draftMaxLength: 150
  prioritySenders:
    - "sarah@client.com"
    - "clerk@court.gov"
  skipLabels:
    - "newsletters"
    - "promotions"
```

---

#### 4. News Module
**Priority: P1 (High)**

**Inputs:**
- **Memeorandum** (https://www.memeorandum.com/) - Political news aggregator
- **Techmeme** (https://www.techmeme.com/) - Tech news aggregator
- **Crooked Media** - Progressive political content
- Web search via `web_search` tool (Gemini) or Ollama API
- User interests profile

**Outputs:**
```
🌍 NEWS BRIEFING
─────────────────────────────────
POLITICS (via Memeorandum)
  • Senate passes AI regulation framework
    [Reuters] - Major implications for tech sector
  • Democrats tap Spanberger and Padilla for SOTU response
    [NPR] - Virginia Gov. Abigail Spanberger to deliver Democratic response

TECH / AI (via Techmeme)
  • OpenAI announces GPT-5 preview
    [The Verge] - 10x reasoning improvements
  • Anthropic releases Claude 4 with agentic capabilities
    [Anthropic Blog] - Direct competitor to GPT-5
  • Airtable launches Superagent research product
    [Techmeme] - Deep analysis for enterprise

LEGAL TECH (via web search)
  • Clio raises $900M Series F
    [TechCrunch] - Legal tech consolidation continues
─────────────────────────────────
3 categories | 5 stories | 2 min read
```

**News Sources:**

| Source | Type | Focus | Method |
|--------|------|-------|--------|
| Memeorandum | Aggregator | Politics | Web fetch/scrape |
| Techmeme | Aggregator | Tech/AI | Web fetch/scrape |
| Crooked Media | Publisher | Progressive politics | Web fetch/RSS |
| Web Search | General | All topics | Gemini/Ollama API |

**Ollama Web Search Integration:**
```bash
# Ollama web search API
POST https://ollama.com/api/web_search
Authorization: Bearer $OLLAMA_API_KEY
{
  "query": "legal tech news today",
  "max_results": 5
}

# Returns: title, url, content for each result
```

**Features:**
- Categorized by interest areas
- Headlines + 1-sentence summaries
- Links to full articles
- Sentiment indicators (optional)
- User interest learning
- Crooked Media for progressive political coverage

**Configuration:**
```yaml
news:
  sources:
    # Political news (aggregators)
    - name: "Memeorandum"
      url: "https://www.memeorandum.com/"
      category: "Politics"
      method: "scrape"
      maxItems: 5
      dedupe: true  # Skip stories from yesterday
      
    # Tech news (aggregator)
    - name: "Techmeme"
      url: "https://www.techmeme.com/"
      category: "Tech / AI"
      method: "scrape"
      maxItems: 5
      dedupe: true
      
    # Legal news (publishers)
    - name: "Above the Law"
      url: "https://abovethelaw.com/"
      category: "Legal"
      method: "rss"
      maxItems: 5
      dedupe: true
      
    - name: "Lawyers Guns & Money"
      url: "https://lawyersgunsmoneyblog.com/"
      category: "Legal"
      method: "scrape"
      maxItems: 5
      dedupe: true
      
    - name: "SCOTUSblog"
      url: "https://www.scotusblog.com/"
      category: "Legal"
      method: "rss"
      maxItems: 5
      dedupe: true
      
    - name: "Slate"
      url: "https://slate.com/"
      category: "Legal"
      method: "scrape"
      maxItems: 5
      dedupe: true
      
    - name: "Strict Scrutiny"
      url: "https://strictscrutiny.libsyn.com/"
      category: "Legal"
      method: "rss"
      maxItems: 5
      dedupe: true
      
  # Search provider
  searchProvider: "gemini"
  
  # Categories
  categories:
    - name: "Politics"
      maxItems: 5
    - name: "Tech / AI"
      maxItems: 5
    - name: "Legal"
      maxItems: 5
      
  # Duplicate detection
  deduplication:
    enabled: true
    lookback: "1d"  # Skip stories from yesterday
    method: "hash"  # Hash-based deduplication
```

---

#### 5. GitHub Module
**Priority: P1 (High)**

**Inputs:**
- GitHub API (via `gh` CLI or web search)
- User's starred repos
- Trending repositories
- Topic preferences

**Outputs:**
```
🔧 GITHUB DISCOVERIES
─────────────────────────────────
⭐ TRENDING (Your Interests)
  • anthropics/claude-code
    CLI for Claude with agentic capabilities
    ⭐ 12.5k | 📈 +500 today
    
  • openai/openai-agents-sdk
    Official SDK for building AI agents
    ⭐ 8.2k | 📈 +300 today

📂 YOUR REPOS
  • openclaw/openclaw - 3 new issues
  • rjwhite/law-firm-stack - 1 PR ready

💡 SIMILAR TO YOUR INTERESTS
  • continuedev/continue - AI code assistant
    Similar to: copilot, cursor
─────────────────────────────────
5 repos | 2 personal updates
```

**Features:**
- Trending in user's interest areas
- Personal repo notifications
- Similar project recommendations
- Quick stats (stars, activity)

**Configuration:**
```yaml
github:
  trending: true
  trendingTopics:
    - "ai-agents"
    - "cli-tools"
    - "legal-tech"
  personalRepos: true
  maxItems: 5
```

---

#### 6. System Status Module
**Priority: P1 (High)**

**Inputs:**
- `openclaw gateway status`
- `nodes status`
- Paired device status
- Service health checks

**Outputs:**
```
🖥️ SYSTEM STATUS
─────────────────────────────────
✅ Gateway: Running (v2026.2.24)
✅ Discord: Connected
✅ Nodes:
   • t0wer0fd00m: Online
   • temp-d00m: Online
   • janus-node: Offline ⚠️

⚠️ ALERTS
  • janus-node disconnected (2 days)
  • rclone token expired (sh0terb-drive)
─────────────────────────────────
4/5 healthy | 2 alerts
```

**Features:**
- Gateway and node health
- Service connectivity status
- Active alerts
- Quick-action links for issues

**Configuration:**
```yaml
system:
  checkNodes: true
  checkGateway: true
  checkServices:
    - "discord"
    - "tailscale"
  showAlerts: true
```

---

#### 7. Project Status Module
**Priority: P2 (Medium)**

**Inputs:**
- Project files in `tasks/`
- Git status of project directories
- Recent activity logs

**Outputs:**
```
📊 ACTIVE PROJECTS
─────────────────────────────────
🟢 OpenClaw Dashboard (Janus)
   Status: Phase 3 Complete (85%)
   Last update: 2 days ago
   Next: Phase 4 - API integration

🟡 Legal Practice Automation
   Status: Planning
   Last update: 1 week ago
   
🔵 Personal Website Redesign
   Status: Backlog
─────────────────────────────────
3 active | 1 needs attention
```

**Features:**
- Quick project status overview
- Progress indicators
- Stale project detection
- Suggested next steps

**Configuration:**
```yaml
projects:
  maxProjects: 5
  staleThreshold: "7d"
  showGitStatus: true
```

---

## Non-Functional Requirements

### Performance
- Briefing generation: <10 seconds
- Total display time: <2 minutes to consume
- Parallel module execution for speed

### Reliability
- Graceful degradation if a module fails
- Cached data for offline resilience
- Retry logic for API calls

### Security
- No sensitive data exposed in logs
- Email drafts marked as confidential
- PII redaction for legal matters

### Accessibility
- Clear, scannable format
- Emoji indicators for quick recognition
- Configurable verbosity levels

---

## Configuration Schema

```yaml
# start-my-day-config.yaml
skill:
  name: "start-my-day"
  triggers:
    - "start my day"
    - "let's get started"
    - "good morning"
    - "morning briefing"
    - "start the day"

modules:
  calendar:
    enabled: true
    priority: 1
    # ... (see module configs above)
    
  tasks:
    enabled: true
    priority: 2
    
  email:
    enabled: true
    priority: 3
    
  news:
    enabled: true
    priority: 4
    
  github:
    enabled: true
    priority: 5
    
  system:
    enabled: true
    priority: 6
    
  projects:
    enabled: true
    priority: 7

output:
  format: "markdown"  # markdown, json, speech
  verbosity: "normal"  # minimal, normal, detailed
  maxLength: 2000  # characters

scheduling:
  autoTrigger:
    enabled: false  # Auto-trigger at specific time
    time: "08:00"
    timezone: "America/New_York"
```

---

## User Interface

### Discord Format
```
🌅 GOOD MORNING, RJ
═══════════════════════════════════════
📅 TODAY'S AGENDA
─────────────────────────────────
[Calendar content]

📋 TASKS & PROJECTS
─────────────────────────────────
[Tasks content]

📧 EMAILS NEEDING ATTENTION
─────────────────────────────────
[Email content]

🌍 NEWS BRIEFING
─────────────────────────────────
[News content]

🔧 GITHUB DISCOVERIES
─────────────────────────────────
[GitHub content]

🖥️ SYSTEM STATUS
─────────────────────────────────
[System content]

═══════════════════════════════════════
Generated in 8.2s | 🔧 Customize with "briefing settings"
```

### Voice Format (Optional Future)
For morning voice briefing via TTS:
- Condensed version
- Prioritized items only
- Natural language transitions

---

## Implementation Approach

**All modules developed in parallel** - not phased. Each module is independent and can be built concurrently.

### Parallel Development

| Module | Owner | Dependencies |
|--------|-------|--------------|
| Calendar | Any | gog skill |
| Tasks | Any | gog skill, tasks/ files |
| Email | Any | gog skill |
| News | Any | web_search, web_fetch |
| GitHub | Any | gh CLI |
| System | Any | nodes tool |
| Projects | Any | tasks/ files |

**Timeline:**
- All modules: Week 1-2
- Integration testing: Day 1-2 of Week 2
- Polish & deployment: End of Week 2

### Module Specifications

**Calendar Module:**
- [ ] gog calendar integration
- [ ] Event formatting with times
- [ ] Travel time warnings
- [ ] Video call link extraction

**Tasks Module:**
- [ ] Read from tasks/tasks.md
- [ ] Read from tasks/projects.md
- [ ] Google Tasks API via gog
- [ ] Overdue highlighting
- [ ] Focus suggestion

**Email Module:**
- [ ] gog email integration
- [ ] Priority inbox parsing
- [ ] Sender + subject display (legal)
- [ ] On-demand PII stripping
- [ ] Draft generation (personal only)

**News Module:**
- [ ] Memeorandum scraper
- [ ] Techmeme scraper
- [ ] Legal sources scraper (5 sites)
- [ ] Duplicate detection (yesterday's stories)
- [ ] Top 5 cited stories per category

**GitHub Module:**
- [ ] gh CLI integration
- [ ] Trending repos by topic
- [ ] Personal repo notifications
- [ ] Similar project suggestions

**System Module:**
- [ ] Gateway status check
- [ ] Node status check
- [ ] Service health check
- [ ] Alert aggregation

**Projects Module:**
- [ ] Read from tasks/projects.md
- [ ] Progress calculation
- [ ] Stale project detection
- [ ] Next steps suggestion

---

## Decisions Made

1. **Google Keep:** ✅ Not needed - using Google Tasks via `gog` skill
2. **Email Privacy:** ✅ Sender + subject by default; on-demand PII-stripped summaries available
3. **News Frequency:** ✅ Top 5 cited stories per category; skip yesterday's stories
4. **Implementation:** ✅ All modules in parallel
5. **Web Search:** ✅ Gemini only (no Ollama needed)

## Open Questions

None - all questions answered. Ready for implementation planning.

---

## Dependencies

### Existing Skills/Tools
- `gog` - Google Workspace (Calendar, Gmail, Tasks)
- `gh` - GitHub CLI
- `web_search` - Gemini-powered web search
- `nodes` - System health
- OpenClaw tools - Task management

### Web Search Providers

| Provider | Type | API | Use Case |
|----------|------|-----|----------|
| **Gemini** | AI Search | `web_search` tool | Primary for all searches |

**Gemini Web Search:**
- Already integrated via `web_search` tool
- Free tier available with limits
- Used for: news search, legal tech topics, fallback

### External APIs
- Google Calendar API (via gog)
- Gmail API (via gog)
- Google Tasks API (via gog)
- GitHub API
- Ollama Web Search API (optional)
- News aggregators (Memeorandum, Techmeme - free scraping)

### News Sources

| Source | Type | Access Method | Category | Stories |
|--------|------|---------------|----------|---------|
| Memeorandum | Aggregator | Web fetch/scrape | Politics | Top 5 cited |
| Techmeme | Aggregator | Web fetch/scrape | Tech/AI | Top 5 cited |
| Above the Law | Publisher | Web fetch/RSS | Legal | 5 stories |
| Lawyers Guns & Money | Publisher | Web fetch/RSS | Legal | 5 stories |
| SCOTUSblog | Publisher | Web fetch/RSS | Legal | 5 stories |
| Slate | Publisher | Web fetch/RSS | Legal | 5 stories |
| Strict Scrutiny | Publisher | Web fetch/RSS | Legal | 5 stories |
| Web Search | General | Gemini API | All topics | Fallback |

**Duplicate Handling:**
- Cross-reference with yesterday's story list
- Skip stories that appeared in previous day's briefing
- Track story hashes/IDs to avoid repetition

### Task Management Integration

**Google Tasks Integration:**

| Option | Type | Recommendation |
|--------|------|----------------|
| **gog skill** | CLI | ✅ Use this - already integrated |
| **Tasks.org** | Android | ✅ Best for mobile entry |

**Recommendation:**
1. Use **Tasks.org** on Android (open source, syncs with Google Tasks)
2. Geoffrey reads from Google Tasks via `gog` skill
3. Tasks entered on mobile sync to cloud, accessible by Geoffrey

**Alternative (Self-Hosted):**
- **Vikunja** - REST API, full control
- **Taskwarrior + Inthe.AM** - CLI-based, cloud sync

**Note:** Google Keep has no official API and is not suitable for automation. Using Google Tasks via `gog` skill is the recommended approach.

### Configuration
- New config file: `start-my-day-config.yaml`
- Integration with existing MEMORY.md and tasks/

---

## Appendix A: Sample Output

<details>
<summary>Full Morning Briefing Example</summary>

```
🌅 GOOD MORNING, RJ
═══════════════════════════════════════
Wednesday, February 25, 2026 | 6:30 AM ET

📅 TODAY'S AGENDA
─────────────────────────────────
09:00 - 10:30  🔴 Deposition: Johnson v. Smith
              Prep notes: /legal/cases/2026-0147
12:00 - 13:00  Lunch with Sarah Chen
15:00 - 16:00  🔵 Tech Team Standup
17:00 - 18:00  🔴 Client Call: Contract Review
─────────────────────────────────
4 events | Next event in 2h 30m

📋 TASKS & PROJECTS
─────────────────────────────────
🔴 CRITICAL
  • TASK-012: File motion for extension (Due: TODAY 5PM)
  • TASK-008: Respond to opposing counsel (Overdue: 1 day)

🟡 HIGH PRIORITY
  • TASK-015: Review merger agreement draft
  • PRJ-003: Janus Dashboard (Phase 4 in progress)
  • TASK-020: Update client retainer agreements

📌 FOCUS TODAY
  Suggested: Clear TASK-012 and TASK-008 before 2PM
─────────────────────────────────
2 overdue | 5 due this week

📧 EMAILS NEEDING ATTENTION
─────────────────────────────────
🔴 URGENT (2)
  1. Sarah Chen - "Re: Contract timeline"
     📝 Draft: "Hi Sarah, I've reviewed the timeline and..."
     
  2. Court Clerk - "Filing reminder: Johnson v. Smith"
     📝 Draft: "Thank you for the reminder. The filing is..."

🟡 FOLLOW-UP (3)
  • Mike Rodriguez - Meeting reschedule request
  • Legal AI Newsletter (skippable)
  • Invoice from Westlaw
─────────────────────────────────
5 threads | 2 drafts ready

🌍 NEWS BRIEFING
─────────────────────────────────
POLITICS
  • Senate passes AI regulation framework with bipartisan support
    Implications for legal AI tools in discovery

TECH / AI
  • OpenAI announces GPT-5 with enhanced reasoning
    Major improvements in legal document analysis
  • Anthropic releases Claude 4 with agentic capabilities
    Built-in tool use for research tasks

LEGAL TECH
  • Clio raises $900M Series F, valuation at $3B
    Legal tech consolidation accelerating
─────────────────────────────────
3 categories | 5 stories

🔧 GITHUB DISCOVERIES
─────────────────────────────────
⭐ TRENDING (Your Interests)
  • anthropics/claude-code
    Official CLI for Claude with agentic capabilities
    ⭐ 12.5k | 📈 +500 today
    
  • openai/openai-agents-sdk
    Build AI agents with OpenAI models
    ⭐ 8.2k | 📈 +300 today

📂 YOUR REPOS
  • openclaw/openclaw - 3 new issues, 2 PRs ready
─────────────────────────────────
5 repos | 2 personal updates

🖥️ SYSTEM STATUS
─────────────────────────────────
✅ Gateway: Running (v2026.2.24)
✅ Discord: Connected
✅ Nodes:
   • t0wer0fd00m: Online
   • temp-d00m: Online
   • janus-node: Offline ⚠️

⚠️ ALERTS
  • janus-node disconnected (2 days)
  • rclone token expired (sh0terb-drive)
─────────────────────────────────
4/5 healthy | 2 alerts

═══════════════════════════════════════
Generated in 8.2s | 🦝
🔧 Customize: "briefing settings" | 📝 Feedback: "briefing feedback"
```

</details>

---

## Appendix B: Configuration Example

<details>
<summary>User Configuration File</summary>

```yaml
# ~/.openclaw/workspace/start-my-day-config.yaml

# Trigger phrases (customizable)
triggers:
  - "start my day"
  - "let's get started"
  - "good morning geoffrey"
  - "morning briefing"

# Module configuration
modules:
  calendar:
    enabled: true
    calendars:
      - "primary"  # Work calendar
      - "personal" # Personal calendar
    showTravelTime: true
    warningThreshold: "30m"
    
  tasks:
    enabled: true
    showOverdue: true
    showProjects: true
    maxItems: 10
    
  email:
    enabled: true
    maxItems: 5
    generateDrafts: true
    prioritySenders:
      - "sarah@client.com"
      - "clerk@court.gov"
      - "partner@lawfirm.com"
    skipLabels:
      - "newsletters"
      - "promotions"
      - "social"
      
  news:
    enabled: true
    categories:
      - name: "Politics"
        maxItems: 3
      - name: "Tech / AI"
        maxItems: 5
      - name: "Legal Tech"
        maxItems: 2
    skipOlderThan: "24h"
    
  github:
    enabled: true
    trendingTopics:
      - "ai-agents"
      - "cli-tools"
      - "legal-tech"
    showPersonalRepos: true
    maxItems: 5
    
  system:
    enabled: true
    checkNodes: true
    checkServices: true
    
  projects:
    enabled: true
    maxProjects: 5
    staleThreshold: "7d"

# Output preferences
output:
  verbosity: "normal"  # minimal, normal, detailed
  timezone: "America/New_York"
  
# Time-based settings
timing:
  defaultTime: "06:30"  # Suggested briefing time
  eveningBriefing: false  # Enable "end my day" variant
```

</details>

---

**Document Status:** Draft - Ready for Review
**Next Step:** User review and feedback
**Target Implementation:** Q1 2026

---

*🦝 Geoffrey - Executive Assistant AI*