# Media Agent - Product Requirements Document (PRD)

**Version:** 1.0  
**Date:** 2026-03-02  
**Author:** Geoffrey (Executive Assistant AI)  
**Status:** Draft

---

## 1. Executive Summary

The Media Agent is an automated media management system that organizes, declutters, and manages a media collection for Plex. It integrates with qBittorrent for download management, provides intelligent file organization, and offers interactive Discord-based control for torrent searching and download initiation.

---

## 2. Problem Statement

- Media files have inconsistent naming conventions making them difficult to identify
- Downloaded files need manual organization into appropriate media folders
- No automated reporting on download progress/ETAs
- Manual torrent searching and download initiation is time-consuming
- Plex thumbnails sometimes missing or incorrect

---

## 3. Goals & Objectives

### Primary Goals
1. **Organization:** Rename and organize media files into a consistent, legible format
2. **Automation:** Automatically move completed downloads to appropriate media folders
3. **Visibility:** Provide real-time download progress and ETA reporting
4. **Interaction:** Enable torrent search and download initiation via Discord

### Success Metrics
- 100% of media files follow consistent naming convention
- 0 manual intervention required for file organization
- Download ETAs reported within 5% accuracy
- User can initiate downloads within 3 Discord messages

---

## 4. System Architecture

### 4.1 Components

```
┌─────────────────────────────────────────────────────────────┐
│                     MEDIA AGENT                              │
├─────────────────────────────────────────────────────────────┤
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐       │
│  │   qBittorrent │  │    File      │  │   Discord    │       │
│  │   API Client  │  │   Organizer  │  │   Interface  │       │
│  └──────────────┘  └──────────────┘  └──────────────┘       │
│         │                  │                  │              │
│         ▼                  ▼                  ▼              │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐       │
│  │   Download   │  │   Media      │  │   Thumbnail  │       │
│  │   Monitor    │  │   Mover      │  │   Generator  │       │
│  └──────────────┘  └──────────────┘  └──────────────┘       │
└─────────────────────────────────────────────────────────────┘
         │                  │                  │
         ▼                  ▼                  ▼
┌──────────────┐  ┌──────────────┐  ┌──────────────┐
│  qBittorrent │  │   /media/    │  │    Plex      │
│  (Docker)    │  │   storage    │  │  (Docker)    │
└──────────────┘  └──────────────┘  ���──────────────┘
```

### 4.2 Integrations

| Component | Integration Method | Details |
|-----------|-------------------|---------|
| qBittorrent | REST API | Port 8090, WebUI API v2 |
| Plex | REST API | Port 32400, for library scans |
| Discord | Bot API | Via OpenClaw messaging |
| File System | Direct Access | /media/usb1, /media/usb2, ~/downloads |

---

## 5. Functional Requirements

### 5.1 File Organization (Initial Task)

#### 5.1.1 File Renaming

**Naming Convention:**

| Media Type | Format | Example |
|------------|--------|---------|
| Movies | `{Title} ({Resolution}).{Audio}.{Year}.{ext}` | `Inception (4K).DTS-HD MA.2010.mkv` |
| TV Episodes | `{Show} - {Episode} ({Resolution}).{Audio}.{Year}.{ext}` | `Breaking Bad - Pilot (1080p).DD5.1.2008.mkv` |

**Resolution Detection:**
- Parse filename for: 4K, 2160p, 1080p, 720p, 480p, SD
- Fallback to media analysis if not in filename

**Audio Detection:**
- Parse filename for: DTS-HD MA, DTS, TrueHD, Atmos, DD5.1, AAC, etc.
- Fallback to media analysis using ffprobe

**Metadata Sources:**
- Parse existing filename for year
- Optional: Query TMDB/TVDB for accurate metadata

#### 5.1.2 Thumbnail Generation

**For Plex:**
- Generate poster thumbnails for media without them
- Use FFmpeg to extract frame at 10% into video
- Create 300x450px thumbnail
- Store in `.plex` folder alongside media or upload via Plex API

### 5.2 Download Management

#### 5.2.1 Download Monitoring

**Status Tracking:**
- Poll qBittorrent API every 5 minutes for torrent status
- Track: progress, ETA, download speed, seed ratio
- Store state for historical reporting

**ETA Reporting:**
- Calculate weighted average ETA based on recent speeds
- Report uncertainties for slow/unstable downloads
- Alert when ETA > 24 hours or download stalled

#### 5.2.2 Category-Based Organization

**qBittorrent Categories:**
| Category | Destination | Notes |
|----------|-------------|-------|
| Movies | `/media/usb2/media/Movies/` | Primary movie storage |
| TV | `/media/usb2/media/TV Shows/` | TV episodes |
| Anime | `/media/usb2/media/Anime/` | Anime content |
| Music | `/media/usb2/media/Music/` | Music albums |
| Adult | `/media/usb2/media/Adult/` | Adult content |

**Space-Aware Routing:**
- Check available space on target drive before moving
- Prefer usb2 (9.1TB free) over usb1 (971GB free)
- Alert if less than 100GB free space

