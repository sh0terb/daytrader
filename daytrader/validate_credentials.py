#!/usr/bin/env python3
"""
Alpaca API Credential Validator
Tests if the API credentials in .env file are valid
"""

import os
import sys
from pathlib import Path
from dotenv import load_dotenv

try:
    from alpaca.trading.client import TradingClient
    from alpaca.data.historical import StockHistoricalDataClient
    from alpaca.common.exceptions import APIError
except ImportError:
    print("❌ Alpaca Python SDK not installed. Install with: pip install alpaca-py")
    sys.exit(1)

def validate_credentials():
    """Validate Alpaca API credentials"""
    
    # Load environment variables
    env_path = Path(__file__).parent / '.env'
    if not env_path.exists():
        print(f"❌ .env file not found at {env_path}")
        print("Please create a .env file with your Alpaca API credentials.")
        return False
    
    load_dotenv(env_path)
    
    # Get credentials
    api_key = os.getenv('ALPACA_API_KEY')
    secret_key = os.getenv('ALPACA_SECRET_KEY')
    base_url = os.getenv('ALPACA_BASE_URL', 'https://paper-api.alpaca.markets')
    
    # Check if credentials are set
    if not api_key or not secret_key:
        print("❌ ALPACA_API_KEY or ALPACA_SECRET_KEY not set in .env file")
        return False
    
    # Check if credentials are still placeholders
    if api_key == "PKYOURACTUALKEYHERE":
        print("❌ ALPACA_API_KEY is still set to placeholder value")
        print("   Please update it with your actual API key")
        return False
    
    if secret_key == "SKYOURACTUALSECRETHERE":
        print("❌ ALPACA_SECRET_KEY is still set to placeholder value")
        print("   Please update it with your actual API secret")
        return False
    
    print(f"🔑 API Key: {api_key[:8]}... (length: {len(api_key)})")
    print(f"🔒 Secret Key: {secret_key[:8]}... (length: {len(secret_key)})")
    print(f"🌐 Base URL: {base_url}")
    print()
    
    try:
        # Test Trading API
        print("📊 Testing Trading API connection...")
        trading_client = TradingClient(api_key, secret_key, paper=True)
        account = trading_client.get_account()
        print(f"✅ Trading API connection successful!")
        print(f"   Account ID: {account.id}")
        print(f"   Status: {account.status}")
        print(f"   Cash: ${float(account.cash):.2f}")
        print(f"   Buying Power: ${float(account.buying_power):.2f}")
        
        # Test Market Data API
        print()
        print("📈 Testing Market Data API connection...")
        data_client = StockHistoricalDataClient(api_key, secret_key)
        # Simple test - try to get a single bar
        from alpaca.data.requests import StockBarsRequest
        from alpaca.data.timeframe import TimeFrame
        from datetime import datetime, timedelta
        
        request = StockBarsRequest(
            symbol_or_symbols="AAPL",
            timeframe=TimeFrame.Day,
            start=datetime.now() - timedelta(days=5),
            end=datetime.now()
        )
        bars = data_client.get_stock_bars(request)
        print(f"✅ Market Data API connection successful!")
        print(f"   Retrieved {len(bars.df)} bars for AAPL")
        
        print()
        print("🎉 All API tests passed! Credentials are valid.")
        return True
        
    except APIError as e:
        print(f"❌ API Error: {e}")
        print(f"   Status Code: {e.status_code}")
        if e.status_code == 401:
            print("   🔐 Unauthorized: Invalid API credentials")
            print("   Please check your API key and secret")
        return False
    except Exception as e:
        print(f"❌ Unexpected error: {e}")
        return False

def main():
    """Main function"""
    print("=" * 60)
    print("Alpaca API Credential Validator")
    print("=" * 60)
    print()
    
    if validate_credentials():
        print()
        print("✅ Your credentials are valid and ready to use!")
        sys.exit(0)
    else:
        print()
        print("❌ Credential validation failed.")
        print()
        print("To fix this:")
        print("1. Get your API keys from https://alpaca.markets")
        print("2. Run: ./update_credentials.sh")
        print("   Or manually edit .env file:")
        print("   ALPACA_API_KEY=your_actual_key_here")
        print("   ALPACA_SECRET_KEY=your_actual_secret_here")
        sys.exit(1)

if __name__ == "__main__":
    main()