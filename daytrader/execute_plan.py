import json
import os
from datetime import datetime

# Load current state
with open('/home/sh0ter/.openclaw/workspace/daytrader/state/crypto_portfolio.json', 'r') as f:
    crypto_portfolio = json.load(f)

with open('/home/sh0ter/.openclaw/workspace/daytrader/state/stock_portfolio.json', 'r') as f:
    stock_portfolio = json.load(f)

with open('/home/sh0ter/.openclaw/workspace/daytrader/state/crypto_signals.json', 'r') as f:
    crypto_signals = json.load(f)

with open('/home/sh0ter/.openclaw/workspace/daytrader/state/stock_signals.json', 'r') as f:
    stock_signals = json.load(f)

# Initialize execution plan
execution_plan = {
    "timestamp": datetime.utcnow().isoformat() + "+00:00",
    "status": "PENDING",
    "orders": [],
    "summary": {
        "total_orders": 0,
        "crypto_orders": 0,
        "stock_orders": 0,
        "estimated_cost": 0,
        "estimated_proceeds": 0,
        "net_cash_flow": 0
    }
}

# Process crypto signals
crypto_balance = crypto_portfolio['portfolio_summary']['total_value_usd']
crypto_cash = crypto_portfolio['portfolio_summary']['cash_usd']

print(f"Crypto Portfolio: ${crypto_balance:.2f}")
print(f"Crypto Cash: ${crypto_cash:.2f}")
print("\n=== CRYPTO SIGNALS EXECUTION ===")

for signal in crypto_signals['signals']:
    symbol = signal['symbol']
    action = signal['action']
    confidence = signal['confidence']
    
    # Find current holding
    current_holding = None
    for asset in crypto_portfolio['assets']:
        if asset['symbol'] == symbol:
            current_holding = asset
            break
    
    current_amount = current_holding['amount'] if current_holding else 0
    current_value = current_holding['value_usd'] if current_holding else 0
    
    print(f"\n{symbol}: {action} (Confidence: {confidence:.0%})")
    print(f"  Current: {current_amount:.4f} (${current_value:.2f})")
    
    if action == "BUY":
        # Calculate position size - max 30% of crypto portfolio per position
        max_position_value = crypto_balance * 0.30
        target_position_value = min(max_position_value, crypto_cash * 0.8)  # Use up to 80% of available cash
        
        if target_position_value < 100:  # Minimum $100 order
            print(f"  Insufficient cash for {symbol} order")
            continue
            
        # For crypto, we'll use a standard investment amount based on confidence
        confidence_multiplier = confidence
        order_value = target_position_value * confidence_multiplier
        
        # Get current price (simplified - in real system would fetch live price)
        current_price = current_holding['current_price'] if current_holding else 1.0
        if symbol == "BTC":
            current_price = 69500  # Approximate current price
        elif symbol == "ETH":
            current_price = 3650
        elif symbol == "SOL":
            current_price = 182
        elif symbol == "ADA":
            current_price = 0.66
        elif symbol == "AVAX":
            current_price = 39.5
        elif symbol == "LINK":
            current_price = 17.5
        elif symbol == "UNI":
            current_price = 11.8
        
        order_amount = order_value / current_price
        
        order = {
            "symbol": symbol,
            "action": "BUY",
            "type": "MARKET",
            "amount": round(order_amount, 6),
            "value_usd": round(order_value, 2),
            "current_price": current_price,
            "price_target": signal['price_target'],
            "stop_loss": signal['stop_loss'],
            "confidence": confidence,
            "timeframe": signal['timeframe'],
            "reasoning": signal['reasoning']
        }
        
        execution_plan['orders'].append(order)
        execution_plan['summary']['crypto_orders'] += 1
        execution_plan['summary']['total_orders'] += 1
        execution_plan['summary']['estimated_cost'] += order_value
        
        print(f"  ORDER: BUY {order_amount:.6f} {symbol} @ ${current_price:.2f} = ${order_value:.2f}")
        print(f"  Target: ${signal['price_target']}, Stop: ${signal['stop_loss']}")
        
    elif action == "SELL":
        if current_amount <= 0:
            print(f"  No position to sell")
            continue
        
        # Sell 100% of position for SELL signals
        order_value = current_value
        
        order = {
            "symbol": symbol,
            "action": "SELL",
            "type": "MARKET",
            "amount": current_amount,
            "value_usd": round(order_value, 2),
            "current_price": current_holding['current_price'],
            "price_target": signal['price_target'],
            "stop_loss": signal['stop_loss'],
            "confidence": confidence,
            "timeframe": signal['timeframe'],
            "reasoning": signal['reasoning']
        }
        
        execution_plan['orders'].append(order)
        execution_plan['summary']['crypto_orders'] += 1
        execution_plan['summary']['total_orders'] += 1
        execution_plan['summary']['estimated_proceeds'] += order_value
        
        print(f"  ORDER: SELL {current_amount:.4f} {symbol} @ ${current_holding['current_price']:.4f} = ${order_value:.2f}")
        
    elif action == "HOLD":
        print(f"  HOLDING current position")

