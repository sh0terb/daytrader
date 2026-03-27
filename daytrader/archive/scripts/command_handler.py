#!/usr/bin/env python3
"""
Command Handler for Trading Desk
Processes commands from Discord and executes trades
"""

import json
import sys
import requests
from datetime import datetime
from pathlib import Path
from decimal import Decimal

BASE_DIR = Path("/home/sh0ter/.openclaw/workspace/daytrader")
STATE_DIR = BASE_DIR / "state"

def load_json(filename):
    try:
        with open(STATE_DIR / filename) as f:
            return json.load(f)
    except:
        return {}

def save_json(filename, data):
    with open(STATE_DIR / filename, 'w') as f:
        json.dump(data, f, indent=2)

def get_crypto_price(symbol):
    """Get current crypto price"""
    id_map = {
        'BTC': 'bitcoin', 'ETH': 'ethereum', 'XRP': 'ripple',
        'SOL': 'solana', 'ADA': 'cardano', 'DOGE': 'dogecoin',
        'DOT': 'polkadot', 'LINK': 'chainlink', 'AVAX': 'avalanche-2',
        'XLM': 'stellar'
    }
    
    coin_id = id_map.get(symbol.upper(), symbol.lower())
    
    try:
        url = "https://api.coingecko.com/api/v3/simple/price"
        params = {'ids': coin_id, 'vs_currencies': 'usd'}
        response = requests.get(url, params=params, timeout=10)
        data = response.json()
        if coin_id in data:
            return data[coin_id]['usd']
    except Exception as e:
        print(f"Error fetching {symbol}: {e}")
    return None

def execute_buy(symbol, amount, signal_type='crypto'):
    """Execute a buy order"""
    state = load_json("current_state.json")
    positions = load_json("open_positions.json")
    
    cash = Decimal(str(state.get('cash', 0)))
    amount = Decimal(str(amount))
    
    if cash < amount:
        return {"error": f"Insufficient funds. Cash: ${cash:.2f}, Requested: ${amount:.2f}"}
    
    # Get current price
    if signal_type == 'crypto' or '/USD' in symbol:
        clean_symbol = symbol.replace('/USD', '').upper()
        price = get_crypto_price(clean_symbol)
        if not price:
            return {"error": f"Could not fetch price for {symbol}"}
    else:
        # For stocks, we'd use Twelve Data API
        return {"error": "Stock trading requires Twelve Data API key"}
    
    # Calculate position
    quantity = float(amount / Decimal(str(price)))
    
    # Update state
    position = {
        "symbol": symbol,
        "side": "BUY",
        "quantity": quantity,
        "entry_price": price,
        "cost_basis": float(amount),
        "timestamp": datetime.now().isoformat(),
        "status": "OPEN"
    }
    
    # Generate position ID
    pos_id = f"{symbol}_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
    positions[pos_id] = position
    
    # Update cash
    state['cash'] = float(cash - amount)
    
    # Save
    save_json("open_positions.json", positions)
    save_json("current_state.json", state)
    
    return {
        "success": True,
        "position_id": pos_id,
        "symbol": symbol,
        "side": "BUY",
        "quantity": quantity,
        "price": price,
        "cost": float(amount),
        "remaining_cash": state['cash']
    }

def execute_sell(symbol, quantity=None):
    """Execute a sell order"""
    state = load_json("current_state.json")
    positions = load_json("open_positions.json")
    
    # Find position
    position_key = None
    for key, pos in positions.items():
        if pos['symbol'] == symbol and pos['status'] == 'OPEN':
            position_key = key
            break
    
    if not position_key:
        return {"error": f"No open position found for {symbol}"}
    
    position = positions[position_key]
    
    # Get current price
    clean_symbol = symbol.replace('/USD', '').upper()
    current_price = get_crypto_price(clean_symbol)
    
    if not current_price:
        return {"error": f"Could not fetch current price for {symbol}"}
    
    # Calculate PnL
    entry_price = Decimal(str(position['entry_price']))
    quantity = Decimal(str(position['quantity']))
    cost_basis = Decimal(str(position['cost_basis']))
    
    current_value = quantity * Decimal(str(current_price))
    pnl = current_value - cost_basis
    pnl_pct = (pnl / cost_basis) * 100
    
    # Update state
    state['cash'] = float(Decimal(str(state['cash'])) + current_value)
    position['status'] = 'CLOSED'
    position['exit_price'] = current_price
    position['exit_time'] = datetime.now().isoformat()
    position['pnl'] = float(pnl)
    position['pnl_pct'] = float(pnl_pct)
    
    # Update total PnL
    state['total_pnl'] = float(Decimal(str(state.get('total_pnl', 0))) + pnl)
    
    # Save
    save_json("open_positions.json", positions)
    save_json("current_state.json", state)
    
    return {
        "success": True,
        "symbol": symbol,
        "quantity": float(quantity),
        "entry_price": float(entry_price),
        "exit_price": current_price,
        "pnl": float(pnl),
        "pnl_pct": float(pnl_pct),
        "cash": state['cash']
    }

def get_status():
    """Get current portfolio status"""
    state = load_json("current_state.json")
    positions = load_json("open_positions.json")
    
    open_positions = [p for p in positions.values() if p.get('status') == 'OPEN']
    
    return {
        "cash": state.get('cash', 0),
        "total_value": state.get('total_value', 0),
        "total_pnl": state.get('total_pnl', 0),
        "open_positions": len(open_positions),
        "positions": open_positions
    }

def main(command, *args):
    """Main command dispatcher"""
    if command == 'buy':
        if len(args) < 2:
            return {"error": "Usage: buy [symbol] [amount]"}
        return execute_buy(args[0], args[1])
    
    elif command == 'sell':
        if len(args) < 1:
            return {"error": "Usage: sell [symbol]"}
        return execute_sell(args[0], args[1] if len(args) > 1 else None)
    
    elif command == 'status':
        return get_status()
    
    else:
        return {"error": f"Unknown command: {command}"}

if __name__ == "__main__":
    if len(sys.argv) < 2:
        print(json.dumps({"error": "No command provided"}, indent=2))
        sys.exit(1)
    
    result = main(sys.argv[1], *sys.argv[2:])
    print(json.dumps(result, indent=2))
