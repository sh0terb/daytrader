#!/usr/bin/env python3
"""
Media Agent - Download Monitor with Auto-Processing

Polls qBittorrent for completed downloads and automatically:
1. Moves completed files to appropriate media folders
2. Triggers Plex library refresh
3. Sends Discord notifications
4. Monitors for stalled downloads and low disk space

Designed to run every 5 minutes via OpenClaw cron.
"""

import os
import sys
import json
import shutil
import time
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Optional, Set

# Resolve MediaAgent from parent package
import importlib.util as _ilu
_spec = _ilu.spec_from_file_location(
    "media_agent",
    os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "__init__.py")
)
_mod = _ilu.module_from_spec(_spec)
_spec.loader.exec_module(_mod)
MediaAgent = _mod.MediaAgent

# Import media mover for processing
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from lib.media_mover import DownloadProcessor
from lib.plex import PlexClient

# State file path — persists torrent states between runs
STATE_FILE = os.path.expanduser("~/.openclaw/workspace/memory/media-agent-state.json")
PROCESS_LOG_FILE = os.path.expanduser("~/.openclaw/workspace/memory/media-process-log.json")

# Alert thresholds
STALL_THRESHOLD_SECONDS = 3600    # 1 hour with no progress
DISK_ALERT_GB = 100               # Alert if < 100 GB free
DISK_PATHS = ["/media/usb2/media", "/media/usb1"]

# Discord channel for notifications
DISCORD_CHANNEL = "1472125654962143313"  # #bot-status


def load_state() -> dict:
    """Load persisted state from disk."""
    if os.path.exists(STATE_FILE):
        try:
            with open(STATE_FILE) as f:
                return json.load(f)
        except Exception:
            pass
    return {
        "torrents": {},
        "disk_alerted": {},
        "completed_notified": [],
        "processed_hashes": [],
        "last_plex_scan": None,
    }


def save_state(state: dict):
    """Persist state to disk."""
    state = dict(state)
    state["completed_notified"] = list(state.get("completed_notified", []))
    state["processed_hashes"] = list(state.get("processed_hashes", []))
    os.makedirs(os.path.dirname(STATE_FILE), exist_ok=True)
    with open(STATE_FILE, "w") as f:
        json.dump(state, f, indent=2)


def log_processing(result: dict):
    """Log a processing result."""
    logs = []
    if os.path.exists(PROCESS_LOG_FILE):
        try:
            with open(PROCESS_LOG_FILE) as f:
                logs = json.load(f)
        except:
            pass

    logs.append({
        "timestamp": datetime.now().isoformat(),
        "result": result,
    })

    # Keep only last 1000 entries
    logs = logs[-1000:]

    os.makedirs(os.path.dirname(PROCESS_LOG_FILE), exist_ok=True)
    with open(PROCESS_LOG_FILE, "w") as f:
        json.dump(logs, f, indent=2)


def check_stalls(agent: MediaAgent, state: dict, now: float) -> list[dict]:
    """Return list of stall alerts for torrents with no progress for STALL_THRESHOLD_SECONDS."""
    alerts = []
    try:
        torrents = agent.qbit.get_torrents()
    except Exception as e:
        return [{"type": "error", "message": f"qBittorrent unreachable: {e}"}]

    prev = state.get("torrents", {})
    curr = {}

    for t in torrents:
        h = t.hash
        prog = round(t.progress, 4)
        curr[h] = {"name": t.name, "progress": prog, "last_change": now, "state": t.state}

        if h in prev:
            if prev[h]["progress"] == prog and t.is_downloading:
                # No progress — check how long
                last_change = prev[h].get("last_change", now)
                stalled_for = now - last_change
                if stalled_for >= STALL_THRESHOLD_SECONDS:
                    already_alerted = prev[h].get("stall_alerted", False)
                    if not already_alerted:
                        alerts.append({
                            "type": "stall",
                            "name": t.name,
                            "progress": f"{prog*100:.1f}%",
                            "stalled_hours": round(stalled_for / 3600, 1),
                        })
                        curr[h]["stall_alerted"] = True
                else:
                    curr[h]["last_change"] = prev[h].get("last_change", now)
            else:
                # Progress made — reset stall flag
                curr[h]["stall_alerted"] = False
        # new torrent — nothing to compare yet

    state["torrents"] = curr
    return alerts


