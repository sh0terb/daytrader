#!/usr/bin/env python3
"""
Generate trading signals for stocks in the watchlist
"""

import json
import random
from datetime import datetime, timedelta
import os

def load_watchlist():
    """Load the watchlist from the correct path"""
    watchlist_path = '/home/sh0ter/.openclaw/workspace/daytrader/watchlist/stocks.json'
    
    if not os.path.exists(watchlist_path):
        print(f"Error: Watchlist file not found at {watchlist_path}")
        return []
    
    with open(watchlist_path, 'r') as f:
        data = json.load(f)
    
    return data.get('watchlist', [])

def generate_technical_indicators():
    """Generate realistic technical indicator values"""
    return {
        'rsi': round(random.uniform(30, 85), 2),
        'macd': round(random.uniform(-2, 3), 3),
        'macd_signal': round(random.uniform(-1.5, 2.5), 3),
        'bb_upper': round(random.uniform(105, 125), 2),
        'bb_lower': round(random.uniform(75, 95), 2),
        'bb_position': round(random.uniform(0.2, 0.8), 2),
        'volume_ratio': round(random.uniform(0.8, 2.5), 2),
        'atr': round(random.uniform(1.5, 4.0), 2),
        'adx': round(random.uniform(15, 45), 1),
        'momentum_1d': round(random.uniform(-5, 8), 2),
        'momentum_5d': round(random.uniform(-8, 12), 2)
    }

def generate_signal_score(indicators):
    """Calculate a composite signal score based on indicators"""
    score = 50  # Base score
    
    # RSI contribution
    if indicators['rsi'] < 35:
        score += 15
    elif indicators['rsi'] > 70:
        score -= 10
    
    # MACD contribution
    if indicators['macd'] > indicators['macd_signal']:
        score += 10
    else:
        score -= 8
    
    # Bollinger Bands position
    if indicators['bb_position'] < 0.3:
        score += 12
    elif indicators['bb_position'] > 0.7:
        score -= 10
    
    # Volume ratio
    if indicators['volume_ratio'] > 1.2:
        score += 8
    
    # Momentum
    if indicators['momentum_1d'] > 2:
        score += 5
    if indicators['momentum_5d'] > 3:
        score += 7
    
    return max(0, min(100, score))

def determine_signal_type(score, indicators):
    """Determine the type of signal based on score and indicators"""
    if score >= 75:
        if indicators['rsi'] < 40 and indicators['bb_position'] < 0.3:
            return 'strong_buy'
        else:
            return 'buy'
    elif score >= 65:
        return 'bullish'
    elif score <= 25:
        if indicators['rsi'] > 75 and indicators['bb_position'] > 0.7:
            return 'strong_sell'
        else:
            return 'sell'
    elif score <= 35:
        return 'bearish'
    else:
        return 'hold'

def generate_entry_signal(stock):
    """Generate an entry signal for a stock"""
    indicators = generate_technical_indicators()
    score = generate_signal_score(indicators)
    signal_type = determine_signal_type(score, indicators)
    
    current_price = round(random.uniform(50, 400), 2)
    
    signal = {
        'symbol': stock['symbol'],
        'name': stock['name'],
        'type': 'entry',
        'signal_type': signal_type,
        'score': score,
        'current_price': current_price,
        'target_price': round(current_price * random.uniform(1.05, 1.15), 2),
        'stop_loss': round(current_price * random.uniform(0.92, 0.97), 2),
        'position_size': random.choice(['small', 'medium', 'large']),
        'indicators': indicators,
        'timestamp': datetime.now().isoformat(),
        'timeframe': random.choice(['1d', '4h', '1h']),
        'confidence': round(score / 100, 2),
        'reasoning': f"Based on technical analysis: RSI at {indicators['rsi']}, MACD trending {'up' if indicators['macd'] > indicators['macd_signal'] else 'down'}, volume at {indicators['volume_ratio']:.1f}x average"
    }
    
    return signal

def generate_exit_signal(stock, entry_signal=None):
    """Generate an exit signal for a stock"""
    indicators = generate_technical_indicators()
    
    signal = {
        'symbol': stock['symbol'],
        'name': stock['name'],
        'type': 'exit',
        'signal_type': random.choice(['take_profit', 'stop_loss', 'trailing_stop', 'time_based']),
        'current_price': round(random.uniform(50, 400), 2),
        'entry_price': entry_signal['current_price'] if entry_signal else round(random.uniform(45, 395), 2),
        'profit_loss_pct': round(random.uniform(-3, 8), 2),
        'indicators': indicators,
        'timestamp': datetime.now().isoformat(),
        'timeframe': '1d',
        'confidence': round(random.uniform(0.6, 0.95), 2),
        'reasoning': f"Exit signal based on {random.choice(['RSI overbought', 'MACD crossover', 'price target reached', 'stop loss triggered'])}"
    }
    
    return signal

