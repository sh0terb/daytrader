#!/usr/bin/env python3
import os
import requests
from datetime import datetime

# Alpaca credentials
APCA_API_KEY_ID = os.environ.get('APCA_API_KEY_ID')
APCA_API_SECRET_KEY = os.environ.get('APCA_API_SECRET_KEY')
BASE_URL = 'https://paper-api.alpaca.markets'

headers = {
    'APCA-API-KEY-ID': APCA_API_KEY_ID,
    'APCA-API-SECRET-KEY': APCA_API_SECRET_KEY
}

try:
    # Get account info
    account_url = f'{BASE_URL}/v2/account'
    account_resp = requests.get(account_url, headers=headers)
    
    # Get positions
    positions_url = f'{BASE_URL}/v2/positions'
    positions_resp = requests.get(positions_url, headers=headers)
    
    # Get open orders
    orders_url = f'{BASE_URL}/v2/orders?status=open'
    orders_resp = requests.get(orders_url, headers=headers)
    
    print('=== ACCOUNT ===')
    if account_resp.status_code == 200:
        account = account_resp.json()
        print(f"Status: {account.get('status')}")
        print(f"Cash: ${account.get('cash', 0)}")
        print(f"Portfolio Value: ${account.get('portfolio_value', 0)}")
        print(f"Buying Power: ${account.get('buying_power', 0)}")
    else:
        print(f'Error: {account_resp.status_code}')
        print(account_resp.text)
    
    print('\n=== POSITIONS ===')
    if positions_resp.status_code == 200:
        positions = positions_resp.json()
        print(f'Number of positions: {len(positions)}')
        for pos in positions:
            symbol = pos.get('symbol')
            qty = pos.get('qty')
            avg_price = float(pos.get('avg_entry_price', 0))
            current_price = float(pos.get('current_price', 0))
            unrealized_pl = float(pos.get('unrealized_pl', 0))
            unrealized_plpc = float(pos.get('unrealized_plpc', 0)) * 100
            print(f"{symbol}: {qty} @ ${avg_price:.4f} | Current: ${current_price:.4f} | PnL: ${unrealized_pl:.2f} ({unrealized_plpc:.2f}%)")
    else:
        print(f'Error: {positions_resp.status_code}')
        print(positions_resp.text)
    
    print('\n=== OPEN ORDERS ===')
    if orders_resp.status_code == 200:
        orders = orders_resp.json()
        print(f'Number of open orders: {len(orders)}')
        for order in orders:
            print(f"{order.get('symbol')} | {order.get('side')} | {order.get('type')} | Qty: {order.get('qty')} | Status: {order.get('status')}")
    else:
        print(f'Error: {orders_resp.status_code}')
        print(orders_resp.text)

except Exception as e:
    print(f"Error: {e}")
    import traceback
    traceback.print_exc()