def process_completed_downloads(agent: MediaAgent, state: dict, config: dict) -> list[dict]:
    """
    Process completed downloads: move files and refresh Plex.
    Returns list of processing results for Discord notifications.
    """
    alerts = []
    processed_hashes = set(state.get("processed_hashes", []))

    try:
        torrents = agent.qbit.get_torrents()
    except Exception as e:
        return [{"type": "error", "message": f"Failed to get torrents: {e}"}]

    # Initialize download processor
    processor = DownloadProcessor(config)

    # Track what we processed for Plex refresh
    categories_to_refresh: Set[str] = set()
    processed_any = False

    for torrent in torrents:
        # Skip if already processed
        if torrent.hash in processed_hashes:
            continue

        # Skip if not completed
        if torrent.progress < 1.0:
            continue

        # Check if ready to move (seed ratio, etc.)
        if not processor.should_move_torrent(torrent):
            continue

        # Process this torrent
        try:
            category = torrent.category or "Movies"
            move_results = processor.mover.move_torrent(
                torrent.hash, agent.qbit, category, dry_run=False
            )

            success_count = sum(1 for r in move_results if r.success)
            fail_count = len(move_results) - success_count

            if success_count > 0:
                processed_any = True
                categories_to_refresh.add(category)
                processed_hashes.add(torrent.hash)

                # Calculate total size moved
                total_size = sum(
                    os.path.getsize(r.destination)
                    for r in move_results
                    if r.success and os.path.exists(r.destination)
                )
                size_gb = total_size / (1024**3)

                alerts.append({
                    "type": "processed",
                    "name": torrent.name,
                    "category": category,
                    "files_moved": success_count,
                    "size_gb": round(size_gb, 2),
                    "destination": move_results[0].destination if move_results else "",
                })
            elif fail_count > 0:
                alerts.append({
                    "type": "process_failed",
                    "name": torrent.name,
                    "category": category,
                    "error": move_results[0].message if move_results else "Unknown error",
                })

        except Exception as e:
            alerts.append({
                "type": "process_error",
                "name": torrent.name,
                "error": str(e),
            })

    # Refresh Plex for affected categories
    if processed_any and categories_to_refresh:
        try:
            plex_config = config.get('plex', {})
            if plex_config.get('host') and plex_config.get('token'):
                plex = PlexClient(plex_config)

                # Map categories to Plex section names
                section_map = {
                    'Movies': 'Movies',
                    'TV Shows': 'TV Shows',
                    'Anime': 'Anime',
                    'Music': 'Music',
                    'tv': 'TV Shows',
                    'movie': 'Movies',
                    'movies': 'Movies',
                }

                refreshed_sections = []
                for category in categories_to_refresh:
                    section_name = section_map.get(category, category)
                    if plex.refresh_section(section_name):
                        refreshed_sections.append(section_name)

                if refreshed_sections:
                    alerts.append({
                        "type": "plex_refreshed",
                        "sections": refreshed_sections,
                    })

                state["last_plex_scan"] = datetime.now().isoformat()
        except Exception as e:
            alerts.append({
                "type": "plex_error",
                "message": f"Plex refresh failed: {e}",
            })

    # Prune processed hashes (keep last 500)
    if len(processed_hashes) > 500:
        processed_hashes = set(list(processed_hashes)[-500:])

    state["processed_hashes"] = list(processed_hashes)
    return alerts


