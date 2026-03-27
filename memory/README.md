# Memory Workspace

This is the central memory workspace for the OpenClaw agent system. It contains organized records of conversations, projects, system state, and documentation.

## Directory Structure

### `/archived-sessions/`
**Purpose:** Archived session records and audit trails
- Contains completed session audits and metadata
- `task-subagent-audit-*.md`: Audit trails of subagent tasks
- `tech-agent-*/`: Session metadata for tech agent sessions

### `/daily/`
**Purpose:** Daily conversation logs and heartbeat records
- Organized by year and month (`YYYY/MM/`)
- `YYYY-MM-DD.md`: Daily conversation summaries
- `heartbeat-log.md`: System heartbeat and health monitoring log

### `/dashboard/`
**Purpose:** Dashboard state and implementation
- `dashboard-state.json`: Current dashboard configuration and state
- `dashboard-state-implementation.md`: Implementation details for the dashboard

### `/discord/`
**Purpose:** Discord channel conversation logs
Organized by channel/topic:
- `ge0ffrey-*.md`: Personal conversation logs
- `legal-cases-*.md`: Legal case discussions
- `legal-drafting-*.md`: Legal document drafting sessions
- `legal-general-*.md`: General legal discussions
- `tech-dev-*.md`: Technical development discussions
- `tech-general-*.md`: General technical discussions
- `bot-commands-*.md`: Bot command usage logs
- `bot-status-*.md`: Bot status and health logs
- `exec-personal-*.md`: Personal execution logs
- `retention-config.json`: Message retention configuration
- `retention-log.json`: Message retention operation logs

### `/openclaw-docs/`
**Purpose:** OpenClaw platform documentation
- `agent.md`: Agent system documentation
- `cli.md`: Command-line interface documentation
- `gateway.md`: Gateway system documentation
- `skills.md`: Skills and capabilities documentation
- `subagents.md`: Subagent system documentation
- `multi-agent.md`: Multi-agent coordination documentation
- `concepts/context-engine.md`: Context engine concepts
- `key-docs/`: Key documentation files
  - `node-install.md`: Node installation guide
  - `token-use.md`: Token usage guide
- `platforms/mac/remote.md`: macOS remote access documentation
- `reference/secretref-credential-surface.md`: Credential reference
- `tools/`: Tool-specific documentation
  - `capability-cookbook.md`: Capability implementation guide
  - `pdf.md`: PDF handling documentation

### `/projects/`
**Purpose:** Project documentation and implementation plans
- `lobsterBoard-implementation.md`: LobsterBoard project implementation details

### `/task-checkpoints/`
**Purpose:** Task checkpoint and recovery data
- `README.md`: Task checkpoint system documentation

### `/topics/`
**Purpose:** Topic-specific documentation and patterns
- `focus-patterns.md`: Focus session patterns and best practices
- `identity-extended.md`: Extended identity management documentation
- `routing-rules.md`: Message routing rules and configuration

### `/tracking/`
**Purpose:** System tracking and monitoring data (JSON)
- `agent-capabilities.json`: Agent capability registry
- `agent-comms.json`: Agent communication logs
- `agent-status.json`: Agent status tracking
- `cost-tracking.json`: Cost tracking and usage metrics
- `failure-log.json`: Failure and error logs
- `focus-session-log.json`: Focus session tracking
- `heartbeat-state.json`: System heartbeat state
- `routing-corrections.json`: Routing correction history

## Root Files

- `openclaw-docs-index.md`: Index of OpenClaw documentation

## Usage Notes

- **Daily logs** are automatically organized by date
- **Discord logs** are organized by channel and date for easy retrieval
- **Tracking files** are in JSON format for programmatic access
- **Documentation** is maintained in Markdown format
- **Archived sessions** preserve historical data while keeping the active workspace clean

## Maintenance

- Regular cleanup of old logs based on retention policies
- Periodic archiving of completed sessions
- Consistent naming conventions for new files
- Backup of critical tracking data