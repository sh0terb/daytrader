#!/usr/bin/env python3
"""Generate trading signals based on technical analysis."""

import json
import os
from datetime import datetime, timezone
from typing import Dict, List, Any

# Constants
RISK_LEVELS = ['low', 'medium', 'high']
CONFIDENCE_LEVELS = ['low', 'medium', 'high']


def load_json_file(filepath: str) -> Dict:
    """Load a JSON file."""
    try:
        with open(filepath, 'r') as f:
            return json.load(f)
    except Exception as e:
        print(f"Error loading {filepath}: {e}")
        return {}


def calculate_rsi(prices: List[float], period: int = 14) -> float:
    """Calculate RSI from price data."""
    if len(prices) < period + 1:
        return 50.0
    
    gains = []
    losses = []
    
    for i in range(1, len(prices)):
        change = prices[i] - prices[i-1]
        if change > 0:
            gains.append(change)
            losses.append(0)
        else:
            gains.append(0)
            losses.append(abs(change))
    
    if len(gains) < period:
        return 50.0
    
    avg_gain = sum(gains[-period:]) / period
    avg_loss = sum(losses[-period:]) / period
    
    if avg_loss == 0:
        return 100.0
    
    rs = avg_gain / avg_loss
    rsi = 100 - (100 / (1 + rs))
    return round(rsi, 2)


def calculate_macd(prices: List[float]) -> Dict[str, float]:
    """Calculate MACD from price data."""
    if len(prices) < 26:
        return {'macd': 0, 'signal': 0, 'histogram': 0}
    
    # Simple EMA approximation
    def ema(data: List[float], period: int) -> float:
        multiplier = 2 / (period + 1)
        ema_val = sum(data[:period]) / period
        for price in data[period:]:
            ema_val = (price - ema_val) * multiplier + ema_val
        return ema_val
    
    ema_12 = ema(prices, min(12, len(prices)))
    ema_26 = ema(prices, min(26, len(prices)))
    macd_line = ema_12 - ema_26
    
    # Signal line (9-period EMA of MACD)
    # For simplicity, use a basic approximation
    signal_line = macd_line * 0.8
    histogram = macd_line - signal_line
    
    return {
        'macd': round(macd_line, 4),
        'signal': round(signal_line, 4),
        'histogram': round(histogram, 4)
    }


def analyze_symbol(symbol: str, market_data: Dict, watchlist_info: Dict) -> Dict:
    """Analyze a symbol and generate a signal."""
    signal = {
        'symbol': symbol,
        'timestamp': datetime.now(timezone.utc).isoformat(),
        'action': 'hold',
        'confidence': 'medium',
        'risk': 'medium',
        'entry_price': None,
        'stop_loss': None,
        'take_profit': [],
        'analysis': [],
        'indicators': {}
    }
    
    # Extract price data
    current_price = market_data.get('price', 0)
    price_change_24h = market_data.get('price_change_24h', 0)
    price_change_pct = market_data.get('price_change_pct_24h', 0)
    volume_24h = market_data.get('volume_24h', 0)
    market_cap = market_data.get('market_cap', 0)
    
    # Get historical prices if available
    prices = market_data.get('prices', [current_price])
    if not prices:
        prices = [current_price]
    
    # Calculate indicators
    rsi = calculate_rsi(prices)
    macd = calculate_macd(prices)
    
    signal['indicators'] = {
        'rsi': rsi,
        'macd': macd,
        'current_price': current_price,
        'price_change_24h': price_change_24h,
        'price_change_pct': price_change_pct,
        'volume_24h': volume_24h
    }
    
    # RSI analysis
    if rsi < 30:
        signal['analysis'].append(f"RSI oversold ({rsi:.1f}) - potential buying opportunity")
        signal['action'] = 'buy'
        signal['confidence'] = 'high'
    elif rsi > 70:
        signal['analysis'].append(f"RSI overbought ({rsi:.1f}) - consider taking profits")
        signal['action'] = 'sell'
        signal['confidence'] = 'high'
    else:
        signal['analysis'].append(f"RSI neutral ({rsi:.1f})")
    
    # MACD analysis
    if macd['histogram'] > 0:
        signal['analysis'].append(f"MACD bullish (histogram: {macd['histogram']:.4f})")
        if signal['action'] == 'hold':
            signal['action'] = 'buy'
    elif macd['histogram'] < 0:
        signal['analysis'].append(f"MACD bearish (histogram: {macd['histogram']:.4f})")
        if signal['action'] == 'hold':
            signal['action'] = 'sell'
    
    # Volume analysis
    avg_volume = market_data.get('avg_volume', volume_24h)
    if avg_volume > 0:
        volume_ratio = volume_24h / avg_volume
        if volume_ratio > 1.5:
            signal['analysis'].append(f"High volume ({volume_ratio:.1f}x average) - strong momentum")
            signal['confidence'] = 'high'
        elif volume_ratio < 0.5:
            signal['analysis'].append(f"Low volume ({volume_ratio:.1f}x average) - weak momentum")
            signal['confidence'] = 'low'
    
    # Price momentum
    if price_change_pct > 5:
        signal['analysis'].append(f"Strong bullish momentum (+{price_change_pct:.1f}% 24h)")
        signal['risk'] = 'high'
    elif price_change_pct < -5:
        signal['analysis'].append(f"Strong bearish momentum ({price_change_pct:.1f}% 24h)")
        signal['risk'] = 'high'
    else:
        signal['risk'] = 'low'
    
    # Set entry/exit prices
    signal['entry_price'] = current_price
    
    if signal['action'] == 'buy':
        signal['stop_loss'] = current_price * 0.95  # 5% stop loss
        signal['take_profit'] = [
            {'price': current_price * 1.05, 'description': '5% profit target'},
            {'price': current_price * 1.10, 'description': '10% profit target'}
        ]
    elif signal['action'] == 'sell':
        signal['stop_loss'] = current_price * 1.05  # 5% stop loss for short
    
    # Add watchlist context
    if watchlist_info:
        strategy = watchlist_info.get('strategy', 'unknown')
        signal['analysis'].append(f"Watchlist strategy: {strategy}")
        
        notes = watchlist_info.get('notes', '')
        if notes:
            signal['analysis'].append(f"Notes: {notes}")
    
    return signal


