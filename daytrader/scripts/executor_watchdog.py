#!/usr/bin/env python3
import os
import json
import time
from datetime import datetime
import subprocess

DAYTRADER_DIR = os.path.expanduser('~/.openclaw/workspace/daytrader')
STATUS_FILE = os.path.join(DAYTRADER_DIR, 'state', 'executor_status.md')
ERROR_FILE = os.path.join(DAYTRADER_DIR, 'state', 'error_log.json')
DISCORD_TARGET = '1477961046093336678'
DISCORD_CHANNEL = 'discord'

def post_to_discord(message):
    try:
        cmd = ['openclaw', 'message', 'send', '--channel', DISCORD_CHANNEL, '--target', DISCORD_TARGET, '--message', message]
        subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    except Exception as e:
        print(f"Failed to post to discord: {e}")

def get_equity():
    equity, bp = 'Unknown', 'Unknown'
    if os.path.exists(STATUS_FILE):
        with open(STATUS_FILE, 'r') as f:
            for line in f:
                if 'Paper Equity' in line:
                    equity = line.split(':')[-1].strip()
                elif 'Available Buying Power' in line:
                    bp = line.split(':')[-1].strip()
    return equity, bp

def main():
    alerts = []
    
    # Check modification time
    if os.path.exists(STATUS_FILE):
        mtime = os.path.getmtime(STATUS_FILE)
        if time.time() - mtime > 900: # 15 minutes
            now = datetime.now()
            # Roughly market open check (9-16h weekdays) to prevent spamming overnight if daemon shuts down
            if 9 <= now.hour <= 15 and now.weekday() < 5:
                alerts.append("Executor daemon stalled! No updates in >15m during market hours.")
    else:
        alerts.append("executor_status.md not found.")

    # Check error logs
    if os.path.exists(ERROR_FILE):
        try:
            with open(ERROR_FILE, 'r') as f:
                error_data = json.load(f)
                if error_data:
                    alerts.append(f"Found {len(error_data)} unhandled errors in error_log.json.")
        except:
            pass

    if alerts:
        equity, bp = get_equity()
        msg = f"🛡️ **Executor Watchdog Alert — {datetime.now().strftime('%H:%M ET')}**\n"
        msg += f"**Equity**: {equity} | **BP**: {bp}\n"
        msg += f"**Alerts**: " + " | ".join(alerts)
        post_to_discord(msg)

if __name__ == "__main__":
    main()
