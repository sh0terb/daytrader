#!/usr/bin/env python3
"""
State Momentum Updater
Updates current_state.json with momentum indicators and scalp opportunities.

This script is called by the Researcher agent during heartbeat to populate:
- momentum_15m and momentum_1h for each asset
- scalp_opportunities list
- market_status field
"""

import os
import json
import requests
from datetime import datetime, timezone
from pathlib import Path
from dotenv import load_dotenv
import sys

load_dotenv('/home/sh0ter/.openclaw/workspace/daytrader/.env')

STATE_DIR = Path('/home/sh0ter/.openclaw/workspace/daytrader/state')
STATE_FILE = STATE_DIR / 'current_state.json'
SIGNALS_FILE = STATE_DIR / 'crypto_signals.json'
WATCHLIST_FILE = STATE_DIR / 'active_watchlist.json'

API_KEY = os.getenv('ALPACA_API_KEY')
API_SECRET = os.getenv('ALPACA_SECRET_KEY')
BASE_URL = 'https://paper-api.alpaca.markets/v2'

HEADERS = {
    'APCA-API-KEY-ID': API_KEY,
    'APCA-API-SECRET-KEY': API_SECRET
}

# Fallback static lists (used if active_watchlist.json is missing/stale)
DEFAULT_CRYPTO_ASSETS = [
    'BTC/USD', 'ETH/USD', 'SOL/USD', 'DOT/USD', 'ARB/USD', 'DOGE/USD',
    'XRP/USD', 'ADA/USD', 'AVAX/USD', 'LINK/USD', 'MATIC/USD', 'LTC/USD',
]
DEFAULT_STOCK_ASSETS = ['SPY', 'QQQ', 'TSLA', 'NVDA', 'AAPL', 'CVX', 'PLTR', 'META', 'AMD']


def load_dynamic_watchlist():
    """Load watchlist from active_watchlist.json (produced by scan_movers.py).
    Falls back to defaults if file is missing or stale (>2 hours)."""
    try:
        if WATCHLIST_FILE.exists():
            with open(WATCHLIST_FILE) as f:
                wl = json.load(f)
            # Check staleness — if older than 2h, still usable but warn
            ts = wl.get('timestamp', '')
            if ts:
                age = (datetime.now(timezone.utc) - datetime.fromisoformat(ts.replace('Z', '+00:00'))).total_seconds()
                if age > 7200:
                    print(f'  ⚠ Watchlist is {age/3600:.1f}h old — using it but consider re-running scan_movers.py')
            crypto = wl.get('crypto', {}).get('symbols', DEFAULT_CRYPTO_ASSETS)
            stocks = wl.get('stocks', {}).get('symbols', DEFAULT_STOCK_ASSETS)
            print(f'  📋 Dynamic watchlist: {len(crypto)} crypto, {len(stocks)} stocks')
            return crypto, stocks
    except Exception as e:
        print(f'  ⚠ Failed to load active_watchlist.json: {e}')
    print(f'  📋 Using default watchlist: {len(DEFAULT_CRYPTO_ASSETS)} crypto, {len(DEFAULT_STOCK_ASSETS)} stocks')
    return DEFAULT_CRYPTO_ASSETS, DEFAULT_STOCK_ASSETS


def get_crypto_prices():
    """Fetch current crypto prices from Alpaca Data API."""
    prices = {}
    
    # Use Alpaca Data API (v1beta3) for crypto quotes
    DATA_URL = 'https://data.alpaca.markets/v1beta3/crypto/us'
    
    try:
        # Get quotes for all tracked cryptos
        crypto_syms, _ = load_dynamic_watchlist()
        symbols_str = ','.join(crypto_syms)
        resp = requests.get(
            f'{DATA_URL}/latest/quotes',
            headers=HEADERS,
            params={'symbols': symbols_str}
        )
        
        if resp.status_code == 200:
            data = resp.json()
            quotes = data.get('quotes', {})
            for symbol, quote in quotes.items():
                # Mid-price = average of ask and bid
                mid_price = (quote['ap'] + quote['bp']) / 2
                prices[symbol.replace('/', '')] = {
                    'price': mid_price,
                    'ask': quote['ap'],
                    'bid': quote['bp'],
                    'symbol': symbol.replace('/', '')
                }
        else:
            print(f"Quote API error: {resp.status_code}")
            
        # Also get positions for current holdings
        pos_resp = requests.get(f'{BASE_URL}/positions', headers=HEADERS)
        if pos_resp.status_code == 200:
            positions = pos_resp.json()
            for pos in positions:
                sym = pos['symbol']
                if sym not in prices:
                    prices[sym] = {
                        'price': float(pos['current_price']),
                        'symbol': sym
                    }
    except Exception as e:
        print(f"Error fetching prices: {e}")
    
    return prices


