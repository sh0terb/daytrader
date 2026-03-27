# Media Agent Skill

A skill for managing media downloads, file organization, and Plex integration.

## Activation

This skill activates when:
1. Messages are received in the #media channel
2. Messages start with `!` followed by a media-related command

## Activation Pattern

```
channel: media
pattern: ^!(status|search|download|add|cancel|pause|resume|space|torrents|mhelp)
```

## Command Handler

When a matching message is received, invoke:

```python
import sys
sys.path.insert(0, '/home/sh0ter/.openclaw/workspace/skills/media-agent')
from commands import process_command

response = process_command(message)
if response:
    # Send response back to the same channel
    send_message(channel, response)
```

## Commands

| Command | Description | Example |
|---------|-------------|---------|
| `!status` | Show active downloads | `!status` |
| `!search <query>` | Search for torrents | `!search matrix 4k` |
| `!download <id>` | Download from results | `!download 1` |
| `!add <url>` | Download from URL/magnet | `!add magnet:?xt=...` |
| `!cancel <id>` | Cancel download | `!cancel 1` |
| `!pause <id>` | Pause download | `!pause 1` |
| `!resume <id>` | Resume download | `!resume 1` |
| `!space` | Show disk space | `!space` |
| `!torrents` | Show all torrents | `!torrents` |
| `!mhelp` | Show help | `!mhelp` |

## File Naming Convention

| Media Type | Format |
|------------|--------|
| Movies | `{Title} ({Resolution}).{Audio}.{Year}.{ext}` |
| TV Shows | `{Show} - S{SS}E{EE} - {Episode} ({Resolution}).{Audio}.{Year}.{ext}` |

Examples:
- `Inception (4K).DTS-HD MA.2010.mkv`
- `Breaking Bad - S01E01 - Pilot (1080p).DTS.2008.mkv`

## File Structure

```
skills/media-agent/
├── __init__.py           # Main Media Agent module
├── commands.py           # Discord command handler
├── config.yaml           # Configuration
├── organize_existing.py  # One-time organization script
├── README.md             # Documentation
└── lib/
    ├── qbittorrent.py    # qBittorrent API client
    ├── organizer.py       # File renaming logic
    ├── media_mover.py     # Post-download processing
    ├── poster_generator.py # Poster/thumbnail generation
    ├── plex.py            # Plex integration
    └── scheduled_reports.py # Daily reports
```

## Configuration

See `config.yaml` for all settings:
- qBittorrent connection
- Plex token and settings
- Storage paths
- Category mappings

## One-Time Organization

Run the organization script to organize existing files:

```bash
cd /home/sh0ter/.openclaw/workspace/skills/media-agent
python3 organize_existing.py --dry-run  # Preview
python3 organize_existing.py            # Execute
```

## Scheduled Reports

Daily reports run at 9:00 AM via cron or scheduled task:
- Download status (active, completed, stalled)
- Disk space alerts
- Sent to #media channel

## Integration Notes

To integrate with OpenClaw:
1. Import `commands.py` from this skill
2. Call `process_command(message)` when a matching message is received
3. Send the returned response to the same channel

## Requirements

- Python 3.8+
- qBittorrent with WebUI enabled
- Plex Media Server (optional)
- ffprobe/ffmpeg (optional, for poster generation)
- TMDB_API_KEY environment variable (optional, for poster artwork)