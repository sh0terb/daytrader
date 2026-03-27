#!/usr/bin/env python3
import sys
sys.path.insert(0, '/home/sh0ter/.openclaw/workspace/daytrader')
from alpaca_trader import AlpacaTrader

trader = AlpacaTrader()
success, positions_data = trader.check_positions()
success2, orders_data = trader.check_order_status()

print('=== POSITIONS ===')
for pos in positions_data.get('positions', []):
    print(f"{pos['symbol']}: {pos['quantity']} @ ${pos['entry_price']:.2f} = ${pos['market_value']:.2f} (P&L: ${pos['unrealized_pnl']:.2f})")

print('\n=== ACCOUNT ===')
account = positions_data.get('account', {})
print(f"Equity: ${account.get('equity', 0):.2f}")
print(f"Cash: ${account.get('cash', 0):.2f}")
print(f"Buying Power: ${account.get('buying_power', 0):.2f}")

print('\n=== OPEN ORDERS ===')
if isinstance(orders_data, list):
    for order in orders_data:
        print(f"{order.get('symbol')}: {order.get('side')} {order.get('qty')} - Status: {order.get('status')}")
else:
    print(f"Order: {orders_data.get('symbol')}: {orders_data.get('side')} {orders_data.get('qty')} - Status: {orders_data.get('status')}")