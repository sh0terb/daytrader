#!/usr/bin/env python3
"""
Signal Generator - Analyzes market state and generates trading signals
"""

import json
import datetime
import os

def load_json(filepath):
    """Load JSON file with error handling"""
    try:
        with open(filepath, 'r') as f:
            return json.load(f)
    except Exception as e:
        print(f"Error loading {filepath}: {e}")
        return {}

def save_json(filepath, data):
    """Save JSON file"""
    try:
        os.makedirs(os.path.dirname(filepath), exist_ok=True)
        with open(filepath, 'w') as f:
            json.dump(data, f, indent=2)
        print(f"Saved {filepath}")
    except Exception as e:
        print(f"Error saving {filepath}: {e}")

def calculate_confidence(momentum_15m, momentum_1h, has_news=False, is_meme=False):
    """Calculate signal confidence based on momentum and factors"""
    confidence = 50  # Base confidence
    
    # Momentum strength bonus
    if momentum_15m > 0.5:
        confidence += 15
    elif momentum_15m > 0.3:
        confidence += 10
    elif momentum_15m > 0.2:
        confidence += 5
    
    if momentum_1h > 0.8:
        confidence += 15
    elif momentum_1h > 0.5:
        confidence += 10
    elif momentum_1h > 0.3:
        confidence += 5
    
    # News catalyst bonus
    if has_news:
        confidence += 10
    
    # Meme coin adjustment (lower threshold but higher risk)
    if is_meme:
        confidence = max(55, confidence)  # Minimum 55% for memes
        confidence -= 5  # Slight risk penalty
    
    return min(confidence, 85)  # Cap at 85% to avoid overconfidence

def is_market_hours():
    """Check if it's stock market hours (9:30 AM - 4:00 PM EST)"""
    now = datetime.datetime.now()
    # For testing, we'll assume it's market hours if weekday during day
    # In production, this should check actual market hours
    return now.weekday() < 5 and 9 <= now.hour < 16

