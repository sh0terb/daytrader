#!/usr/bin/env python3
import json
import os
from datetime import datetime, timezone

# Read state files
with open('state/current_state.json', 'r') as f:
    current_state = json.load(f)

with open('state/active_watchlist.json', 'r') as f:
    watchlist = json.load(f)

with open('state/news_feed.json', 'r') as f:
    news = json.load(f)

# Extract key data
positions = current_state.get('positions', [])
crypto_portfolio = current_state.get('crypto', {})
market_context = current_state.get('market_context', {})

# Print summary
print(f"=== STATE SUMMARY ===")
print(f"Positions: {len(positions)}")
print(f"Crypto holdings: {len(crypto_portfolio.get('holdings', []))}")
print(f"Market regime: {market_context.get('regime', 'unknown')}")
print(f"VIX: {market_context.get('vix', 'N/A')}")
print(f"SPY trend: {market_context.get('spy_trend', 'unknown')}")

# List positions
print(f"\n=== CURRENT POSITIONS ===")
for p in positions[:10]:
    symbol = p.get('symbol', 'UNKNOWN')
    qty = p.get('quantity', 0)
    entry = p.get('avg_entry_price', 0)
    current = p.get('current_price', 0)
    pl = p.get('unrealized_pl', 0)
    pl_pct = p.get('unrealized_plpc', 0) * 100 if p.get('unrealized_plpc') else 0
    print(f"  {symbol}: {qty} shares, Entry: ${entry:.2f}, Current: ${current:.2f}, P/L: ${pl:.2f} ({pl_pct:.1f}%)")

# List crypto holdings
print(f"\n=== CRYPTO HOLDINGS ===")
for h in crypto_portfolio.get('holdings', [])[:10]:
    symbol = h.get('symbol', 'UNKNOWN')
    qty = h.get('quantity', 0)
    value = h.get('value_usd', 0)
    print(f"  {symbol}: {qty:.6f} (${value:.2f})")

# Generate signals
crypto_signals = []
stock_signals = []

# Check for signals based on positions
for p in positions:
    symbol = p.get('symbol', '')
    pl_pct = p.get('unrealized_plpc', 0)
    
    # Stop loss check
    if pl_pct < -0.05:  # 5% loss
        stock_signals.append({
            'type': 'SELL',
            'symbol': symbol,
            'reason': f'Stop loss triggered at {pl_pct*100:.1f}%',
            'priority': 'HIGH',
            'quantity': p.get('quantity', 0)
        })
    # Take profit check
    elif pl_pct > 0.15:  # 15% gain
        stock_signals.append({
            'type': 'SELL',
            'symbol': symbol,
            'reason': f'Take profit at {pl_pct*100:.1f}%',
            'priority': 'MEDIUM',
            'quantity': p.get('quantity', 0)
        })

# Save signals
with open('state/crypto_signals.json', 'w') as f:
    json.dump(crypto_signals, f, indent=2)

with open('state/stock_signals.json', 'w') as f:
    json.dump(stock_signals, f, indent=2)

print(f"\n=== GENERATED SIGNALS ===")
print(f"Stock signals: {len(stock_signals)}")
for s in stock_signals:
    print(f"  {s['type']} {s['symbol']}: {s['reason']}")

print(f"Crypto signals: {len(crypto_signals)}")

# Check news
print(f"\n=== RECENT NEWS ({len(news)} items) ===")
for n in news[:3]:
    print(f"  - {n.get('headline', 'No headline')[:80]}")

print("\n=== PROCESSING COMPLETE ===")