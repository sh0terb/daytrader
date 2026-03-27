#!/usr/bin/env python3
import json
import os

print("=== CRYPTO SIGNALS ===")
try:
    with open('state/crypto_signals.json') as f:
        data = json.load(f)
        print(json.dumps(data, indent=2)[:2000])
except Exception as e:
    print(f"Error: {e}")

print("\n=== NEWS FEED ===")
try:
    with open('state/news_feed.json') as f:
        data = json.load(f)
        print(json.dumps(data, indent=2)[:2000])
except Exception as e:
    print(f"Error: {e}")

print("\n=== SYSTEM STATE ===")
try:
    with open('state/system.json') as f:
        data = json.load(f)
        print(json.dumps(data, indent=2)[:2000])
except Exception as e:
    print(f"Error: {e}")