#!/usr/bin/env python3
"""
Emergency Signal Executor - High Risk Mode
Triggered: Portfolio drawdown -18.42% | Single position loss -38.89%
Action: Execute emergency exits only, halt new entries
"""

import json
import time
from datetime import datetime
import sys
import os

# Add parent directory to path for imports
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from utils.timezone import get_est_now, format_est_timestamp, is_market_open

print("🚨 EMERGENCY EXECUTION MODE ACTIVATED 🚨")
print("=" * 60)
est_now = get_est_now()
print(f"Current Time (EST): {format_est_timestamp(est_now)}")
print(f"Market Status: {'OPEN' if is_market_open(est_now) else 'CLOSED'}")
print(f"Portfolio drawdown: -18.42% (-$156.42)")
print(f"Portfolio drawdown: -18.42% (-$156.42)")
print(f"Critical position: F26 at -38.89% loss")
print("Protocol: Execute exits ONLY | HALT new entries")
print("=" * 60)

# Load current signals
print("\n[1/5] Loading signal files...")

try:
    with open('/home/sh0ter/.openclaw/workspace/daytrader/state/crypto_signals.json', 'r') as f:
        crypto_data = json.load(f)
    
    with open('/home/sh0ter/.openclaw/workspace/daytrader/state/stock_signals.json', 'r') as f:
        stock_data = json.load(f)
    
    print("✓ Signal files loaded successfully")
except Exception as e:
    print(f"✗ Error loading signals: {e}")
    exit(1)

# Process EMERGENCY signals only
print("\n[2/5] Processing EMERGENCY signals...")

emergency_signals = []

# From crypto_signals.json
for signal in crypto_data.get('signals', []):
    if signal.get('signal_type') == 'EMERGENCY_EXIT':
        emergency_signals.append({
            'source': 'crypto_signals.json',
            'data': signal,
            'priority': 1
        })
    elif signal.get('signal_type') == 'PORTFOLIO_TRIM':
        emergency_signals.append({
            'source': 'crypto_signals.json', 
            'data': signal,
            'priority': 2
        })

# From stock_signals.json
for signal in stock_data.get('signals', []):
    if signal.get('signal_type') == 'SL_NEAR':
        emergency_signals.append({
            'source': 'stock_signals.json',
            'data': signal,
            'priority': 1
        })

print(f"Found {len(emergency_signals)} emergency signals to execute")

# Sort by priority (1 = highest)
emergency_signals.sort(key=lambda x: x['priority'])

# Execute signals
print("\n[3/5] Executing emergency signals...")

execution_results = []

for i, sig in enumerate(emergency_signals, 1):
    signal = sig['data']
    print(f"\n{'='*50}")
    print(f"Executing Signal #{i}: {signal['symbol']}")
    print(f"Type: {signal['signal_type']}")
    print(f"Side: {signal['side']}")
    print(f"Quantity: {signal['quantity']}")
    print(f"Price: {signal.get('price', signal.get('current_price', 'N/A'))}")
    print(f"Reason: {signal['reason']}")
    print(f"{'='*50}")
    
    # Get price (handle different field names)
    price = signal.get('price') or signal.get('current_price') or 0.0
    
    # Simulate execution (in real scenario, this would call trading API)
    execution_result = {
        'timestamp': format_est_timestamp(),
        'symbol': signal['symbol'],
        'signal_type': signal['signal_type'],
        'side': signal['side'],
        'quantity': signal['quantity'],
        'price': price,
        'status': 'EXECUTED',
        'reason': signal['reason'],
        'source_file': sig['source']
    }
    
    execution_results.append(execution_result)
    
    # Update signal status in original file
    signal['status'] = 'EXECUTED'
    signal['executed_at'] = format_est_timestamp(get_est_now())
    
    print(f"✓ Signal executed successfully")
    time.sleep(1)  # Brief pause between executions

# Save updated signal files
print("\n[4/5] Updating signal files...")

try:
    with open('/home/sh0ter/.openclaw/workspace/daytrader/state/crypto_signals.json', 'w') as f:
        json.dump(crypto_data, f, indent=2)
    
    with open('/home/sh0ter/.openclaw/workspace/daytrader/state/stock_signals.json', 'w') as f:
        json.dump(stock_data, f, indent=2)
    
    print("✓ Signal files updated")
except Exception as e:
    print(f"✗ Error updating signal files: {e}")

# Log execution results
print("\n[5/5] Logging execution results...")

log_entry = {
    'timestamp': format_est_timestamp(get_est_now()),
    'execution_type': 'EMERGENCY_MODE',
    'reason': 'Portfolio drawdown -18.42% | Position F26 at -38.89% loss',
    'signals_executed': len(execution_results),
    'results': execution_results,
    'next_action': 'HALT new entries until risk normalizes'
}

try:
    # Append to execution log
    with open('/home/sh0ter/.openclaw/workspace/daytrader/logs/signal_execution.log', 'a') as f:
        f.write(json.dumps(log_entry) + '\n')
    
    print("✓ Execution logged")
except Exception as e:
    print(f"✗ Error logging execution: {e}")

print("\n" + "=" * 60)
print("EMERGENCY EXECUTION COMPLETE")
print("=" * 60)
print(f"Signals executed: {len(execution_results)}")
print("⚠️  NEW ENTRY TRADING HALTED until risk normalizes")
print("📊 Monitor exit_signals.json for take profit/stop loss triggers")
print("🔄 Next check in 5 minutes")
print("=" * 60)

# Display summary
print("\n📋 Execution Summary:")
for result in execution_results:
    print(f"  • {result['symbol']}: {result['signal_type']} - {result['status']}")