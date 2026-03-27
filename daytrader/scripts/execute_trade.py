#!/usr/bin/env python3
"""
Trading Execution Simulator
Simulates market order execution and updates portfolio
"""
import json
import sys
import os
from datetime import datetime

def load_portfolio():
    """Load current portfolio"""
    with open('/home/sh0ter/.openclaw/workspace/daytrader/portfolio/portfolio.json', 'r') as f:
        return json.load(f)

def save_portfolio(portfolio):
    """Save updated portfolio"""
    with open('/home/sh0ter/.openclaw/workspace/daytrader/portfolio/portfolio.json', 'w') as f:
        json.dump(portfolio, f, indent=2)

def log_transaction(order, execution_price, quantity_sold, proceeds):
    """Log transaction to history"""
    tx = {
        "timestamp": datetime.now().isoformat(),
        "order_id": order['order_id'],
        "symbol": order['symbol'],
        "side": order['side'],
        "execution_price": execution_price,
        "quantity": quantity_sold,
        "proceeds": proceeds,
        "reason": order['reason']
    }
    
    log_file = '/home/sh0ter/.openclaw/workspace/daytrader/logs/transactions.log'
    with open(log_file, 'a') as f:
        f.write(json.dumps(tx) + '\n')

def execute_sell_order(order_file):
    """Execute a sell order"""
    print(f"Executing sell order from {order_file}")
    
    # Load order
    with open(order_file, 'r') as f:
        order = json.load(f)
    
    # Load portfolio
    portfolio = load_portfolio()
    
    # Find position
    symbol = order['symbol']
    position = None
    for pos in portfolio['positions']:
        if pos['symbol'] == symbol:
            position = pos
            break
    
    if not position:
        print(f"ERROR: Position not found for {symbol}")
        return False
    
    # Get current price (simulate with last price)
    current_price = position['last_price']
    
    # Determine quantity to sell
    if order['quantity'] == 'ALL':
        quantity = position['quantity']
    elif order['quantity'].endswith('%'):
        percent = float(order['quantity'].rstrip('%')) / 100.0
        quantity = position['quantity'] * percent
    else:
        quantity = float(order['quantity'])
    
    # Calculate proceeds
    proceeds = quantity * current_price
    
    # Update position
    if order['quantity'] == 'ALL' or quantity >= position['quantity']:
        # Remove entire position
        portfolio['positions'] = [p for p in portfolio['positions'] if p['symbol'] != symbol]
        print(f"Closed entire position in {symbol}")
    else:
        # Reduce position
        position['quantity'] -= quantity
        position['market_value'] = position['quantity'] * current_price
        print(f"Reduced position in {symbol} by {quantity} shares")
    
    # Update cash
    portfolio['cash'] += proceeds
    
    # Log transaction
    log_transaction(order, current_price, quantity, proceeds)
    
    # Save updated portfolio
    save_portfolio(portfolio)
    
    print(f"✓ Sold {quantity} {symbol} @ ${current_price:.4f} = ${proceeds:.2f}")
    print(f"✓ Cash increased to ${portfolio['cash']:.2f}")
    
    return True

if __name__ == '__main__':
    if len(sys.argv) < 2:
        print("Usage: execute_trade.py <order_file>")
        sys.exit(1)
    
    order_file = sys.argv[1]
    success = execute_sell_order(order_file)
    sys.exit(0 if success else 1)