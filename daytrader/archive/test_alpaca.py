#!/usr/bin/env python3
"""Test Alpaca API connection"""

import os
import sys
from dotenv import load_dotenv

# Load environment variables
load_dotenv(os.path.expanduser("~/.openclaw/workspace/daytrader/.env"))

# Alpaca imports
try:
    from alpaca_trade_api import REST
except ImportError:
    print("❌ alpaca-trade-api not properly installed")
    sys.exit(1)

def test_connection():
    """Test Alpaca paper trading connection"""
    api_key = os.getenv("ALPACA_API_KEY")
    secret_key = os.getenv("ALPACA_SECRET_KEY")
    base_url = os.getenv("ALPACA_BASE_URL", "https://paper-api.alpaca.markets")
    
    if not api_key or not secret_key:
        print("❌ API keys not found in environment")
        return False
    
    print(f"API Key: {api_key[:10]}...")
    print(f"Base URL: {base_url}")
    
    try:
        # Initialize client
        api = REST(key_id=api_key, secret_key=secret_key, base_url=base_url)
        
        # Get account info
        account = api.get_account()
        
        print("\n��� Successfully connected to Alpaca!")
        print(f"   Account ID: {account.id}")
        print(f"   Account Status: {account.status}")
        print(f"   Buying Power: ${float(account.buying_power):.2f}")
        print(f"   Cash: ${float(account.cash):.2f}")
        print(f"   Equity: ${float(account.equity):.2f}")
        
        # Get current positions
        positions = api.list_positions()
        print(f"   Open Positions: {len(positions)}")
        
        return True
        
    except Exception as e:
        print(f"\n❌ Connection failed: {e}")
        return False

if __name__ == "__main__":
    success = test_connection()
    sys.exit(0 if success else 1)
