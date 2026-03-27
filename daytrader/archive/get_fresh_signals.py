#!/usr/bin/env python3
"""Generate fresh crypto signals and show current positions"""

import os
import json
import sys
import requests
from datetime import datetime
from pathlib import Path

# Add project root to path
PROJECT_ROOT = Path(__file__).parent
sys.path.insert(0, str(PROJECT_ROOT))

# Import the signals module
from signals.crypto_signals import CryptoSignalDetector

# Alpaca
from alpaca.trading.client import TradingClient
from alpaca.data.live.crypto import CryptoDataStream
from alpaca.data.historical.crypto import CryptoHistoricalDataClient
from alpaca.data.requests import CryptoBarsRequest
from alpaca.data.timeframe import TimeFrame

# Configuration
API_KEY = os.environ.get('ALPACA_API_KEY', 'PKR7VBG2TTPSL4G7JAHG')
API_SECRET = os.environ.get('ALPACA_SECRET_KEY', '7Kt0m4eTQfzlRz8gWa6pV9FxXf7nRz4mNvCvTjQn')
BASE_URL = 'https://paper-api.alpaca.markets'

def get_current_prices():
    """Get current crypto prices using CoinGecko free API"""
    import requests
    import time
    
    # CoinGecko symbol mapping
    symbol_map = {
        'BTC/USD': 'bitcoin',
        'ETH/USD': 'ethereum',
        'SOL/USD': 'solana',
        'DOGE/USD': 'dogecoin'
    }
    
    prices = {}
    
    # CoinGecko API (free tier - 10-30 calls/min)
    try:
        # Use simple price endpoint for multiple coins
        ids = ','.join([symbol_map[s] for s in ['BTC/USD', 'ETH/USD', 'SOL/USD', 'DOGE/USD']])
        url = f"https://api.coingecko.com/api/v3/simple/price?ids={ids}&vs_currencies=usd&include_last_updated_at=true"
        
        response = requests.get(url, timeout=10)
        if response.status_code == 200:
            data = response.json()
            for symbol, coin_id in symbol_map.items():
                if coin_id in data:
                    prices[symbol] = {
                        'price': float(data[coin_id]['usd']),
                        'timestamp': datetime.fromtimestamp(data[coin_id].get('last_updated_at', time.time())).isoformat()
                    }
                else:
                    print(f"No data for {symbol} ({coin_id})")
        else:
            print(f"CoinGecko API error: {response.status_code}")
            # Fallback to using position current prices
            print("Falling back to position prices...")
    except Exception as e:
        print(f"Error fetching from CoinGecko: {e}")
        print("Falling back to position prices...")
    
    # If we couldn't get all prices from CoinGecko, supplement with Alpaca positions
    if len(prices) < len(symbol_map):
        try:
            client = TradingClient(API_KEY, API_SECRET, paper=True)
            positions = client.get_all_positions()
            position_prices = {}
            for p in positions:
                symbol = p.symbol
                if hasattr(p, 'current_price') and p.current_price:
                    position_prices[symbol] = {
                        'price': float(p.current_price),
                        'timestamp': datetime.now().isoformat()
                    }
            # Merge position prices
            for symbol in symbol_map:
                if symbol not in prices and symbol in position_prices:
                    prices[symbol] = position_prices[symbol]
        except Exception as e:
            print(f"Error getting position prices: {e}")
    
    return prices

def get_positions():
    """Get current positions"""
    client = TradingClient(API_KEY, API_SECRET, paper=True)
    positions = client.get_all_positions()
    
    pos_data = []
    for p in positions:
        pos_data.append({
            'symbol': p.symbol,
            'qty': float(p.qty),
            'entry_price': float(p.avg_entry_price),
            'current_price': float(p.current_price),
            'pnl_pct': float(p.unrealized_plpc) * 100,
            'market_value': float(p.market_value)
        })
    
    return pos_data