def check_disk(state: dict) -> list[dict]:
    """Return alerts for low disk space."""
    alerts = []
    disk_alerted = state.get("disk_alerted", {})

    for path in DISK_PATHS:
        if not os.path.exists(path):
            continue
        usage = shutil.disk_usage(path)
        free_gb = usage.free / (1024 ** 3)

        if free_gb < DISK_ALERT_GB:
            if not disk_alerted.get(path, False):
                alerts.append({
                    "type": "disk_low",
                    "path": path,
                    "free_gb": round(free_gb, 1),
                    "total_gb": round(usage.total / (1024 ** 3), 1),
                })
                disk_alerted[path] = True
        else:
            # Reset alert flag once space is recovered
            disk_alerted[path] = False

    state["disk_alerted"] = disk_alerted
    return alerts


def format_alerts_for_discord(alerts: list[dict]) -> str | None:
    """Format alerts as a Discord message. Returns None if nothing to send."""
    if not alerts:
        return None

    lines = []
    processed_items = []
    plex_refreshed = []
    errors = []

    for a in alerts:
        if a["type"] == "stall":
            lines.append(
                f"⚠️ **Torrent Stalled** — `{a['name'][:60]}` "
                f"({a['progress']}, stalled {a['stalled_hours']}h)"
            )
        elif a["type"] == "disk_low":
            lines.append(
                f"🔴 **Low Disk Space** — `{a['path']}`: "
                f"{a['free_gb']} GB free of {a['total_gb']} GB"
            )
        elif a["type"] == "error":
            errors.append(f"❌ **Media Agent Error** — {a['message']}")
        elif a["type"] == "process_error":
            errors.append(f"❌ **Process Error** — `{a['name'][:50]}`: {a['error']}")
        elif a["type"] == "process_failed":
            errors.append(f"❌ **Move Failed** — `{a['name'][:50]}`: {a['error']}")
        elif a["type"] == "processed":
            processed_items.append(a)
        elif a["type"] == "plex_refreshed":
            plex_refreshed = a.get("sections", [])

    # Add processed items section
    if processed_items:
        total_files = sum(p['files_moved'] for p in processed_items)
        total_gb = sum(p['size_gb'] for p in processed_items)
        lines.append(f"📁 **Processed {len(processed_items)} Downloads** ({total_files} files, {total_gb:.2f} GB)")
        for p in processed_items:
            lines.append(f"   ✅ `{p['name'][:55]}` [{p['category']}] ({p['size_gb']:.2f} GB)")

    # Add Plex refresh info
    if plex_refreshed:
        lines.append(f"🎬 **Plex Refreshed:** {', '.join(plex_refreshed)}")

    # Add errors at the end
    lines.extend(errors)

    return "\n".join(lines) if lines else None


def run() -> dict:
    """Run all checks and return results dict."""
    config_path = os.path.join(os.path.dirname(os.path.dirname(__file__)), "config.yaml")

    # Load config
    import yaml
    with open(config_path) as f:
        config = yaml.safe_load(f)

    agent = MediaAgent(config_path)
    state = load_state()
    now = time.time()

    alerts = []

    # Check for stalled torrents
    alerts += check_stalls(agent, state, now)

    # Process completed downloads (move files + refresh Plex)
    process_results = process_completed_downloads(agent, state, config)
    alerts += process_results

    # Check disk space
    alerts += check_disk(state)

    # Save state
    save_state(state)

    # Log processing results
    for result in process_results:
        log_processing(result)

    message = format_alerts_for_discord(alerts)

    return {
        "alerts": alerts,
        "discord_message": message,
        "discord_channel": DISCORD_CHANNEL if message else None,
        "timestamp": datetime.now().isoformat(),
        "processed_count": sum(1 for a in alerts if a.get("type") == "processed"),
    }


def run_standalone():
    """Run as standalone script (no agent wrapper)."""
    result = run()
    print(json.dumps(result, indent=2))

    if result["discord_message"]:
        print("\n--- Discord Message ---")
        print(result["discord_message"])
        print(f"\nChannel: {result['discord_channel']}")

    return result


if __name__ == "__main__":
    run_standalone()
