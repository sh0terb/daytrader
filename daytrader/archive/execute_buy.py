#!/usr/bin/env python3
"""Execute a buy order for SPY."""

from dotenv import load_dotenv
load_dotenv()  # Load .env file

import os
import requests

# Get credentials from environment
api_key = os.getenv('ALPACA_API_KEY')
secret_key = os.getenv('ALPACA_SECRET_KEY')

print(f"API Key: {api_key[:10]}..." if api_key else "API Key: NOT SET")
print(f"Secret Key: {secret_key[:10]}..." if secret_key else "Secret Key: NOT SET")

# Alpaca paper trading API
base_url = "https://paper-api.alpaca.markets"

headers = {
    "APCA-API-KEY-ID": api_key,
    "APCA-API-SECRET-KEY": secret_key
}

# Check account first
print("\n=== Checking Account ===")
account_resp = requests.get(f"{base_url}/v2/account", headers=headers)
print(f"Account Status: {account_resp.status_code}")
if account_resp.status_code == 200:
    account = account_resp.json()
    print(f"Buying Power: ${account.get('buying_power', 'N/A')}")
    print(f"Cash: ${account.get('cash', 'N/A')}")
else:
    print(f"Error: {account_resp.text}")
    exit(1)

# Get current price for SPY
print("\n=== Getting SPY Price ===")
quote_resp = requests.get(
    f"{base_url}/v2/stocks/SPY/quotes/latest",
    headers=headers
)
print(f"Quote Status: {quote_resp.status_code}")
if quote_resp.status_code == 200:
    quote = quote_resp.json()
    bid = quote.get('bid_price', 0)
    ask = quote.get('ask_price', 0)
    print(f"Bid: ${bid}, Ask: ${ask}")
    current_price = (bid + ask) / 2 if bid and ask else 572.0  # fallback
else:
    print(f"Quote Error: {quote_resp.text}")
    current_price = 572.0  # fallback

# Execute buy order
print("\n=== Placing Buy Order ===")
order_data = {
    "symbol": "SPY",
    "qty": "1",
    "side": "buy",
    "type": "market",
    "time_in_force": "day"
}

order_resp = requests.post(
    f"{base_url}/v2/orders",
    headers=headers,
    json=order_data
)
print(f"Order Status: {order_resp.status_code}")
if order_resp.status_code in [200, 201]:
    order = order_resp.json()
    print(f"Order ID: {order.get('id', 'N/A')}")
    print(f"Status: {order.get('status', 'N/A')}")
    print(f"Symbol: {order.get('symbol', 'N/A')}")
    print(f"Qty: {order.get('qty', 'N/A')}")
    print(f"Side: {order.get('side', 'N/A')}")
    print(f"Type: {order.get('type', 'N/A')}")
    print(f"Created: {order.get('created_at', 'N/A')}")
else:
    print(f"Order Error: {order_resp.text}")