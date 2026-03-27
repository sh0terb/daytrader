#!/usr/bin/env python3
"""
News Feed Fetcher — Free API Sources
=====================================
Fetches market news from free APIs (no web_search needed):
  - Alpaca News API (already have credentials)
  - CoinGecko trending (no key needed)

Writes results to state/news_feed.json for agents to read.

Usage:
    python3 scripts/fetch_news.py
"""

import os
import json
import requests
from datetime import datetime, timezone, timedelta
from pathlib import Path
from dotenv import load_dotenv

load_dotenv('/home/sh0ter/.openclaw/workspace/daytrader/.env')

STATE_DIR = Path('/home/sh0ter/.openclaw/workspace/daytrader/state')
NEWS_FILE = STATE_DIR / 'news_feed.json'

API_KEY = os.getenv('ALPACA_API_KEY')
API_SECRET = os.getenv('ALPACA_SECRET_KEY')

ALPACA_HEADERS = {
    'APCA-API-KEY-ID': API_KEY,
    'APCA-API-SECRET-KEY': API_SECRET,
}


def fetch_alpaca_news(symbols=None, limit=15):
    """
    Fetch news from Alpaca News API.
    Free with trading account — no extra quota needed.
    """
    url = 'https://data.alpaca.markets/v1beta1/news'
    params = {'limit': limit, 'sort': 'desc'}
    if symbols:
        params['symbols'] = ','.join(symbols)

    try:
        r = requests.get(url, headers=ALPACA_HEADERS, params=params, timeout=15)
        r.raise_for_status()
        data = r.json()
        articles = []
        for item in data.get('news', []):
            articles.append({
                'source': 'alpaca',
                'headline': item.get('headline', ''),
                'summary': item.get('summary', '')[:200],
                'symbols': item.get('symbols', []),
                'url': item.get('url', ''),
                'created_at': item.get('created_at', ''),
                'author': item.get('author', ''),
            })
        return articles
    except Exception as e:
        print(f'  ⚠ Alpaca News error: {e}')
        return []


def fetch_coingecko_trending():
    """
    Fetch trending coins from CoinGecko (free, no key needed).
    Rate limit: 10-30 calls/min on free tier.
    """
    url = 'https://api.coingecko.com/api/v3/search/trending'
    try:
        r = requests.get(url, timeout=15, headers={'Accept': 'application/json'})
        r.raise_for_status()
        data = r.json()
        trending = []
        for coin_wrapper in data.get('coins', []):
            coin = coin_wrapper.get('item', {})
            trending.append({
                'name': coin.get('name', ''),
                'symbol': coin.get('symbol', ''),
                'market_cap_rank': coin.get('market_cap_rank'),
                'price_btc': coin.get('price_btc', 0),
                'score': coin.get('score', 0),
            })
        return trending
    except Exception as e:
        print(f'  ⚠ CoinGecko trending error: {e}')
        return []


def fetch_coingecko_market_overview():
    """
    Fetch global crypto market data from CoinGecko (free).
    """
    url = 'https://api.coingecko.com/api/v3/global'
    try:
        r = requests.get(url, timeout=15, headers={'Accept': 'application/json'})
        r.raise_for_status()
        data = r.json().get('data', {})
        return {
            'total_market_cap_usd': data.get('total_market_cap', {}).get('usd', 0),
            'total_volume_24h_usd': data.get('total_volume', {}).get('usd', 0),
            'market_cap_change_24h_pct': data.get('market_cap_change_percentage_24h_usd', 0),
            'btc_dominance': data.get('market_cap_percentage', {}).get('btc', 0),
            'eth_dominance': data.get('market_cap_percentage', {}).get('eth', 0),
            'active_cryptocurrencies': data.get('active_cryptocurrencies', 0),
        }
    except Exception as e:
        print(f'  ⚠ CoinGecko global error: {e}')
        return {}


def build_news_feed():
    """Build combined news feed from all free sources."""
    print('📰 Fetching news from free APIs...')

    # Alpaca news — general market
    print('  → Alpaca News (general)...')
    general_news = fetch_alpaca_news(limit=10)
    print(f'    {len(general_news)} articles')

    # Alpaca news — crypto-specific
    print('  → Alpaca News (crypto)...')
    crypto_news = fetch_alpaca_news(
        symbols=['BTCUSD', 'ETHUSD', 'SOLUSD', 'DOGEUSD'],
        limit=10
    )
    print(f'    {len(crypto_news)} articles')

    # CoinGecko trending
    print('  → CoinGecko trending...')
    trending = fetch_coingecko_trending()
    print(f'    {len(trending)} trending coins')

    # CoinGecko market overview
    print('  → CoinGecko market overview...')
    market_overview = fetch_coingecko_market_overview()

    # Deduplicate news by headline
    seen = set()
    all_news = []
    for article in general_news + crypto_news:
        headline = article.get('headline', '')
        if headline and headline not in seen:
            seen.add(headline)
            all_news.append(article)

    feed = {
        'timestamp': datetime.now(timezone.utc).isoformat(),
        'source_status': {
            'alpaca_news': 'ok' if general_news or crypto_news else 'failed',
            'coingecko_trending': 'ok' if trending else 'failed',
            'coingecko_global': 'ok' if market_overview else 'failed',
        },
        'news': all_news[:20],
        'trending_crypto': trending[:10],
        'market_overview': market_overview,
        'headlines_summary': [a['headline'] for a in all_news[:5]],
    }

    STATE_DIR.mkdir(parents=True, exist_ok=True)
    with open(NEWS_FILE, 'w') as f:
        json.dump(feed, f, indent=2)

    print(f'\n✅ News feed written: {len(all_news)} articles, {len(trending)} trending')
    if all_news:
        print(f'   Top headline: {all_news[0]["headline"][:80]}...')
    if trending:
        print(f'   Trending: {", ".join(t["symbol"] for t in trending[:5])}')

    return feed


if __name__ == '__main__':
    build_news_feed()