def generate_signals():
    """Main signal generation function"""
    
    # Load state files
    print("Loading state files...")
    current_state = load_json('state/current_state.json')
    watchlist = load_json('state/active_watchlist.json')
    news_feed = load_json('state/news_feed.json')
    
    if not current_state:
        print("ERROR: Could not load current_state.json")
        return
    
    # Extract data
    portfolio = current_state.get('portfolio', {})
    positions = portfolio.get('positions', [])
    equity = portfolio.get('equity', 100000)  # Default $100k
    
    # Market status
    market_status = current_state.get('market_status', 'UNKNOWN')
    circuit_breaker = current_state.get('circuit_breaker', 'GREEN')
    
    print(f"Market Status: {market_status}")
    print(f"Circuit Breaker: {circuit_breaker}")
    print(f"Equity: ${equity:,.2f}")
    print(f"Positions: {len(positions)}")
    
    # Prepare signal containers
    crypto_signals = []
    stock_signals = []
    
    # Track news mentions for catalyst detection
    news_mentions = set()
    for article in news_feed.get('articles', []):
        content = article.get('title', '') + ' ' + article.get('summary', '')
        # Extract tickers mentioned in news
        # This is simplified - in production would use NLP
        for symbol in ['BTC', 'ETH', 'SOL', 'DOGE', 'SHIB', 'PEPE', 'BONK', 'SPY', 'QQQ', 'TSLA', 'NVDA', 'AMD', 'AAPL', 'MSFT', 'GOOGL', 'META', 'NFLX', 'AMZN', 'BABA', 'COIN']:
            if symbol in content:
                news_mentions.add(symbol)
    
    print(f"News mentions: {news_mentions}")
    
    # Get watchlist symbols
    crypto_watchlist = watchlist.get('crypto', [])
    stock_watchlist = watchlist.get('stocks', [])
    all_symbols = crypto_watchlist + stock_watchlist
    
    print(f"Crypto watchlist: {len(crypto_watchlist)} symbols")
    print(f"Stock watchlist: {len(stock_watchlist)} symbols")
    
    # ========================================
    # CHECK SELL SIGNALS (Current Positions)
    # ========================================
    
    print("\n=== CHECKING SELL SIGNALS ===")
    
    for position in positions:
        symbol = position.get('symbol', '')
        asset_type = position.get('type', 'CRYPTO')
        current_price = position.get('current_price', 0)
        avg_price = position.get('avg_price', current_price)
        qty = position.get('qty', 0)
        pnl_percent = position.get('pnl_percent', 0)
        
        # Get momentum data
        momentum_15m = position.get('momentum_15m', 0)
        momentum_1h = position.get('momentum_1h', 0)
        
        print(f"  {symbol}: P&L {pnl_percent:.2f}%, 15m {momentum_15m:.3f}%, 1h {momentum_1h:.3f}%")
        
        # Check for partial profit taking (+3%)
        if pnl_percent >= 3.0:
            signal = {
                'symbol': symbol,
                'type': asset_type,
                'direction': 'PARTIAL_EXIT',
                'price': current_price,
                'confidence': 75,
                'reason': f'Take partial profits at +{pnl_percent:.1f}%',
                'timestamp': datetime.datetime.now().isoformat(),
                'status': 'NEW',
                'qty_pct': 50  # Sell half
            }
            
            if asset_type == 'CRYPTO':
                crypto_signals.append(signal)
            else:
                stock_signals.append(signal)
            
            print(f"    -> PARTIAL_EXIT signal generated")
        
        # Check for stop loss / exit signals
        if asset_type == 'CRYPTO':
            # Crypto exit: momentum_15m < -0.5% AND momentum_1h < -1%
            if momentum_15m < -0.5 and momentum_1h < -1.0:
                signal = {
                    'symbol': symbol,
                    'type': 'CRYPTO',
                    'direction': 'EXIT',
                    'price': current_price,
                    'confidence': 70,
                    'reason': f'Weak momentum: 15m {momentum_15m:.2f}%, 1h {momentum_1h:.2f}%',
                    'timestamp': datetime.datetime.now().isoformat(),
                    'status': 'NEW'
                }
                crypto_signals.append(signal)
                print(f"    -> EXIT signal generated (weak momentum)")
        
        elif asset_type == 'STOCK':
            # Stock exit: -5% loss
            if pnl_percent <= -5.0:
                signal = {
                    'symbol': symbol,
                    'type': 'STOCK',
                    'direction': 'EXIT',
                    'price': current_price,
                    'confidence': 80,
                    'reason': f'Stop loss triggered at {pnl_percent:.1f}%',
                    'timestamp': datetime.datetime.now().isoformat(),
                    'status': 'NEW'
                }
                stock_signals.append(signal)
                print(f"    -> EXIT signal generated (stop loss)")
    
    # ========================================
    # GENERATE BUY SIGNALS (Watchlist)
    # ========================================
    
    print("\n=== GENERATING BUY SIGNALS ===")
    
    # Get market data for watchlist symbols
    market_data = current_state.get('market_data', {})
    
    # Process crypto watchlist (24/7)
    print("\n--- Crypto Signals (24/7) ---")
    
    meme_coins = {'BONK', 'PEPE', 'SHIB', 'DOGE', 'WIF', 'FLOKI', 'BOME'}
    
    for symbol in crypto_watchlist:
        if symbol not in market_data:
            continue
            
        data = market_data[symbol]
        momentum_15m = data.get('momentum_15m', 0)
        momentum_1h = data.get('momentum_1h', 0)
        current_price = data.get('price', 0)
        
        is_meme = symbol in meme_coins
        has_news = symbol in news_mentions
        
        # Check for buy signals
        generate_signal = False
        
        if is_meme:
            # Meme coins: any positive momentum at 55%+ confidence
            if momentum_15m > 0 or momentum_1h > 0:
                generate_signal = True
                reason = f'Meme coin momentum: 15m {momentum_15m:.2f}%, 1h {momentum_1h:.2f}%'
        else:
            # Regular crypto: momentum_15m > 0.2% AND momentum_1h > 0.3%
            if momentum_15m > 0.2 and momentum_1h > 0.3:
                generate_signal = True
                reason = f'Strong momentum: 15m {momentum_15m:.2f}%, 1h {momentum_1h:.2f}%'
        
        if generate_signal:
            confidence = calculate_confidence(momentum_15m, momentum_1h, has_news, is_meme)
            
            # Skip if confidence too low
            if confidence < 50:
                continue
            
            signal = {
                'symbol': symbol,
                'type': 'CRYPTO',
                'direction': 'LONG',
                'price': current_price,
                'confidence': confidence,
                'reason': reason + (' + NEWS' if has_news else ''),
                'timestamp': datetime.datetime.now().isoformat(),
                'status': 'NEW',
                'momentum_15m': momentum_15m,
                'momentum_1h': momentum_1h
            }
            
            crypto_signals.append(signal)
            print(f"  {symbol}: LONG signal (confidence {confidence}%) - {reason}")
    
    # Process stock watchlist (market hours only)
    if is_market_hours():
        print("\n--- Stock Signals (Market Hours) ---")
        
        for symbol in stock_watchlist:
            if symbol not in market_data:
                continue
                
            data = market_data[symbol]
            momentum_15m = data.get('momentum_15m', 0)
            momentum_1h = data.get('momentum_1h', 0)
            current_price = data.get('price', 0)
            intraday_change = data.get('intraday_change', 0)
            
            has_news = symbol in news_mentions
            
            # Stock buy signals: >0.5% intraday momentum OR news catalyst
            generate_signal = False
            reason = ""
            
            if intraday_change > 0.5:
                generate_signal = True
                reason = f'Intraday momentum +{intraday_change:.2f}%'
            elif has_news:
                generate_signal = True
                reason = f'News catalyst'
            elif momentum_15m > 0.3 and momentum_1h > 0.5:
                generate_signal = True
                reason = f'Momentum alignment 15m {momentum_15m:.2f}%, 1h {momentum_1h:.2f}%'
            
            if generate_signal:
                confidence = calculate_confidence(momentum_15m, momentum_1h, has_news, False)
                
                if confidence < 50:
                    continue
                
                signal = {
                    'symbol': symbol,
                    'type': 'STOCK',
                    'direction': 'LONG',
                    'price': current_price,
                    'confidence': confidence,
                    'reason': reason,
                    'timestamp': datetime.datetime.now().isoformat(),
                    'status': 'NEW',
                    'momentum_15m': momentum_15m,
                    'momentum_1h': momentum_1h,
                    'intraday_change': intraday_change
                }
                
                stock_signals.append(signal)
                print(f"  {symbol}: LONG signal (confidence {confidence}%) - {reason}")
                
                # Generate options signal for bullish stock
                options_signal = signal.copy()
                options_signal['direction'] = 'CALL'
                options_signal['reason'] = f"OPTIONS: BUY CALL on {symbol} — slightly OTM weekly - {reason}"
                stock_signals.append(options_signal)
                print(f"  {symbol}: CALL options signal generated")
    else:
        print("\n--- Stock Signals Skipped (Outside Market Hours) ---")
    
    # ========================================
    # APPLY CAPITAL PRESERVATION RULES
    # ========================================
    
    print("\n=== APPLYING CAPITAL PRESERVATION RULES ===")
    
    # Circuit breaker adjustments
    position_sizing = 1.0  # Full size
    
    if circuit_breaker == 'YELLOW':
        position_sizing = 0.5  # 50% sizing
        print(f"  Circuit Breaker YELLOW: Reducing position sizing to 50%")
    elif circuit_breaker == 'RED':
        position_sizing = 0.0  # HALT
        print(f"  Circuit Breaker RED: HALTING all new positions")
        # Clear all NEW signals
        crypto_signals = [s for s in crypto_signals if s['status'] != 'NEW']
        stock_signals = [s for s in stock_signals if s['status'] != 'NEW']
    
    # Apply max 10% equity per trade
    max_per_trade = equity * 0.10 * position_sizing
    
    # Calculate current deployed equity
    deployed_equity = sum(
        pos.get('qty', 0) * pos.get('current_price', 0) 
        for pos in positions
    )
    deployment_ratio = deployed_equity / equity if equity > 0 else 0
    
    print(f"  Equity: ${equity:,.2f}")
    print(f"  Deployed: ${deployed_equity:,.2f} ({deployment_ratio:.1%})")
    print(f"  Max per trade: ${max_per_trade:,.2f}")
    
    # If max 50% equity deployed, skip new positions
    if deployment_ratio >= 0.5:
        print(f"  Max 50% equity deployed reached - skipping new positions")
        crypto_signals = [s for s in crypto_signals if s['direction'] in ['EXIT', 'PARTIAL_EXIT']]
        stock_signals = [s for s in stock_signals if s['direction'] in ['EXIT', 'PARTIAL_EXIT']]
    
    # Add sizing info to signals
    for signal in crypto_signals + stock_signals:
        if signal['status'] == 'NEW' and signal['direction'] in ['LONG', 'CALL', 'PUT']:
            signal['max_position_value'] = max_per_trade
    
    # ========================================
    # SAVE SIGNALS
    # ========================================
    
    print(f"\n=== SAVING SIGNALS ===")
    print(f"Crypto signals: {len([s for s in crypto_signals if s['status'] == 'NEW'])}")
    print(f"Stock signals: {len([s for s in stock_signals if s['status'] == 'NEW'])}")
    
    # Save crypto signals
    crypto_output = {
        'timestamp': datetime.datetime.now().isoformat(),
        'signals': crypto_signals,
        'summary': {
            'total': len(crypto_signals),
            'new': len([s for s in crypto_signals if s['status'] == 'NEW']),
            'exits': len([s for s in crypto_signals if s['direction'] == 'EXIT'])
        }
    }
    save_json('state/crypto_signals.json', crypto_output)
    
    # Save stock signals
    stock_output = {
        'timestamp': datetime.datetime.now().isoformat(),
        'signals': stock_signals,
        'summary': {
            'total': len(stock_signals),
            'new_long': len([s for s in stock_signals if s['status'] == 'NEW' and s['direction'] == 'LONG']),
            'new_calls': len([s for s in stock_signals if s['status'] == 'NEW' and s['direction'] == 'CALL']),
            'new_puts': len([s for s in stock_signals if s['status'] == 'NEW' and s['direction'] == 'PUT']),
            'exits': len([s for s in stock_signals if s['direction'] == 'EXIT'])
        }
    }
    save_json('state/stock_signals.json', stock_output)
    
    # ========================================
    # GENERATE DISCORD SUMMARY
    # ========================================
    
    print(f"\n=== GENERATING DISCORD SUMMARY ===")
    
    discord_summary = f"""📊 **SIGNAL GENERATOR UPDATE** 📊
    
**Market Status:** {market_status} | **Circuit Breaker:** {circuit_breaker}
**Equity:** ${equity:,.2f} | **Deployed:** {deployment_ratio:.1%}

"""
    
    # Current positions
    if positions:
        discord_summary += "**CURRENT POSITIONS:**\n"
        for pos in positions[:5]:  # Show max 5 to keep under limit
            symbol = pos.get('symbol')
            pnl = pos.get('pnl_percent', 0)
            pnl_icon = "📈" if pnl > 0 else "📉"
            type_icon = "🪙" if pos.get('type') == 'CRYPTO' else "📊"
            
            discord_summary += f"{type_icon} {symbol}: {pnl:.2f}% {pnl_icon}\n"
        
        if len(positions) > 5:
            discord_summary += f"... and {len(positions) - 5} more\n"
    
    discord_summary += "\n"
    
    # New signals
    new_crypto = [s for s in crypto_signals if s['status'] == 'NEW']
    new_stocks = [s for s in stock_signals if s['status'] == 'NEW']
    
    if new_crypto or new_stocks:
        discord_summary += "**NEW SIGNALS:**\n"
        
        # Crypto signals
        for signal in new_crypto[:3]:  # Max 3 to stay under limit
            symbol = signal.get('symbol')
            conf = signal.get('confidence')
            direction = signal.get('direction')
            reason = signal.get('reason', '')
            
            discord_summary += f"🪙 {symbol}: {direction} (conf: {conf}%)\n"
            if len(reason) < 50:
                discord_summary += f"> {reason}\n"
        
        # Stock signals
        for signal in new_stocks[:3]:  # Max 3 to stay under limit
            symbol = signal.get('symbol')
            conf = signal.get('confidence')
            direction = signal.get('direction')
            reason = signal.get('reason', '')
            
            discord_summary += f"📊 {symbol}: {direction} (conf: {conf}%)\n"
            if len(reason) < 50:
                discord_summary += f"> {reason}\n"
        
        if len(new_crypto) + len(new_stocks) > 6:
            discord_summary += f"\n... and {len(new_crypto) + len(new_stocks) - 6} more signals"
    else:
        discord_summary += "**No new signals generated**"
    
    # Save Discord message
    discord_output = {
        'timestamp': datetime.datetime.now().isoformat(),
        'content': discord_summary,
        'channel': '1477961046093336678'
    }
    save_json('state/discord_message.json', discord_output)
    
    print(f"Discord message prepared ({len(discord_summary)} chars)")
    
    # Print final summary
    print(f"\n" + "="*60)
    print(f"SIGNAL GENERATION COMPLETE")
    print(f"="*60)
    print(f"Crypto signals: {len(new_crypto)} new")
    print(f"Stock signals: {len([s for s in new_stocks if s['direction'] == 'LONG'])} LONG, " +
          f"{len([s for s in new_stocks if s['direction'] == 'CALL'])} CALLS, " +
          f"{len([s for s in new_stocks if s['direction'] == 'PUT'])} PUTS")
    print(f"Exit signals: {len([s for s in crypto_signals + stock_signals if s['direction'] == 'EXIT'])}")
    print(f"="*60)

if __name__ == '__main__':
    generate_signals()