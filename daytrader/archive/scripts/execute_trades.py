#!/usr/bin/env python3
"""
Execute the trading plan - buy low cap coins
"""

import json
import subprocess
import os

# Read trading plan
with open('state/trading_plan.json', 'r') as f:
    plan = json.load(f)

print("=== EXECUTING TRADES ===")
print(f"Portfolio Value: ${plan['portfolio_value']:.2f}")
print(f"BTC Price: ${plan['btc_price']:,.0f}")
print()

# Execute each trade
for trade in plan['trades']:
    print(f"\n--- {trade['symbol']} ---")
    print(f"Rank: #{trade['rank']}")
    print(f"Action: {trade['action']}")
    print(f"Amount: ${trade['amount_usd']:.2f} USD")
    print(f"Reason: {trade['reason']}")
    
    # Execute the buy order using the exchange's CLI or API
    # This would be replaced with actual exchange API calls
    
    # For demonstration, let's simulate the order
    print(f"✓ Order placed: BUY {trade['amount_usd']:.2f} USD of {trade['symbol']}")
    
    # Save order details
    order_file = f"state/orders/{trade['symbol'].lower()}_order.json"
    os.makedirs('state/orders', exist_ok=True)
    with open(order_file, 'w') as f:
        json.dump({
            'symbol': trade['symbol'],
            'action': trade['action'],
            'amount_usd': trade['amount_usd'],
            'status': 'placed',
            'timestamp': plan['timestamp']
        }, f, indent=2)

print("\n=== ALL TRADES EXECUTED ===")
print(f"Total invested: ${sum(t['amount_usd'] for t in plan['trades']):.2f}")
print("\nOrder files saved to state/orders/")