def generate_signals():
    """Generate fresh crypto signals"""
    from datetime import datetime
    from signals.crypto_signals import CryptoPrice
    
    detector = CryptoSignalDetector()
    
    symbols = ['BTC/USD', 'ETH/USD', 'SOL/USD', 'DOGE/USD']
    signals = {}
    
    # Get current prices first
    prices = get_current_prices()
    
    for symbol in symbols:
        try:
            if symbol not in prices:
                signals[symbol] = {'error': 'No price data available'}
                continue
            
            price_data = prices[symbol]
            
            # Create CryptoPrice object
            current_price = CryptoPrice(
                symbol=symbol.replace('/', ''),
                price=price_data['price'],
                volume_24h=0,  # Not available from current data
                market_cap=0,  # Not available from current data
                high_24h=price_data['price'],
                low_24h=price_data['price'],
                price_change_24h=0,  # Not available
                price_change_7d=0,  # Not available
                timestamp=datetime.fromisoformat(price_data['timestamp'])
            )
            
            # Analyze
            analysis = detector.detect_signals(symbol.replace('/', ''), current_price)
            
            signals[symbol] = {
                'signal': 'BUY' if analysis.overall_direction == 'bullish' else
                          'SELL' if analysis.overall_direction == 'bearish' else 'HOLD',
                'confidence': analysis.overall_strength,
                'price': current_price.price,
                'indicators': {
                    'volatility': analysis.volatility,
                    'btc_correlation': analysis.correlation_with_btc,
                    'eth_correlation': analysis.correlation_with_eth
                },
                'reasoning': [s.description for s in analysis.signals] if analysis.signals else ['No significant signals detected']
            }
        except Exception as e:
            signals[symbol] = {'error': str(e)}
    
    return signals

def main():
    print("\n" + "="*70)
    print("   DAYTRADER AGENT - CRYPTO SIGNAL STATUS")
    print(f"   {datetime.now().strftime('%Y-%m-%d %H:%M:%S EST')}")
    print("="*70)
    
    # Get current positions
    print("\n📊 CURRENT POSITIONS:")
    print("-" * 50)
    try:
        positions = get_positions()
        if positions:
            for pos in positions:
                pnl_emoji = "🟢" if pos['pnl_pct'] > 0 else "🔴"
                print(f"  {pos['symbol']}: {pos['qty']} @ ${pos['entry_price']:.2f}")
                print(f"    Current: ${pos['current_price']:.2f} | PnL: {pnl_emoji} {pos['pnl_pct']:.2f}%")
                print(f"    Value: ${pos['market_value']:.2f}")
        else:
            print("  No open positions")
    except Exception as e:
        print(f"  Error: {e}")
    
    # Generate fresh signals
    print("\n" + "="*70)
    print("   FRESH SIGNALS:")
    print("-" * 50)
    
    try:
        signals = generate_signals()
        for symbol, data in signals.items():
            if 'error' in data:
                print(f"\n  {symbol}: ⚠️ Error - {data['error']}")
                continue
            
            signal = data.get('signal', 'HOLD')
            confidence = data.get('confidence', 0)
            price = data.get('price', 0)
            
            signal_emoji = {
                'BUY': '🟢',
                'SELL': '🔴',
                'HOLD': '⚪'
            }.get(signal, '⚪')
            
            print(f"\n  {symbol}:")
            print(f"    Price: ${price:.2f}")
            print(f"    Signal: {signal_emoji} {signal} (confidence: {confidence:.2%})")
            
            # Show indicators
            indicators = data.get('indicators', {})
            if indicators:
                print(f"    Indicators:")
                for ind, val in indicators.items():
                    if isinstance(val, float):
                        print(f"      {ind}: {val:.2f}")
                    else:
                        print(f"      {ind}: {val}")
            
            # Show reasoning
            reasoning = data.get('reasoning', [])
            if reasoning:
                print(f"    Reasoning:")
                for reason in reasoning:
                    print(f"      • {reason}")
    except Exception as e:
        print(f"  Error generating signals: {e}")
        import traceback
        traceback.print_exc()
    
    print("\n" + "="*70)
    print("   Signal storage saved to: crypto_signals.json")
    print("="*70 + "\n")

if __name__ == '__main__':
    main()