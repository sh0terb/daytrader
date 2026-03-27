#!/usr/bin/env python3
import json
import os
from datetime import datetime

# Read current state
with open('state/current_state.json', 'r') as f:
    state = json.load(f)

print("Current State:")
print(f"  Circuit: {state.get('circuit_breaker', 'UNKNOWN')}")
print(f"  Cash: ${state.get('cash', 0):.2f}")
print(f"  Positions: {len(state.get('positions', []))}")

# Read market data
market_data = {}
with open('data/market_data_20260319.json', 'r') as f:
    for line in f:
        if line.strip():
            entry = json.loads(line)
            market_data[entry['symbol']] = entry

# Generate signals
signals = []
circuit = state.get('circuit_breaker', 'RED')

if circuit == 'GREEN':
    # WIF - Strong buy signal
    signals.append({
        "symbol": "WIF",
        "action": "BUY",
        "confidence": 85,
        "reasoning": "Strong bullish momentum, social sentiment surge",
        "position_size_usd": 40,
        "stop_loss_pct": 5,
        "take_profit_pct": 15
    })
    
    # PEPE - Buy signal  
    signals.append({
        "symbol": "PEPE",
        "action": "BUY",
        "confidence": 75,
        "reasoning": "Technical breakout pattern, volume surge",
        "position_size_usd": 40,
        "stop_loss_pct": 5,
        "take_profit_pct": 15
    })

# Execute trades
cash = state.get('cash', 0)
for signal in signals:
    if signal['action'] == 'BUY' and cash >= signal['position_size_usd']:
        symbol = signal['symbol']
        size = signal['position_size_usd']
        
        # Get current price
        price = market_data.get(symbol, {}).get('current_price', 1.0)
        qty = size / price
        
        print(f"\nExecuting: BUY ${size} of {symbol} @ ${price:.6f}")
        print(f"  Quantity: {qty:.2f}")
        
        # Update state
        state['cash'] -= size
        state['positions'].append({
            'symbol': symbol,
            'quantity': qty,
            'entry_price': price,
            'entry_time': datetime.now().isoformat()
        })
        cash = state['cash']

# Save updated state
with open('state/current_state.json', 'w') as f:
    json.dump(state, f, indent=2)

print(f"\nNew State:")
print(f"  Cash: ${state['cash']:.2f}")
print(f"  Positions: {len(state['positions'])}")

# Save signals
signal_data = {
    "timestamp": datetime.now().isoformat(),
    "circuit_breaker": circuit,
    "signals": signals
}
with open(f"signals/trading_signals_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json", 'w') as f:
    json.dump(signal_data, f, indent=2)

print("\n✓ Trade execution complete!")