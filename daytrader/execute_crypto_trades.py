#!/usr/bin/env python3
"""
Crypto Trade Execution Script
Executes crypto buy signals from crypto_signals.json and updates portfolio
"""

import json
import sys
import os
from datetime import datetime

def load_crypto_signals():
    """Load crypto signals from state file"""
    signals_file = '/home/sh0ter/.openclaw/workspace/daytrader/state/crypto_signals.json'
    with open(signals_file, 'r') as f:
        return json.load(f)

def save_crypto_signals(signals_data):
    """Save updated crypto signals"""
    signals_file = '/home/sh0ter/.openclaw/workspace/daytrader/state/crypto_signals.json'
    with open(signals_file, 'w') as f:
        json.dump(signals_data, f, indent=2)

def load_portfolio():
    """Load current portfolio"""
    portfolio_file = '/home/sh0ter/.openclaw/workspace/daytrader/portfolio/portfolio.json'
    with open(portfolio_file, 'r') as f:
        return json.load(f)

def save_portfolio(portfolio):
    """Save updated portfolio"""
    portfolio_file = '/home/sh0ter/.openclaw/workspace/daytrader/portfolio/portfolio.json'
    with open(portfolio_file, 'w') as f:
        json.dump(portfolio, f, indent=2)

def log_transaction(signal, execution_price, quantity, cost):
    """Log transaction to history"""
    tx = {
        "timestamp": datetime.now().isoformat(),
        "signal_id": f"{signal['symbol']}_{int(datetime.now().timestamp())}",
        "symbol": signal['symbol'],
        "side": signal['type'],
        "execution_price": execution_price,
        "quantity": quantity,
        "cost": cost,
        "confidence": signal['confidence'],
        "stop_loss": signal.get('stop_loss'),
        "take_profit": signal.get('take_profit'),
        "reasoning": signal.get('reasoning', '')
    }
    
    log_file = '/home/sh0ter/.openclaw/workspace/daytrader/logs/transactions.log'
    with open(log_file, 'a') as f:
        f.write(json.dumps(tx) + '\n')

def get_current_price(symbol):
    """Get current market price for a crypto symbol (simulated)"""
    # In a real implementation, this would call an exchange API
    # For simulation, we'll use the entry_price from the signal as market price
    # This is a simplified version - in production you'd want real-time prices
    
    # Mock price data based on recent market conditions
    mock_prices = {
        'BTC': 69500.0,
        'ETH': 3600.0,
        'LINK': 17.2,
        'SOL': 175.0,
        'ADA': 0.65,
        'UNI': 11.5,
        'AVAX': 38.0
    }
    
    return mock_prices.get(symbol, 100.0)  # Default fallback

def execute_buy_signal(signal, portfolio):
    """Execute a single buy signal"""
    symbol = signal['symbol']
    
    # Check if we have enough cash
    cash_needed = signal['allocated_capital']
    if portfolio['cash'] < cash_needed:
        print(f"❌ INSUFFICIENT CASH for {symbol}: Need ${cash_needed:.2f}, have ${portfolio['cash']:.2f}")
        return False
    
    # Get current market price
    current_price = get_current_price(symbol)
    
    # Calculate quantity (crypto is typically fractional)
    quantity = cash_needed / current_price
    
    # Check if position already exists
    existing_position = None
    for pos in portfolio['positions']:
        if pos['symbol'] == symbol:
            existing_position = pos
            break
    
    if existing_position:
        # Average into existing position
        old_quantity = existing_position['quantity']
        old_cost = existing_position['cost_basis'] * old_quantity
        new_cost = cash_needed
        total_cost = old_cost + new_cost
        total_quantity = old_quantity + quantity
        
        # Update position with new average cost
        existing_position['quantity'] = total_quantity
        existing_position['cost_basis'] = total_cost / total_quantity
        existing_position['market_value'] = total_quantity * current_price
        existing_position['last_price'] = current_price
        
        print(f"➕ Averaged into existing {symbol} position:")
        print(f"   Added {quantity:.6f} @ ${current_price:.4f} = ${cash_needed:.2f}")
        print(f"   Total position: {total_quantity:.6f} @ ${existing_position['cost_basis']:.4f}")
    else:
        # Create new position
        new_position = {
            "symbol": symbol,
            "quantity": quantity,
            "cost_basis": current_price,
            "market_value": cash_needed,
            "last_price": current_price,
            "asset_class": "crypto",
            "stop_loss": signal.get('stop_loss'),
            "take_profit": signal.get('take_profit'),
            "entry_date": datetime.now().isoformat()
        }
        portfolio['positions'].append(new_position)
        print(f"📈 Opened new position in {symbol}:")
        print(f"   {quantity:.6f} @ ${current_price:.4f} = ${cash_needed:.2f}")
    
    # Update cash
    portfolio['cash'] -= cash_needed
    
    # Log transaction
    log_transaction(signal, current_price, quantity, cash_needed)
    
    # Update portfolio total value
    portfolio['total_value'] = portfolio['cash'] + sum(pos['market_value'] for pos in portfolio['positions'])
    
    print(f"💰 Cash remaining: ${portfolio['cash']:.2f}")
    return True

