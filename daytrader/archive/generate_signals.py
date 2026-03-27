import json
from datetime import datetime

# Load state files
with open('state/current_state.json', 'r') as f:
    current_state = json.load(f)

with open('state/active_watchlist.json', 'r') as f:
    watchlist = json.load(f)

with open('state/news_feed.json', 'r') as f:
    news_feed = json.load(f)

# Circuit breaker logic
portfolio_value = current_state['portfolio_value']
if portfolio_value >= 95:
    circuit_status = "GREEN"
    sizing = "100%"
elif portfolio_value >= 90:
    circuit_status = "YELLOW"
    sizing = "50%"
else:
    circuit_status = "RED"
    sizing = "HALT"

# Check sell signals for current positions
sell_signals = []
stock_signals = []
crypto_signals = []

positions = current_state.get('positions', [])

for position in positions:
    symbol = position['symbol']
    pnl = position['pnl_percent']
    momentum_15m = position.get('momentum_15m', 0)
    momentum_1h = position.get('momentum_1h', 0)
    asset_type = position.get('type', 'CRYPTO')
    
    # Check for sell conditions
    if asset_type == 'CRYPTO':
        # Crypto exit: momentum_15m < -0.5% AND momentum_1h < -1%
        if momentum_15m < -0.5 and momentum_1h < -1.0:
            sell_signals.append({
                'symbol': symbol,
                'direction': 'EXIT',
                'confidence': 85,
                'rationale': f'Crypto momentum failing: 15m={momentum_15m}%, 1h={momentum_1h}%'
            })
    
    # Stocks exit at -5% loss
    if asset_type == 'STOCK' and pnl <= -5.0:
        sell_signals.append({
            'symbol': symbol,
            'direction': 'EXIT',
            'confidence': 90,
            'rationale': f'Stock loss limit hit: {pnl}%'
        })
    
    # Partial profit at +3%
    if pnl >= 3.0:
        sell_signals.append({
            'symbol': symbol,
            'direction': 'PARTIAL_EXIT',
            'confidence': 75,
            'rationale': f'Taking partial profits at +{pnl}%'
        })

# Evaluate watchlist for buy signals (only if not in RED)
if circuit_status != "RED":
    for item in watchlist:
        symbol = item['symbol']
        asset_type = item['type']
        
        # Find corresponding momentum data in current_state
        momentum_data = None
        for pos in positions:
            if pos['symbol'] == symbol:
                momentum_data = pos
                break
        
        if not momentum_data:
            continue
            
        momentum_15m = momentum_data.get('momentum_15m', 0)
        momentum_1h = momentum_data.get('momentum_1h', 0)
        
        # Crypto signals (24/7)
        if asset_type == 'CRYPTO':
            # Memecoin special handling
            memecoins = ['BONK', 'PEPE', 'SHIB', 'DOGE', 'WIF', 'FLOKI']
            if symbol in memecoins:
                if momentum_15m > 0 or momentum_1h > 0:
                    # Calculate confidence for memecoins
                    confidence = min(55 + (momentum_15m * 10) + (momentum_1h * 5), 85)
                    crypto_signals.append({
                        'symbol': symbol,
                        'direction': 'LONG',
                        'confidence': round(confidence),
                        'status': 'NEW',
                        'rationale': f'Memecoin momentum: 15m={momentum_15m}%, 1h={momentum_1h}%'
                    })
            # Regular crypto - SCALP signals
            elif momentum_15m > 0.2 and momentum_1h > 0.3:
                confidence = min(60 + (momentum_15m * 15) + (momentum_1h * 10), 90)
                crypto_signals.append({
                    'symbol': symbol,
                    'direction': 'SCALP_LONG',
                    'confidence': round(confidence),
                    'status': 'NEW',
                    'rationale': f'Strong momentum: 15m={momentum_15m}%, 1h={momentum_1h}%'
                })
        
        # Stock signals (market hours check - assuming we're in market hours)
        elif asset_type == 'STOCK':
            # Check for news catalyst
            has_catalyst = any(symbol in news.get('tickers', []) for news in news_feed)
            
            if momentum_15m > 0.5 or has_catalyst:
                confidence = 65
                if has_catalyst:
                    confidence += 10
                if momentum_1h > 0.5:
                    confidence += 10
                
                stock_signals.append({
                    'symbol': symbol,
                    'direction': 'LONG',
                    'confidence': min(confidence, 85),
                    'status': 'NEW',
                    'rationale': f'Intraday momentum: {momentum_15m}% {"+ news" if has_catalyst else ""}'
                })
                
                # Add options signal
                stock_signals.append({
                    'symbol': symbol,
                    'direction': 'CALL',
                    'confidence': min(confidence - 5, 80),
                    'status': 'NEW',
                    'rationale': f'OPTIONS: BUY CALL on {symbol} - slightly OTM weekly'
                })

# Add sell signals to appropriate files
for signal in sell_signals:
    if signal['symbol'] in [pos['symbol'] for pos in positions if pos.get('type') == 'CRYPTO']:
        crypto_signals.append(signal)
    else:
        stock_signals.append(signal)

# Write crypto signals
with open('state/crypto_signals.json', 'w') as f:
    json.dump(crypto_signals, f, indent=2)

# Write stock signals (including options)
with open('state/stock_signals.json', 'w') as f:
    json.dump(stock_signals, f, indent=2)

# Generate Discord message
message = f"""🚨 **CIRCUIT BREAKER: {circuit_status}** ({sizing}) | Portfolio: ${portfolio_value:,.2f}

📊 **POSITIONS:**
"""

for pos in positions:
    symbol = pos['symbol']
    pnl = pos['pnl_percent']
    pnl_emoji = "🟢" if pnl > 0 else "🔴"
    asset_type = pos.get('type', 'CRYPTO')
    message += f"{pnl_emoji} {symbol} ({asset_type}): {pnl:+.2f}% | 15m: {pos.get('momentum_15m', 0):+.1f}% | 1h: {pos.get('momentum_1h', 0):+.1f}%\n"

message += "\n🎯 **NEW SIGNALS:**\n"

if circuit_status == "RED":
    message += "🔴 HALT ACTIVE — No new positions. Manage exits only.\n"

all_signals = crypto_signals + stock_signals
new_signals = [s for s in all_signals if s.get('status') == 'NEW']

if new_signals:
    for signal in new_signals[:5]:  # Limit to first 5 to stay under char limit
        symbol = signal['symbol']
        direction = signal['direction']
        confidence = signal['confidence']
        rationale = signal['rationale']
        message += f"• {symbol} → {direction} ({confidence}% conf) | {rationale}\n"
else:
    message += "No new signals generated.\n"

message += f"\n💡 **Market Context:** {len(news_feed)} news items"

print(message)