def calculate_momentum(symbol: str) -> dict:
    """
    Calculate momentum indicators using Alpaca Data API bars.
    
    Returns momentum_15m, momentum_1h, and price.
    """
    DATA_URL = 'https://data.alpaca.markets/v1beta3/crypto/us'
    
    try:
        # Get last 12 5-min bars (1 hour)
        resp = requests.get(
            f'{DATA_URL}/bars',
            headers=HEADERS,
            params={
                'symbols': symbol,
                'timeframe': '5Min',
                'limit': 12
            }
        )
        
        if resp.status_code == 200:
            data = resp.json()
            bar_list = data.get('bars', {}).get(symbol, [])
            
            if bar_list and len(bar_list) >= 3:
                bars = sorted(bar_list, key=lambda x: x['t'])
                
                current_price = bars[-1]['c']
                price_15m = bars[-3]['c'] if len(bars) >= 3 else bars[0]['c']
                price_1h = bars[0]['c']
                
                momentum_15m = ((current_price - price_15m) / price_15m) * 100
                momentum_1h = ((current_price - price_1h) / price_1h) * 100
                
                return {
                    'price': current_price,
                    'momentum_15m': round(momentum_15m, 2),
                    'momentum_1h': round(momentum_1h, 2)
                }
    except Exception as e:
        print(f"Error calculating momentum for {symbol}: {e}")
    
    return {
        'price': 0.0,
        'momentum_15m': 0.0,
        'momentum_1h': 0.0
    }


def detect_scalp_opportunities(prices: dict, positions: dict) -> list:
    """
    Detect scalp opportunities based on momentum.
    
    Scalp opportunity if:
    - 15m change > 0.5% AND direction clear
    - OR 1h change > 1% AND momentum sustained
    - OR volume spike + news catalyst
    """
    opportunities = []
    
    for symbol, data in prices.items():
        momentum = data.get('momentum', {})
        momentum_15m = momentum.get('momentum_15m', 0)
        momentum_1h = momentum.get('momentum_1h', 0)
        
        # Check scalp criteria
        if abs(momentum_15m) > 0.5:
            opportunities.append({
                'symbol': symbol,
                'type': 'scalp',
                'direction': 'LONG' if momentum_15m > 0 else 'SHORT',
                'momentum_15m': momentum_15m,
                'momentum_1h': momentum_1h,
                'confidence': min(70, 50 + abs(momentum_15m) * 10),
                'status': 'DETECTED'
            })
        elif abs(momentum_1h) > 1.0:
            opportunities.append({
                'symbol': symbol,
                'type': 'scalp',
                'direction': 'LONG' if momentum_1h > 0 else 'SHORT',
                'momentum_15m': momentum_15m,
                'momentum_1h': momentum_1h,
                'confidence': min(70, 50 + abs(momentum_1h) * 5),
                'status': 'DETECTED'
            })
    
    return opportunities


def get_market_status() -> str:
    """Determine if market is open or closed."""
    now = datetime.now(timezone.utc)
    hour_utc = now.hour
    
    # US market hours: 9:30 AM - 4:00 PM ET = 14:30 - 21:00 UTC
    # Overnight = after 21:00 UTC or before 14:30 UTC
    
    if 14 <= hour_utc <= 21:
        return 'OPEN'
    else:
        return 'OVERNIGHT'