def main():
    """Main function to generate signals."""
    print("Loading state files...")
    
    # Load current state
    state = load_json_file('state/current_state.json')
    watchlist = load_json_file('state/active_watchlist.json')
    
    if not state:
        print("Error: Could not load current state")
        return
    
    if not watchlist:
        print("Warning: Could not load watchlist")
        watchlist = {'symbols': {}}
    
    print(f"State loaded: {len(state)} keys")
    print(f"Watchlist symbols: {list(watchlist.get('symbols', {}).keys())}")
    
    # Get market data
    market_data = state.get('market_data', {})
    print(f"Market data symbols: {list(market_data.keys())[:10]}...")
    
    # Generate signals for each symbol in watchlist
    signals = []
    
    for symbol, watchlist_info in watchlist.get('symbols', {}).items():
        print(f"\nAnalyzing {symbol}...")
        
        # Get market data for symbol
        symbol_data = market_data.get(symbol, {})
        
        if not symbol_data:
            print(f"  No market data for {symbol}, skipping")
            continue
        
        # Analyze symbol
        signal = analyze_symbol(symbol, symbol_data, watchlist_info)
        signals.append(signal)
        
        print(f"  Action: {signal['action'].upper()}")
        print(f"  Confidence: {signal['confidence']}")
        print(f"  Risk: {signal['risk']}")
        print(f"  RSI: {signal['indicators']['rsi']}")
    
    # Generate summary
    buy_signals = [s for s in signals if s['action'] == 'buy']
    sell_signals = [s for s in signals if s['action'] == 'sell']
    hold_signals = [s for s in signals if s['action'] == 'hold']
    
    summary = {
        'timestamp': datetime.now(timezone.utc).isoformat(),
        'total_signals': len(signals),
        'buy_count': len(buy_signals),
        'sell_count': len(sell_signals),
        'hold_count': len(hold_signals),
        'high_confidence_count': len([s for s in signals if s['confidence'] == 'high']),
        'low_risk_count': len([s for s in signals if s['risk'] == 'low']),
        'signals': signals
    }
    
    # Save signals
    output_dir = 'state/signals'
    os.makedirs(output_dir, exist_ok=True)
    
    output_file = os.path.join(output_dir, f"signals_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json")
    
    with open(output_file, 'w') as f:
        json.dump(summary, f, indent=2)
    
    print(f"\n{'='*60}")
    print(f"TRADING SIGNALS SUMMARY")
    print(f"{'='*60}")
    print(f"Total signals: {summary['total_signals']}")
    print(f"Buy signals: {summary['buy_count']}")
    print(f"Sell signals: {summary['sell_count']}")
    print(f"Hold signals: {summary['hold_count']}")
    print(f"High confidence: {summary['high_confidence_count']}")
    print(f"Low risk: {summary['low_risk_count']}")
    print(f"\nOutput saved to: {output_file}")
    
    # Also save as latest
    latest_file = os.path.join(output_dir, 'latest_signals.json')
    with open(latest_file, 'w') as f:
        json.dump(summary, f, indent=2)
    
    print(f"Latest signals saved to: {latest_file}")


if __name__ == '__main__':
    main()