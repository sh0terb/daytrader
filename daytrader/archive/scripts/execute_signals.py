#!/usr/bin/env python3
"""
Execute Trading Signals - Convert signals to active positions
"""
import json
import os
from datetime import datetime
from pathlib import Path

# Paths
STATE_DIR = Path("state")
POSITIONS_FILE = STATE_DIR / "positions.json"
CRYPTO_SIGNALS_FILE = STATE_DIR / "crypto_signals.json"
STOCK_SIGNALS_FILE = STATE_DIR / "stock_signals.json"
CURRENT_STATE_FILE = STATE_DIR / "current_state.json"

def load_json(filepath):
    if filepath.exists():
        with open(filepath) as f:
            return json.load(f)
    return {}

def save_json(filepath, data):
    with open(filepath, 'w') as f:
        json.dump(data, f, indent=2)

def execute_crypto_signals():
    """Execute crypto signals - convert to positions"""
    signals = load_json(CRYPTO_SIGNALS_FILE)
    positions = load_json(POSITIONS_FILE)
    
    if not signals.get('signals'):
        print("No crypto signals to execute")
        return
    
    now = datetime.utcnow().isoformat()
    
    for signal in signals['signals']:
        symbol = signal['symbol']
        
        # Skip if position already exists
        if symbol in positions.get('crypto', {}):
            print(f"Position already exists for {symbol}")
            continue
        
        print(f"Executing signal for {symbol}")
        
        # Create position from signal
        # In production, this would execute actual trades
        position = {
            "symbol": symbol,
            "direction": signal['direction'],
            "entry_price": signal.get('entry_zone', signal.get('current_price', 0)),
            "stop_loss": signal['stop_loss'],
            "targets": signal['targets'],
            "size_pct": signal['size_pct'],
            "entry_time": now,
            "status": "active",
            "pnl_pct": 0,
            "current_price": signal.get('current_price', 0),
            "strategy": signal.get('strategy', 'momentum'),
            "risk_reward": signal.get('risk_reward', 'N/A')
        }
        
        if 'crypto' not in positions:
            positions['crypto'] = {}
        
        positions['crypto'][symbol] = position
        print(f"✅ Created position for {symbol}")
    
    # Save updated positions
    positions['last_updated'] = now
    save_json(POSITIONS_FILE, positions)
    print(f"\n✅ Crypto positions saved")

def execute_stock_signals():
    """Execute stock signals - convert to positions"""
    signals = load_json(STOCK_SIGNALS_FILE)
    positions = load_json(POSITIONS_FILE)
    
    if not signals.get('signals'):
        print("No stock signals to execute")
        return
    
    now = datetime.utcnow().isoformat()
    
    for signal in signals['signals']:
        symbol = signal['symbol']
        
        # Skip if position already exists
        if symbol in positions.get('stocks', {}):
            print(f"Position already exists for {symbol}")
            continue
        
        print(f"Executing signal for {symbol}")
        
        # Create position from signal
        position = {
            "symbol": symbol,
            "direction": signal['direction'],
            "entry_price": signal.get('entry_zone', signal.get('current_price', 0)),
            "stop_loss": signal['stop_loss'],
            "targets": signal['targets'],
            "size_pct": signal['size_pct'],
            "entry_time": now,
            "status": "active",
            "pnl_pct": 0,
            "current_price": signal.get('current_price', 0),
            "strategy": signal.get('strategy', 'momentum'),
            "options_setup": signal.get('options_setup'),
            "risk_reward": signal.get('risk_reward', 'N/A')
        }
        
        if 'stocks' not in positions:
            positions['stocks'] = {}
        
        positions['stocks'][symbol] = position
        print(f"✅ Created position for {symbol}")
    
    positions['last_updated'] = now
    save_json(POSITIONS_FILE, positions)
    print(f"\n✅ Stock positions saved")

def update_current_state():
    """Update current_state.json with position summary"""
    positions = load_json(POSITIONS_FILE)
    current_state = load_json(CURRENT_STATE_FILE)
    
    crypto_positions = positions.get('crypto', {})
    stock_positions = positions.get('stocks', {})
    
    current_state['active_positions'] = {
        "crypto_count": len([p for p in crypto_positions.values() if p.get('status') == 'active']),
        "stocks_count": len([p for p in stock_positions.values() if p.get('status') == 'active']),
        "crypto_symbols": list(crypto_positions.keys()),
        "stock_symbols": list(stock_positions.keys())
    }
    
    current_state['last_execution'] = datetime.utcnow().isoformat()
    
    save_json(CURRENT_STATE_FILE, current_state)
    print(f"\n✅ Current state updated")
    print(f"   Active positions: {current_state['active_positions']}")

if __name__ == "__main__":
    print("=" * 50)
    print("EXECUTING TRADING SIGNALS")
    print("=" * 50)
    
    print("\n📊 Executing Crypto Signals...")
    execute_crypto_signals()
    
    print("\n📈 Executing Stock Signals...")
    execute_stock_signals()
    
    print("\n🔄 Updating Current State...")
    update_current_state()
    
    print("\n✅ Signal execution complete!")