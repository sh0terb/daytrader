#!/usr/bin/env python3
"""
Media Agent - Download Monitor

Polls qBittorrent for stalled torrents, low disk space, and completed downloads.
Designed to be run periodically via OpenClaw cron (every 30 min).

Outputs a JSON state diff so the caller can decide what Discord alerts to send.
"""

import os
import sys
import json
import shutil
import time
from datetime import datetime
from pathlib import Path

# Resolve MediaAgent from parent package
import importlib.util as _ilu
_spec = _ilu.spec_from_file_location(
    "media_agent",
    os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "__init__.py")
)
_mod = _ilu.module_from_spec(_spec)
_spec.loader.exec_module(_mod)
MediaAgent = _mod.MediaAgent

# State file path — persists torrent states between runs
STATE_FILE = os.path.expanduser("~/.openclaw/workspace/memory/media-agent-state.json")

# Alert thresholds
STALL_THRESHOLD_SECONDS = 3600    # 1 hour with no progress
DISK_ALERT_GB = 100               # Alert if < 100 GB free
DISK_PATHS = ["/media/usb2/media", "/media/usb1"]


def load_state() -> dict:
    """Load persisted state from disk."""
    if os.path.exists(STATE_FILE):
        try:
            with open(STATE_FILE) as f:
                return json.load(f)
        except Exception:
            pass
    return {"torrents": {}, "disk_alerted": {}, "completed_notified": set()}


def save_state(state: dict):
    """Persist state to disk."""
    # sets aren't JSON-serializable
    state = dict(state)
    state["completed_notified"] = list(state.get("completed_notified", []))
    os.makedirs(os.path.dirname(STATE_FILE), exist_ok=True)
    with open(STATE_FILE, "w") as f:
        json.dump(state, f, indent=2)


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


def check_completions(agent: MediaAgent, state: dict) -> list[dict]:
    """Return alerts for newly completed torrents."""
    alerts = []
    notified = set(state.get("completed_notified", []))

    try:
        torrents = agent.qbit.get_torrents()
    except Exception:
        return []

    for t in torrents:
        if t.is_completed and t.hash not in notified:
            alerts.append({
                "type": "completed",
                "name": t.name,
                "size": t.size_human,
                "category": t.category or "Uncategorized",
            })
            notified.add(t.hash)

    # Prune old hashes (keep last 500)
    if len(notified) > 500:
        notified = set(list(notified)[-500:])

    state["completed_notified"] = notified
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
    for a in alerts:
        if a["type"] == "stall":
            lines.append(
                f"⚠️ **Torrent Stalled** — `{a['name'][:60]}` "
                f"({a['progress']}, stalled {a['stalled_hours']}h)"
            )
        elif a["type"] == "completed":
            lines.append(
                f"✅ **Download Complete** — `{a['name'][:60]}` "
                f"({a['size']}) [{a['category']}]"
            )
        elif a["type"] == "disk_low":
            lines.append(
                f"🔴 **Low Disk Space** — `{a['path']}`: "
                f"{a['free_gb']} GB free of {a['total_gb']} GB"
            )
        elif a["type"] == "error":
            lines.append(f"❌ **Media Agent Error** — {a['message']}")

    return "\n".join(lines)


def run() -> dict:
    """Run all checks and return results dict."""
    config_path = os.path.join(os.path.dirname(os.path.dirname(__file__)), "config.yaml")
    agent = MediaAgent(config_path)
    state = load_state()
    now = time.time()

    alerts = []
    alerts += check_stalls(agent, state, now)
    alerts += check_completions(agent, state)
    alerts += check_disk(state)

    save_state(state)

    message = format_alerts_for_discord(alerts)
    return {
        "alerts": alerts,
        "discord_message": message,
        "timestamp": datetime.now().isoformat(),
    }


if __name__ == "__main__":
    result = run()
    print(json.dumps(result, indent=2))
    if result["discord_message"]:
        print("\n--- Discord Message ---")
        print(result["discord_message"])