# Process stock signals
stock_balance = stock_portfolio['portfolio_summary']['equity']
stock_cash = stock_portfolio['portfolio_summary']['cash_available']
max_position_size = stock_portfolio['portfolio_summary']['position_size']

print(f"\n\nStock Portfolio: ${stock_balance:.2f}")
print(f"Stock Cash: ${stock_cash:.2f}")
print(f"Max Position Size: ${max_position_size:.2f}")
print("\n=== STOCK SIGNALS EXECUTION ===")

for signal in stock_signals['signals']:
    symbol = signal['symbol']
    action = signal['action']
    confidence = signal['confidence'] / 100.0
    
    # Find current holding
    current_holding = None
    for asset in stock_portfolio['positions']:
        if asset['symbol'] == symbol:
            current_holding = asset
            break
    
    current_shares = current_holding['quantity'] if current_holding else 0
    current_value = current_holding['market_value'] if current_holding else 0
    
    print(f"\n{symbol}: {action} (Confidence: {confidence:.0%})")
    print(f"  Current: {current_shares} shares (${current_value:.2f})")
    
    if action == "BUY":
        # Check if we already have a position
        if current_shares > 0:
            print(f"  Already have position, skipping new buy")
            continue
        
        # Check max positions limit
        current_positions = sum(1 for p in stock_portfolio['positions'] if p['quantity'] > 0)
        if current_positions >= stock_portfolio['portfolio_summary']['max_positions']:
            print(f"  Max positions reached ({current_positions}/{stock_portfolio['portfolio_summary']['max_positions']})")
            continue
        
        # Calculate order size based on signal position_size
        order_value = signal['position_size']
        
        if order_value > stock_cash:
            print(f"  Insufficient cash for {symbol} order (need ${order_value:.2f}, have ${stock_cash:.2f})")
            continue
        
        entry_price = signal['entry_price']
        order_shares = int(order_value / entry_price)
        actual_order_value = order_shares * entry_price
        
        order = {
            "symbol": symbol,
            "action": "BUY",
            "type": "LIMIT",
            "shares": order_shares,
            "limit_price": entry_price,
            "value_usd": round(actual_order_value, 2),
            "price_target": signal['price_target'],
            "stop_loss": signal['stop_loss'],
            "confidence": confidence,
            "timeframe": signal['timeframe'],
            "reasoning": signal['reasoning'],
            "signal_id": signal['signal_id']
        }
        
        execution_plan['orders'].append(order)
        execution_plan['summary']['stock_orders'] += 1
        execution_plan['summary']['total_orders'] += 1
        execution_plan['summary']['estimated_cost'] += actual_order_value
        
        print(f"  ORDER: BUY {order_shares} shares {symbol} @ ${entry_price:.2f} = ${actual_order_value:.2f}")
        print(f"  Target: ${signal['price_target']:.2f}, Stop: ${signal['stop_loss']:.2f}")
        
    elif action == "SELL":
        # For TSLA short signal in cash account, we'll use inverse ETF
        if symbol == "TSLA":
            print(f"  TSLA SHORT signal - using BITI inverse ETF for cash account")
            
            # Check if we have TSLA shares to sell first
            if current_shares > 0:
                # Close existing long position first
                order = {
                    "symbol": symbol,
                    "action": "SELL",
                    "type": "MARKET",
                    "shares": current_shares,
                    "value_usd": round(current_value, 2),
                    "current_price": current_holding['current_price'],
                    "reasoning": "Closing long position before short",
                    "signal_id": signal['signal_id']
                }
                execution_plan['orders'].append(order)
                execution_plan['summary']['stock_orders'] += 1
                execution_plan['summary']['total_orders'] += 1
                execution_plan['summary']['estimated_proceeds'] += current_value
                print(f"  ORDER: SELL {current_shares} shares {symbol} @ ${current_holding['current_price']:.2f} = ${current_value:.2f}")
            
            # Then buy BITI for inverse exposure
            biti_shares = int(max_position_size / 12.0)  # BITI ~$12/share
            biti_value = biti_shares * 12.0
            
            order = {
                "symbol": "BITI",
                "action": "BUY",
                "type": "MARKET",
                "shares": biti_shares,
                "value_usd": round(biti_value, 2),
                "current_price": 12.0,
                "reasoning": "TSLA short exposure via inverse ETF",
                "related_signal": signal['signal_id']
            }
            
            execution_plan['orders'].append(order)
            execution_plan['summary']['stock_orders'] += 1
            execution_plan['summary']['total_orders'] += 1
            execution_plan['summary']['estimated_cost'] += biti_value
            
            print(f"  ORDER: BUY {biti_shares} shares BITI @ $12.00 = ${biti_value:.2f}")
            
    elif action == "HOLD":
        print(f"  HOLDING current position")

