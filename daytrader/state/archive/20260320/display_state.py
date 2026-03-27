#!/usr/bin/env python3
import json
import os
from datetime import datetime

def read_json(filepath):
    try:
        with open(filepath, 'r') as f:
            return json.load(f)
    except:
        return None

state = read_json('state/current_state.json')
watchlist = read_json('state/active_watchlist.json')
news = read_json('state/news_feed.json')

print("=" * 50)
print("JANUS CURRENT STATE SUMMARY")
print("=" * 50)

if state:
    print(f"\nLast Updated: {state.get('last_updated', 'Unknown')}")
    print(f"Active Channel: {state.get('active_channel', 'None')}")
    print(f"Active User: {state.get('active_user', 'None')}")
    print(f"Pending Actions: {len(state.get('pending_actions', []))}")
    
    if state.get('pending_actions'):
        print("\nPending Actions:")
        for i, action in enumerate(state.get('pending_actions', [])[:5], 1):
            print(f"  {i}. {action}")
    
    print(f"\nActive Tasks: {len(state.get('active_tasks', []))}")
    if state.get('active_tasks'):
        for task in state.get('active_tasks', [])[:5]:
            print(f"  - {task}")

print("\n" + "=" * 50)
print("WATCHLIST")
print("=" * 50)

if watchlist:
    print(f"Users: {len(watchlist.get('users', []))}")
    print(f"Keywords: {len(watchlist.get('keywords', []))}")
    print(f"Channels: {len(watchlist.get('channels', []))}")

print("\n" + "=" * 50)
print("RECENT NEWS (Last 5)")
print("=" * 50)

if news and 'items' in news:
    for item in news['items'][:5]:
        print(f"\n- [{item.get('source', 'Unknown')}] {item.get('title', 'No title')}")
        print(f"  {item.get('summary', 'No summary')[:100]}...")