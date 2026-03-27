#!/usr/bin/env python3
import json
import os

# Read state files
state_files = ['state/current_state.json', 'state/quant_signals.json', 'state/watchlist.json']

for f in state_files:
    try:
        with open(f) as file:
            data = json.load(file)
            print(f"\n=== {f} ===")
            print(json.dumps(data, indent=2)[:2000])
    except Exception as e:
        print(f"Error reading {f}: {e}")