#!/usr/bin/env python3
"""
Dynamic Asset Discovery — Alpaca Screener API
==============================================
Fetches top crypto and stock gainers/losers via Alpaca's Screener API,
merges with a core watchlist and current positions, and writes the
active watchlist to state/active_watchlist.json.

Called by run_quant.sh before update_momentum.py so the momentum
calculator always processes the most relevant assets.

Usage:
    python3 scripts/scan_movers.py
"""

import os
import json
import requests
from datetime import datetime, timezone
from pathlib import Path
from dotenv import load_dotenv

load_dotenv('/home/sh0ter/.openclaw/workspace/daytrader/.env')

STATE_DIR = Path('/home/sh0ter/.openclaw/workspace/daytrader/state')
WATCHLIST_FILE = STATE_DIR / 'active_watchlist.json'
STATE_FILE = STATE_DIR / 'current_state.json'

API_KEY = os.getenv('ALPACA_API_KEY')
API_SECRET = os.getenv('ALPACA_SECRET_KEY')
DATA_URL = 'https://data.alpaca.markets'
BASE_URL = 'https://paper-api.alpaca.markets/v2'

HEADERS = {
    'APCA-API-KEY-ID': API_KEY,
    'APCA-API-SECRET-KEY': API_SECRET,
}

# Core watchlist — always tracked regardless of screener results
CORE_CRYPTO = [
    'BTC/USD', 'ETH/USD', 'SOL/USD', 'DOT/USD', 'ARB/USD', 'DOGE/USD',
]
CORE_STOCKS = [
    'SPY', 'QQQ', 'NVDA', 'TSLA', 'AAPL',
]


def api_get(url, params=None):
    """Simple GET with error handling."""
    try:
        r = requests.get(url, headers=HEADERS, params=params, timeout=15)
        r.raise_for_status()
        return r.json()
    except Exception as e:
        print(f'  ⚠ API error {url}: {e}')
        return None


def get_top_movers(market_type='crypto', top=20):
    """
    Fetch top gainers and losers from Alpaca Screener API.
    market_type: 'crypto' or 'stocks'
    Returns {'gainers': [...], 'losers': [...]}
    """
    data = api_get(
        f'{DATA_URL}/v1beta1/screener/{market_type}/movers',
        params={'top': top}
    )
    if not data:
        return {'gainers': [], 'losers': []}
    return {
        'gainers': data.get('gainers', []),
        'losers': data.get('losers', []),
    }


def get_current_positions():
    """Get symbols of currently held positions."""
    data = api_get(f'{BASE_URL}/positions')
    if not data or not isinstance(data, list):
        return []
    return [p.get('symbol', '') for p in data]


def is_market_open():
    """Check Alpaca clock."""
    data = api_get(f'{BASE_URL}/clock')
    if data:
        return data.get('is_open', False)
    return False


def build_watchlist():
    """Build merged dynamic watchlist."""
    print('🔍 Scanning for top market movers...')

    market_open = is_market_open()
    print(f'  Market: {"OPEN" if market_open else "CLOSED"}')

    # ── Crypto movers (always) ──────────────────────────────────
    crypto_movers = get_top_movers('crypto', top=20)
    crypto_gainer_symbols = []
    crypto_loser_symbols = []

    for g in crypto_movers.get('gainers', []):
        sym = g.get('symbol', '')
        if sym and '/' in sym:
            crypto_gainer_symbols.append(sym)
    for l in crypto_movers.get('losers', []):
        sym = l.get('symbol', '')
        if sym and '/' in sym:
            crypto_loser_symbols.append(sym)

    print(f'  Crypto gainers: {len(crypto_gainer_symbols)} | losers: {len(crypto_loser_symbols)}')

    # ── Stock movers (market hours only, but still useful overnight) ──
    stock_movers = get_top_movers('stocks', top=20)
    stock_gainer_symbols = []
    stock_loser_symbols = []

    for g in stock_movers.get('gainers', []):
        sym = g.get('symbol', '')
        if sym:
            stock_gainer_symbols.append(sym)
    for l in stock_movers.get('losers', []):
        sym = l.get('symbol', '')
        if sym:
            stock_loser_symbols.append(sym)

    print(f'  Stock gainers: {len(stock_gainer_symbols)} | losers: {len(stock_loser_symbols)}')

    # ── Merge with core lists + positions ───────────────────────
    positions = get_current_positions()
    print(f'  Current positions: {positions}')

    # De-duplicate while preserving order
    crypto_all = list(dict.fromkeys(
        CORE_CRYPTO
        + crypto_gainer_symbols
        + crypto_loser_symbols
        + [p for p in positions if 'USD' in p]  # crypto positions use e.g. BTCUSD
    ))

    # Convert position symbols to slash format for consistency
    crypto_all_slash = []
    for s in crypto_all:
        if '/' not in s and s.endswith('USD'):
            s = s[:-3] + '/USD'
        crypto_all_slash.append(s)
    crypto_all = list(dict.fromkeys(crypto_all_slash))

    stock_all = list(dict.fromkeys(
        CORE_STOCKS
        + stock_gainer_symbols
        + stock_loser_symbols
        + [p for p in positions if 'USD' not in p]  # stock positions
    ))

    # ── Build output ────────────────────────────────────────────
    watchlist = {
        'timestamp': datetime.now(timezone.utc).isoformat(),
        'market_open': market_open,
        'crypto': {
            'symbols': crypto_all,
            'count': len(crypto_all),
            'movers': {
                'gainers': [
                    {'symbol': g.get('symbol'), 'change_pct': g.get('percent_change', 0),
                     'price': g.get('price', 0), 'volume': g.get('volume', 0)}
                    for g in crypto_movers.get('gainers', [])[:10]
                ],
                'losers': [
                    {'symbol': l.get('symbol'), 'change_pct': l.get('percent_change', 0),
                     'price': l.get('price', 0), 'volume': l.get('volume', 0)}
                    for l in crypto_movers.get('losers', [])[:10]
                ],
            }
        },
        'stocks': {
            'symbols': stock_all,
            'count': len(stock_all),
            'movers': {
                'gainers': [
                    {'symbol': g.get('symbol'), 'change_pct': g.get('percent_change', 0),
                     'price': g.get('price', 0), 'volume': g.get('volume', 0)}
                    for g in stock_movers.get('gainers', [])[:10]
                ],
                'losers': [
                    {'symbol': l.get('symbol'), 'change_pct': l.get('percent_change', 0),
                     'price': l.get('price', 0), 'volume': l.get('volume', 0)}
                    for l in stock_movers.get('losers', [])[:10]
                ],
            }
        }
    }

    # Write watchlist
    STATE_DIR.mkdir(parents=True, exist_ok=True)
    with open(WATCHLIST_FILE, 'w') as f:
        json.dump(watchlist, f, indent=2)

    print(f'\n✅ Active watchlist written: {len(crypto_all)} crypto, {len(stock_all)} stocks')
    print(f'   Top crypto gainers: {", ".join(s.get("symbol","") for s in watchlist["crypto"]["movers"]["gainers"][:5])}')
    print(f'   Top stock gainers:  {", ".join(s.get("symbol","") for s in watchlist["stocks"]["movers"]["gainers"][:5])}')

    return watchlist


if __name__ == '__main__':
    build_watchlist()