def main():
    """Main execution function"""
    print("🚀 Starting Crypto Trade Execution")
    print(f"Time: {datetime.now().isoformat()}")
    print("=" * 50)
    
    # Load signals and portfolio
    signals_data = load_crypto_signals()
    portfolio = load_portfolio()
    
    print(f"Initial cash: ${portfolio['cash']:.2f}")
    print(f"Available position slots: {signals_data['metadata']['portfolio_constraints']['available_slots']}")
    print()
    
    # Track executions
    executed_count = 0
    skipped_count = 0
    
    # Process signals in priority order
    ready_signals = [s for s in signals_data['signals'] if s['status'] == 'READY_FOR_EXECUTION']
    ready_signals.sort(key=lambda x: x['priority'])  # Lower priority number = higher priority
    
    for signal in ready_signals:
        if executed_count >= signals_data['metadata']['portfolio_constraints']['available_slots']:
            print(f"⚠️  Position limit reached. Skipping remaining signals.")
            break
        
        print(f"Executing {signal['symbol']} (Priority: {signal['priority']}, Confidence: {signal['confidence']:.0%})")
        print(f"Reasoning: {signal['reasoning'][:80]}...")
        
        success = execute_buy_signal(signal, portfolio)
        
        if success:
            # Update signal status
            signal['status'] = 'EXECUTED'
            signal['execution_time'] = datetime.now().isoformat()
            executed_count += 1
            print(f"✅ SUCCESS: {signal['symbol']} executed")
        else:
            signal['status'] = 'FAILED_EXECUTION'
            skipped_count += 1
            print(f"❌ FAILED: {signal['symbol']} not executed")
        
        print("-" * 40)
    
    # Save updated files
    save_portfolio(portfolio)
    save_crypto_signals(signals_data)
    
    # Print summary
    print()
    print("📊 EXECUTION SUMMARY")
    print("=" * 30)
    print(f"Signals executed: {executed_count}")
    print(f"Signals skipped: {skipped_count}")
    print(f"Final cash: ${portfolio['cash']:.2f}")
    print(f"Total positions: {len(portfolio['positions'])}")
    print(f"Portfolio value: ${portfolio['total_value']:.2f}")
    
    # Update metadata
    signals_data['metadata']['last_updated'] = datetime.now().isoformat()
    signals_data['metadata']['portfolio_constraints']['current_positions'] = len(portfolio['positions'])
    signals_data['metadata']['portfolio_constraints']['cash_available'] = portfolio['cash']
    
    save_crypto_signals(signals_data)
    
    print()
    print("✨ Crypto trade execution completed!")
    return executed_count > 0

if __name__ == '__main__':
    try:
        success = main()
        sys.exit(0 if success else 1)
    except Exception as e:
        print(f"🚨 FATAL ERROR: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)