def update_state_with_momentum():
    """Main function to update state file with momentum data."""
    
    # Read current state
    try:
        with open(STATE_FILE, 'r') as f:
            state = json.load(f)
    except FileNotFoundError:
        print(f"State file not found: {STATE_FILE}")
        return
    
    # Get current prices
    prices = get_crypto_prices()
    
    # Load dynamic watchlist
    crypto_symbols, _stock_symbols = load_dynamic_watchlist()
    
    # Calculate momentum for all watched crypto
    momentum_data = {}
    for symbol in crypto_symbols:
        sym = symbol.replace('/', '')
        momentum_data[sym] = calculate_momentum(symbol)
        print(f"{sym}: ${momentum_data[sym]['price']:.2f} | 15m: {momentum_data[sym]['momentum_15m']:+.2f}% | 1h: {momentum_data[sym]['momentum_1h']:+.2f}%")
    
    # Update markets section
    if 'markets' not in state:
        state['markets'] = {'crypto': {}, 'stocks': {}}
    
    for sym, data in momentum_data.items():
        state['markets']['crypto'][sym] = {
            'price': data['price'],
            'momentum_15m': data['momentum_15m'],
            'momentum_1h': data['momentum_1h']
        }
    
    # Add prices for other assets without momentum
    for sym, data in prices.items():
        if sym not in momentum_data:
            state['markets']['crypto'][sym] = {
                'price': data['price'],
                'momentum_15m': 0.0,
                'momentum_1h': 0.0
            }
    
    # Update positions with price and momentum
    for sym, pos in state.get('positions', {}).items():
        if sym in momentum_data:
            pos['current_price'] = momentum_data[sym]['price']
            pos['momentum_15m'] = momentum_data[sym]['momentum_15m']
            pos['momentum_1h'] = momentum_data[sym]['momentum_1h']
            # Update unrealized PnL
            entry_price = pos.get('entry_price', 0)
            if entry_price and pos['current_price']:
                pnl_pct = ((pos['current_price'] - entry_price) / entry_price)
                pos['unrealized_pnl_pct'] = pnl_pct
        elif sym in prices:
            pos['current_price'] = prices[sym]['price']
            pos['momentum_15m'] = 0.0
            pos['momentum_1h'] = 0.0
    
    # Detect scalp opportunities
    scalp_opps = []
    for sym, data in momentum_data.items():
        if data['price'] > 0:
            if abs(data['momentum_15m']) > 0.5:
                scalp_opps.append({
                    'symbol': sym,
                    'type': 'SCALP',
                    'direction': 'LONG' if data['momentum_15m'] > 0 else 'SHORT',
                    'momentum_15m': data['momentum_15m'],
                    'momentum_1h': data['momentum_1h'],
                    'confidence': min(70, 55 + int(abs(data['momentum_15m']) * 10)),
                    'price': data['price']
                })
            elif abs(data['momentum_1h']) > 1.0:
                scalp_opps.append({
                    'symbol': sym,
                    'type': 'SCALP',
                    'direction': 'LONG' if data['momentum_1h'] > 0 else 'SHORT',
                    'momentum_15m': data['momentum_15m'],
                    'momentum_1h': data['momentum_1h'],
                    'confidence': min(70, 55 + int(abs(data['momentum_1h']) * 5)),
                    'price': data['price']
                })
    
    state['scalp_opportunities'] = scalp_opps
    state['market_status'] = get_market_status()
    state['timestamp'] = datetime.now(timezone.utc).isoformat()
    
    # Write updated state
    with open(STATE_FILE, 'w') as f:
        json.dump(state, f, indent=2)
    
    print(f"\nUpdated state with:")
    print(f"  - {len(prices)} price updates")
    print(f"  - {len(momentum_data)} momentum calculations")
    print(f"  - {len(scalp_opps)} scalp opportunities")
    print(f"  - Market status: {state['market_status']}")
    
    return state


def main():
    """CLI entry point."""
    state = update_state_with_momentum()
    
    if state:
        print("\n=== UPDATED STATE ===")
        print(f"Equity: ${state['account']['equity']:.2f}")
        print(f"Cash: ${state['account']['cash']:.2f}")
        print(f"Market Status: {state['market_status']}")
        print(f"\nScalp Opportunities: {len(state['scalp_opportunities'])}")
        for opp in state['scalp_opportunities']:
            print(f"  {opp['symbol']}: {opp['direction']} @ {opp['confidence']}%")


if __name__ == '__main__':
    main()