#### 5.2.3 Post-Download Processing

**Workflow:**
1. Detect completed download (100% + seeding threshold)
2. Wait 5 minutes for file handles to release
3. Rename files according to convention
4. Copy to appropriate category folder
5. Verify file integrity (compare sizes)
6. Generate thumbnail if needed
7. Trigger Plex library scan
8. Report completion to Discord
9. Optionally: Remove from qBittorrent after verified

### 5.3 Torrent Search & Download

#### 5.3.1 Search Interface

**Discord Commands:**
```
!search <query> [category]  - Search for torrents
!download <id>              - Download selected result
!status                     - Show all active downloads
!cancel <id>                - Cancel a download
```

**Search Results Format:**
```
🔍 Search Results for "Inception 4K":

1. Inception.2010.4K.UHD.BluRay.2160p.DTS-HD.MA
   📁 Size: 45.2 GB | 🌱 Seeds: 152 | 📊 Category: Movies
   
2. Inception.2010.1080p.BluRay.DTS
   📁 Size: 12.8 GB | 🌱 Seeds: 342 | 📊 Category: Movies

Reply with !download <number> to start download
```

#### 5.3.2 Download Initiation

**Process:**
1. User searches via Discord
2. Agent presents top 5 results with metadata
3. User selects desired result
4. Agent confirms category and destination
5. Agent adds torrent to qBittorrent
6. Agent confirms download started with ETA

**Category Detection:**
- Auto-detect from search category if provided
- Prompt user if category ambiguous
- Default to "Movies" if unconfirmed

### 5.4 Reporting & Notifications

#### 5.4.1 Scheduled Reports

**Daily Summary (9:00 AM):**
- Downloads completed in last 24h
- Current active downloads with ETAs
- Disk space status
- Failed/stalled downloads requiring attention

**Real-time Notifications:**
- Download completed: File moved and organized
- Download stalled: No progress for 1+ hour
- Low disk space: < 100GB on any media drive
- Error conditions: File conflicts, permission issues

#### 5.4.2 On-Demand Status

**Discord Command:**
```
!status

📊 Download Status (3 active):

1. Inception.2010.4K.UHD
   ⏳ Progress: 67% | 📶 Speed: 25 MB/s | ⏱️ ETA: 2h 15m
   
2. Breaking.Bad.S05E16
   ⏳ Progress: 23% | 📶 Speed: 8 MB/s | ⏱️ ETA: 5h 42m
   
3. Some.Large.File.mkv
   ⚠️ STALLED - 0% for 3 hours

💾 Disk Space: usb1: 971GB free | usb2: 9.1TB free
```

---

## 6. Technical Specifications

### 6.1 qBittorrent API Integration

**Base URL:** `http://localhost:8090/api/v2/`

**Key Endpoints:**
| Endpoint | Method | Purpose |
|----------|--------|---------|
| `/auth/login` | POST | Authenticate session |
| `/torrents/info` | GET | List all torrents with status |
| `/torrents/files` | GET | Get files in a torrent |
| `/search/start` | POST | Start search job |
| `/search/results` | GET | Get search results |
| `/torrents/add` | POST | Add new torrent |
| `/torrents/delete` | POST | Remove torrent |
| `/torrents/rename` | POST | Rename torrent |

**Authentication:**
- Session-based with cookies
- Re-authenticate on session expiry

### 6.2 Plex Integration

**Base URL:** `http://plex:32400/`

**Key Endpoints:**
| Endpoint | Method | Purpose |
|----------|--------|---------|
| `/library/sections` | GET | List libraries |
| `/library/sections/{id}/refresh` | GET | Trigger scan |
| `/library/metadata/{id}/posters` | GET/POST | Manage posters |

**Authentication:** Plex token (stored in config)

### 6.3 File Operations

**Tools Required:**
- `ffprobe` - Media analysis (resolution, audio codec)
- `ffmpeg` - Thumbnail generation
- Standard Unix tools: `mv`, `cp`, `rsync`

**Safety Measures:**
- Verify source and destination before move
- Check for existing files (prompt for overwrite)
- Maintain original files until copy verified
- Log all operations for rollback capability

### 6.4 Storage

**Agent State:**
- SQLite database for tracking torrents, files, operations
- JSON config file for settings
- Log files for audit trail

**Database Schema:**
```sql
-- Torrents being tracked
CREATE TABLE torrents (
    id TEXT PRIMARY KEY,
    name TEXT,
    category TEXT,
    save_path TEXT,
    progress REAL,
    eta INTEGER,
    status TEXT,
    added_at TIMESTAMP,
    completed_at TIMESTAMP
);

-- Files processed
CREATE TABLE files (
    id INTEGER PRIMARY KEY,
    torrent_id TEXT,
    original_name TEXT,
    new_name TEXT,
    source_path TEXT,
    dest_path TEXT,
    processed_at TIMESTAMP,
    FOREIGN KEY (torrent_id) REFERENCES torrents(id)
);

-- Search history
CREATE TABLE searches (
    id INTEGER PRIMARY KEY,
    query TEXT,
    results_json TEXT,
    searched_at TIMESTAMP
);
```

