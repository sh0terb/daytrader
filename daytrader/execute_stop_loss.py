#!/usr/bin/env python3
"""
Execute Stop-Loss Orders from Circuit Breaker
"""

import os
import sys
import json
import requests
from dotenv import load_dotenv

# Load environment variables
dotenv_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), '.env')
load_dotenv(dotenv_path=dotenv_path)

# Alpaca API credentials
API_KEY = os.getenv('ALPACA_API_KEY')
SECRET_KEY = os.getenv('ALPACA_SECRET_KEY')
BASE_URL = os.getenv('ALPACA_BASE_URL', 'https://paper-api.alpaca.markets') + '/v2'

if not API_KEY or not SECRET_KEY:
    print("ERROR: Alpaca API credentials not found")
    sys.exit(1)

HEADERS = {
    'APCA-API-KEY-ID': API_KEY,
    'APCA-API-SECRET-KEY': SECRET_KEY
}

def get_positions():
    """Get current positions"""
    try:
        response = requests.get(f'{BASE_URL}/positions', headers=HEADERS)
        response.raise_for_status()
        return response.json()
    except Exception as e:
        print(f"Error getting positions: {e}")
        return []

def get_pending_orders():
    """Get pending orders"""
    try:
        response = requests.get(f'{BASE_URL}/orders?status=open', headers=HEADERS)
        response.raise_for_status()
        return response.json()
    except Exception as e:
        print(f"Error getting orders: {e}")
        return []

def cancel_order(order_id):
    """Cancel a specific order"""
    try:
        response = requests.delete(f'{BASE_URL}/orders/{order_id}', headers=HEADERS)
        response.raise_for_status()
        print(f"✓ Cancelled order {order_id}")
        return True
    except Exception as e:
        print(f"Error cancelling order {order_id}: {e}")
        return False

def place_stop_loss_order(symbol, qty, side='sell'):
    """Place a market order to close position"""
    try:
        data = {
            'symbol': symbol,
            'qty': qty,
            'side': side,
            'type': 'market',
            'time_in_force': 'ioc'  # Immediate or cancel
        }
        
        response = requests.post(f'{BASE_URL}/orders', headers=HEADERS, json=data)
        response.raise_for_status()
        order_data = response.json()
        print(f"✓ Stop-loss order placed for {symbol}: {qty} shares @ MARKET")
        print(f"  Order ID: {order_data.get('id', 'N/A')}")
        return order_data
    except Exception as e:
        print(f"Error placing order for {symbol}: {e}")
        return None

def main():
    print("=" * 60)
    print("CIRCUIT BREAKER - STOP-LOSS EXECUTION")
    print("=" * 60)
    
    # Load circuit breaker signals
    circuit_breaker_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'circuit_breaker.json')
    
    if not os.path.exists(circuit_breaker_path):
        print("ERROR: circuit_breaker.json not found")
        sys.exit(1)
    
    with open(circuit_breaker_path, 'r') as f:
        circuit_data = json.load(f)
    
    stop_loss_signals = circuit_data.get('stop_loss_signals', [])
    
    if not stop_loss_signals:
        print("No stop-loss signals to execute")
        sys.exit(0)
    
    print(f"\nExecuting {len(stop_loss_signals)} stop-loss orders...\n")
    
    # Get current positions
    positions = get_positions()
    position_map = {p['symbol']: p for p in positions}
    
    # Get and cancel pending orders for SHIB and DOGE
    print("Cancelling pending orders for SHIB and DOGE...")
    pending_orders = get_pending_orders()
    for order in pending_orders:
        symbol = order.get('symbol', '')
        if symbol in ['SHIB', 'DOGE']:
            cancel_order(order['id'])
    
    print("\n" + "-" * 60)
    
    # Execute stop-loss orders
    executed = 0
    failed = 0
    
    for signal in stop_loss_signals:
        symbol = signal['symbol']
        action = signal['action']
        priority = signal['priority']
        loss_percent = signal['current_loss_percent']
        
        print(f"\n[{priority}] {symbol}: {loss_percent}% loss")
        
        # Check if we have the position
        if symbol not in position_map:
            print(f"  ⚠ No open position for {symbol}, skipping...")
            failed += 1
            continue
        
        position = position_map[symbol]
        qty = position['qty']
        current_price = position['current_price']
        avg_entry = position['avg_entry_price']
        
        print(f"  Position: {qty} @ ${avg_entry} (current: ${current_price})")
        
        # Place stop-loss order
        order = place_stop_loss_order(symbol, qty, 'sell')
        
        if order:
            executed += 1
        else:
            failed += 1
    
    print("\n" + "=" * 60)
    print(f"EXECUTION SUMMARY")
    print(f"  Executed: {executed} orders")
    print(f"  Failed: {failed} orders")
    print("=" * 60)

if __name__ == '__main__':
    main()
