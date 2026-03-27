#!/usr/bin/env python3
"""
Continuous Trading Monitor
Checks prices and triggers alerts
"""

import json
import time
import requests
from datetime import datetime
from pathlib import Path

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
    """Get current crypto price from CoinGecko"""
    try:
        # Map common symbols to CoinGecko IDs
        id_map = {
            'BTC': 'bitcoin',
            'ETH': 'ethereum',
            'XRP': 'ripple',
            'SOL': 'solana',
            'ADA': 'cardano',
            'DOGE': 'dogecoin',
            'DOT': 'polkadot',
            'LINK': 'chainlink',
            'AVAX': 'avalanche-2',
            'XLM': 'stellar'
        }
        
        coin_id = id_map.get(symbol.upper(), symbol.lower())
        
        url = f"https://api.coingecko.com/api/v3/simple/price"
        params = {'ids': coin_id, 'vs_currencies': 'usd'}
        response = requests.get(url, params=params, timeout=10)
        data = response.json()
        
        if coin_id in data:
            return data[coin_id]['usd']
    except Exception as e:
        print(f"Error fetching {symbol}: {e}")
    return None

def get_stock_price(symbol):
    """Get current stock price from Twelve Data"""
    try:
        # Would need API key for real implementation
        # For now, return None to indicate we need manual check
        return None
    except Exception as e:
        print(f"Error fetching {symbol}: {e}")
    return None

def check_price_alerts():
    """Check if any price alerts should trigger"""
    alerts = load_json("price_alerts.json")
    signals = load_json("stock_signals.json")
    crypto_signals = load_json("crypto_signals.json")
    
    triggered = []
    
    # Check crypto alerts
    for signal in crypto_signals.get('signals', []):
        symbol = signal['symbol']
        entry = signal.get('entry_price')
        
        if entry and signal.get('action') == 'BUY':
            current = get_crypto_price(symbol.replace('/USD', ''))
            if current:
                # Check if price dropped below entry (good entry)
                if current <= entry * 0.99:  # 1% below entry
                    triggered.append({
                        'type': 'ENTRY_OPPORTUNITY',
                        'symbol': symbol,
                        'current': current,
                        'target_entry': entry,
                        'discount': ((entry - current) / entry) * 100
                    })
    
    return triggered

def main():
    print(f"Monitor started at {datetime.now()}")
    
    # Load current state
    state = load_json("current_state.json")
    print(f"Portfolio Value: ${state.get('total_value', 0):,.2f}")
    print(f"Cash: ${state.get('cash', 0):,.2f}")
    
    # Check alerts
    alerts = check_price_alerts()
    
    if alerts:
        print(f"\n🔔 {len(alerts)} ALERT(S) TRIGGERED!")
        for alert in alerts:
            print(f"  {alert['type']}: {alert['symbol']} @ ${alert['current']:.2f}")
    
    return alerts

if __name__ == "__main__":
    main()