# Calculate net cash flow
execution_plan['summary']['net_cash_flow'] = execution_plan['summary']['estimated_proceeds'] - execution_plan['summary']['estimated_cost']

print(f"\n\n=== EXECUTION SUMMARY ===")
print(f"Total Orders: {execution_plan['summary']['total_orders']}")
print(f"Crypto Orders: {execution_plan['summary']['crypto_orders']}")
print(f"Stock Orders: {execution_plan['summary']['stock_orders']}")
print(f"Estimated Cost: ${execution_plan['summary']['estimated_cost']:.2f}")
print(f"Estimated Proceeds: ${execution_plan['summary']['estimated_proceeds']:.2f}")
print(f"Net Cash Flow: ${execution_plan['summary']['net_cash_flow']:.2f}")

# Save execution plan
with open('/home/sh0ter/.openclaw/workspace/daytrader/state/execution_plan.json', 'w') as f:
    json.dump(execution_plan, f, indent=2)

print(f"\nExecution plan saved to: /home/sh0ter/.openclaw/workspace/daytrader/state/execution_plan.json")

# Create open positions file template (will be updated after execution)
open_positions = {
    "timestamp": datetime.utcnow().isoformat() + "+00:00",
    "positions": [],
    "total_value": 0,
    "total_unrealized_pnl": 0
}

with open('/home/sh0ter/.openclaw/workspace/daytrader/state/open_positions.json', 'w') as f:
    json.dump(open_positions, f, indent=2)

# Create closed positions file template
closed_positions = {
    "timestamp": datetime.utcnow().isoformat() + "+00:00",
    "positions": [],
    "total_closed_pnl": 0
}

with open('/home/sh0ter/.openclaw/workspace/daytrader/state/closed_positions.json', 'w') as f:
    json.dump(closed_positions, f, indent=2)

print("Position tracking files created.")