---

## 7. Implementation Phases

### Phase 1: Foundation (Week 1)
- [ ] qBittorrent API client wrapper
- [ ] Basic Discord commands (!status, !search)
- [ ] Torrent monitoring and state tracking
- [ ] ETA calculation and reporting

### Phase 2: File Management (Week 2)
- [ ] File renaming logic with metadata detection
- [ ] Category-based folder routing
- [ ] Space-aware destination selection
- [ ] Post-download processing workflow

### Phase 3: Plex Integration (Week 3)
- [ ] Thumbnail generation with FFmpeg
- [ ] Plex library scan triggers
- [ ] Optional: Poster lookup from TMDB

### Phase 4: Polish & Automation (Week 4)
- [ ] Scheduled reports
- [ ] Error handling and recovery
- [ ] Configuration UI (optional)
- [ ] Documentation

---

## 8. Configuration

### 8.1 Required Settings

```yaml
# config.yaml
qbittorrent:
  host: localhost
  port: 8090
  username: admin
  password: adminadmin

plex:
  host: plex
  port: 32400
  token: <PLEX_TOKEN>

storage:
  downloads: /home/sh0ter/downloads
  media:
    - path: /media/usb2/media
      categories: [Movies, TV, Anime, Music, Adult]
      priority: 1
    - path: /media/usb1
      categories: [Overflow]
      priority: 2

discord:
  notification_channel: <CHANNEL_ID>
  allowed_users: [733804119676026880]

naming:
  movies: "{title} ({resolution}).{audio}.{year}.{ext}"
  tv: "{show} - {episode} ({resolution}).{audio}.{year}.{ext}"

monitoring:
  poll_interval: 300  # 5 minutes
  stalled_threshold: 3600  # 1 hour
```

### 8.2 Environment Variables

| Variable | Description |
|----------|-------------|
| `QBIT_HOST` | qBittorrent WebUI host |
| `QBIT_PORT` | qBittorrent WebUI port |
| `QBIT_USER` | qBittorrent username |
| `QBIT_PASS` | qBittorrent password |
| `PLEX_TOKEN` | Plex authentication token |
| `DISCORD_CHANNEL` | Notification channel ID |

---

## 9. Error Handling

### 9.1 Common Error Scenarios

| Error | Handling |
|-------|----------|
| qBittorrent API unavailable | Retry with exponential backoff, alert after 3 failures |
| File already exists | Prompt user, offer: skip, rename, overwrite |
| Insufficient disk space | Alert user, suggest alternative destination |
| File in use | Wait and retry, alert after 10 attempts |
| Permission denied | Alert with specific path, suggest manual intervention |
| Torrent stalled | Alert with details, offer cancel option |

### 9.2 Logging

**Log Levels:**
- `ERROR` - Operation failures requiring attention
- `WARN` - Non-critical issues, automatic recovery attempted
- `INFO` - Normal operations (download started, file moved)
- `DEBUG` - Detailed API calls, file operations

**Log Retention:** 30 days rolling

---

## 10. Security Considerations

- Store credentials securely (environment variables or encrypted config)
- Restrict Discord commands to authorized users
- Validate all file paths before operations
- Sanitize torrent search queries
- Rate limit API calls to prevent abuse
- No execution of arbitrary code from torrent names

---

## 11. Future Enhancements

### Post-MVP
- [ ] Automatic quality preference (prefer 4K > 1080p > 720p)
- [ ] Duplicate detection and handling
- [ ] Integration with Sonarr/Radarr (if adopted)
- [ ] Mobile app notifications
- [ ] Web UI for configuration
- [ ] Multi-user support with quotas
- [ ] Bandwidth scheduling
- [ ] Automatic subtitle downloading

---

## 12. Appendix

### A. qBittorrent Search Plugins

Built-in search plugins available:
- The Pirate Bay
- 1337x
- RARBG (if available)
- YTS
- EZTV
- Nyaa (anime)
- Custom plugins can be added

### B. File Naming Examples

**Input → Output:**

| Input | Output |
|-------|--------|
| `Inception.2010.2160p.UHD.BluRay.DTS-HD.MA.5.1.x265.mkv` | `Inception (4K).DTS-HD MA.2010.mkv` |
| `breaking.bad.s01e01.pilot.1080p.bluray.x264.mkv` | `Breaking Bad - Pilot (1080p).AAC.2008.mkv` |
| `Some.Random.Movie.2023.720p.WEB-DL.DD5.1.mkv` | `Some Random Movie (720p).DD5.1.2023.mkv` |

### C. API Reference

See attached OpenAPI specification for qBittorrent API integration.

---

**Document Version History:**
| Version | Date | Changes |
|---------|------|---------|
| 1.0 | 2026-03-02 | Initial PRD |

---

**Approval:**
- [ ] Requirements reviewed
- [ ] Architecture approved
- [ ] Implementation authorized