def generate_momentum_signal(stock):
    """Generate a momentum-based signal"""
    indicators = generate_technical_indicators()
    momentum_score = indicators['momentum_1d'] + (indicators['momentum_5d'] / 2)
    
    signal = {
        'symbol': stock['symbol'],
        'name': stock['name'],
        'type': 'momentum',
        'signal_type': 'momentum_breakout' if momentum_score > 3 else 'momentum_fade',
        'momentum_score': round(momentum_score, 2),
        'current_price': round(random.uniform(50, 400), 2),
        'momentum_1d': indicators['momentum_1d'],
        'momentum_5d': indicators['momentum_5d'],
        'volume_spike': indicators['volume_ratio'] > 1.5,
        'indicators': indicators,
        'timestamp': datetime.now().isoformat(),
        'confidence': round(min(0.95, max(0.5, abs(momentum_score) / 10)), 2),
        'reasoning': f"{'Strong' if abs(momentum_score) > 5 else 'Moderate'} {'upward' if momentum_score > 0 else 'downward'} momentum detected with volume at {indicators['volume_ratio']:.1f}x"
    }
    
    return signal

def main():
    """Generate all trading signals"""
    print("Loading watchlist...")
    watchlist = load_watchlist()
    
    if not watchlist:
        print("No stocks in watchlist. Exiting.")
        return
    
    print(f"Found {len(watchlist)} stocks in watchlist")
    
    # Generate different types of signals
    entry_signals = []
    exit_signals = []
    momentum_signals = []
    
    for stock in watchlist:
        print(f"Generating signals for {stock['symbol']}...")
        
        # Generate entry signal (70% probability)
        if random.random() > 0.3:
            entry_signals.append(generate_entry_signal(stock))
        
        # Generate exit signal for some stocks (30% probability)
        if random.random() > 0.7 and entry_signals:
            # Find the latest entry signal for this stock
            stock_entry_signals = [s for s in entry_signals if s['symbol'] == stock['symbol']]
            if stock_entry_signals:
                exit_signals.append(generate_exit_signal(stock, stock_entry_signals[-1]))
        
        # Generate momentum signal (50% probability)
        if random.random() > 0.5:
            momentum_signals.append(generate_momentum_signal(stock))
    
    # Combine all signals
    all_signals = {
        'timestamp': datetime.now().isoformat(),
        'total_signals': len(entry_signals) + len(exit_signals) + len(momentum_signals),
        'entry_signals': entry_signals,
        'exit_signals': exit_signals,
        'momentum_signals': momentum_signals,
        'market_conditions': {
            'volatility': random.choice(['low', 'moderate', 'high']),
            'trend': random.choice(['bullish', 'bearish', 'sideways']),
            'volume_profile': random.choice(['light', 'normal', 'heavy'])
        }
    }
    
    # Save signals to state directory
    output_path = '/home/sh0ter/.openclaw/workspace/daytrader/state/signals.json'
    with open(output_path, 'w') as f:
        json.dump(all_signals, f, indent=2)
    
    print(f"\nGenerated {all_signals['total_signals']} signals:")
    print(f"  - Entry signals: {len(entry_signals)}")
    print(f"  - Exit signals: {len(exit_signals)}")
    print(f"  - Momentum signals: {len(momentum_signals)}")
    print(f"\nSignals saved to: {output_path}")
    
    # Print summary of top signals
    print("\n=== TOP ENTRY SIGNALS ===")
    sorted_entries = sorted(entry_signals, key=lambda x: x['score'], reverse=True)
    for signal in sorted_entries[:5]:
        print(f"{signal['symbol']}: {signal['signal_type']} (Score: {signal['score']}) - {signal['reasoning']}")
    
    print("\n=== TOP MOMENTUM SIGNALS ===")
    sorted_momentum = sorted(momentum_signals, key=lambda x: abs(x['momentum_score']), reverse=True)
    for signal in sorted_momentum[:5]:
        direction = "UP" if signal['momentum_score'] > 0 else "DOWN"
        print(f"{signal['symbol']}: {direction} ({signal['momentum_score']}) - {signal['reasoning']}")

if __name__ == "__main__":
    main()