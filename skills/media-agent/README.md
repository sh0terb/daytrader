# Media Agent

A skill for managing media downloads, file organization, and Plex integration.

## Quick Start

### Commands

| Command | Description | Example |
|---------|-------------|---------|
| `!status` | Show active downloads with ETAs | `!status` |
| `!search <query>` | Search for torrents | `!search matrix 4k` |
| `!download <id>` | Download from search results | `!download 1` |
| `!add <url>` | Download from magnet/URL | `!add magnet:?xt=...` |
| `!cancel <id>` | Cancel download | `!cancel 1` |
| `!pause <id>` | Pause download | `!pause 1` |
| `!resume <id>` | Resume download | `!resume 1` |
| `!space` | Show disk space | `!space` |
| `!torrents` | Show all torrents | `!torrents` |
| `!mhelp` | Show help | `!mhelp` |

### Configuration

Configuration is stored in `config.yaml`:

```yaml
qbittorrent:
  host: localhost
  port: 8090

plex:
  host: localhost
  port: 32400
  token: YOUR_PLEX_TOKEN

storage:
  downloads: /home/sh0ter/downloads
  media:
    - path: /media/usb2/media
      categories: [Movies, TV Shows, Anime, Music, Adult]
      priority: 1

categories:
  Movies: /media/usb2/media/Movies
  TV Shows: /media/usb2/media/TV Shows
  Anime: /media/usb2/media/Anime
  Music: /media/usb2/media/Music
```

## Features

### Download Management
- Search torrents using qBittorrent's built-in search
- Monitor download progress with ETAs
- Automatic category routing
- Disk space awareness

### File Organization
- Automatic file renaming according to naming conventions
- Category-based folder routing
- Poster/thumbnail generation

### Plex Integration
- Trigger library scans after file moves
- Poster artwork from TMDB
- Frame extraction for missing posters

### Naming Conventions

**Movies:**
```
{Title} ({Resolution}).{Audio}.{Year}.{ext}
Example: Inception (4K).DTS-HD MA.2010.mkv
```

**TV Shows:**
```
{Show} - S{SS}E{EE} - {Episode} ({Resolution}).{Audio}.{Year}.{ext}
Example: Breaking Bad - S01E01 - Pilot (1080p).DTS.2008.mkv
```

## One-Time Organization

To organize existing files in your downloads folder:

```bash
cd /home/sh0ter/.openclaw/workspace/skills/media-agent
python3 organize_existing.py --dry-run  # Preview changes
python3 organize_existing.py            # Actually organize
```

## File Structure

```
skills/media-agent/
├── __init__.py           # Main module
├── commands.py           # Command handler
├── config.yaml           # Configuration
├── organize_existing.py  # One-time organization
└── lib/
    ├── qbittorrent.py    # qBittorrent API
    ├── organizer.py      # File renaming
    ├── media_mover.py    # Post-download processing
    ├── poster_generator.py # Poster generation
    └── plex.py          # Plex integration
```

## Requirements

- Python 3.8+
- qBittorrent (with WebUI enabled)
- Plex Media Server (optional)
- ffprobe/ffmpeg (for poster generation, optional)
- TMDB API key (for poster artwork, optional)

## Environment Variables

- `TMDB_API_KEY` - TMDB API key for poster artwork lookup

## Integration

The Media Agent integrates with OpenClaw's skill system. Commands starting with `!` in the #media channel are routed to the media agent command handler.

## Troubleshooting

### qBittorrent Connection Failed
- Ensure qBittorrent WebUI is enabled on port 8090
- Check that localhost auth bypass is enabled for API access

### No Search Results
- Verify qBittorrent search plugins are enabled
- Check qBittorrent logs for errors

### Files Not Moving
- Check disk space on destination drives
- Verify category folders exist
- Ensure permissions on media directories

## License

MIT License