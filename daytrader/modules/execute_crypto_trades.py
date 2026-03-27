#!/usr/bin/env python3
"""
Crypto Trading Execution Module
Executes crypto trading signals and updates portfolio
"""

import json
import os
import sys
from datetime import datetime
from pathlib import Path

# Add project root to path
project_root = Path(__file__).parent.parent.parent
sys.path.insert(0, str(project_root))

from utils.portfolio_manager import PortfolioManager
from utils.signal_validator import SignalValidator
from utils.risk_manager import RiskManager

def load_json_file(filepath):
    """Load and parse JSON file"""
    try:
        with open(filepath, 'r') as f:
            return json.load(f)
    except Exception as e:
        print(f"Error loading {filepath}: {e}")
        return None

def save_json_file(data, filepath):
    """Save data to JSON file"""
    try:
        with open(filepath, 'w') as f:
            json.dump(data, f, indent=2)
        return True
    except Exception as e:
        print(f"Error saving {filepath}: {e}")
        return False

def execute_crypto_trades():
    """Execute pending crypto trading signals"""
    
    # Initialize managers
    portfolio_mgr = PortfolioManager()
    signal_validator = SignalValidator()
    risk_mgr = RiskManager()
    
    # Load circuit breaker
    circuit_breaker = load_json_file("/home/sh0ter/.openclaw/workspace/daytrader/state/circuit_breaker.json")
    if not circuit_breaker:
        print("ERROR: Circuit breaker not found")
        return False
    
    if not circuit_breaker.get('trading_enabled', False):
        print("ERROR: Trading is disabled by circuit breaker")
        return False
    
    # Load pending crypto signals
    signals_file = "/home/sh0ter/.openclaw/workspace/daytrader/state/crypto_signals.json"
    signals = load_json_file(signals_file)
    if signals is None:
        print("ERROR: Could not load crypto signals")
        return False
    
    # Filter NEW signals
    new_signals = [s for s in signals if s.get('status') == 'NEW']
    if not new_signals:
        print("No new crypto signals to execute")
        return True
    
    print(f"Found {len(new_signals)} new crypto signals to execute")
    
    executed_trades = []
    updated_signals = signals.copy()
    
    for signal in new_signals:
        ticker = signal.get('ticker')
        direction = signal.get('direction')
        position_size = signal.get('position_size', 10.24)  # Default from signals
        confidence = signal.get('confidence', 50)
        
        print(f"\nProcessing signal: {ticker} {direction} (confidence: {confidence}%)")
        
        # Validate signal
        if not signal_validator.validate_crypto_signal(signal):
            print(f"  ❌ Signal validation failed for {ticker}")
            signal['status'] = 'REJECTED'
            signal['execution_time'] = datetime.now().isoformat()
            continue
        
        # Check risk limits
        if not risk_mgr.check_position_limit(ticker, position_size):
            print(f"  ❌ Risk check failed for {ticker}")
            signal['status'] = 'REJECTED'
            signal['execution_time'] = datetime.now().isoformat()
            continue
        
        # Execute trade (simulated)
        try:
            # Get current price (simulated - in real implementation would call exchange API)
            current_price = get_simulated_price(ticker)
            
            # Calculate position value
            position_value_usd = position_size * current_price
            
            # Execute based on direction
            if direction == 'LONG':
                print(f"  🚀 Executing LONG on {ticker}")
                success = portfolio_mgr.buy_crypto(ticker, position_size, current_price)
            elif direction == 'SHORT':
                print(f"  🔻 Executing SHORT on {ticker}")
                success = portfolio_mgr.sell_crypto(ticker, position_size, current_price)
            else:
                print(f"  ❌ Unknown direction: {direction}")
                signal['status'] = 'REJECTED'
                continue
            
            if success:
                # Update signal status
                signal['status'] = 'EXECUTED'
                signal['execution_time'] = datetime.now().isoformat()
                signal['execution_price'] = current_price
                signal['position_value_usd'] = position_value_usd
                
                # Record trade
                trade = {
                    'timestamp': datetime.now().isoformat(),
                    'ticker': ticker,
                    'type': 'CRYPTO',
                    'direction': direction,
                    'price': current_price,
                    'size': position_size,
                    'value_usd': position_value_usd,
                    'confidence': confidence,
                    'status': 'FILLED'
                }
                executed_trades.append(trade)
                
                print(f"  ✅ Trade executed: {ticker} {direction} at ${current_price:.4f}")
            else:
                print(f"  ❌ Portfolio manager failed to execute {ticker}")
                signal['status'] = 'FAILED'
                signal['execution_time'] = datetime.now().isoformat()
                
        except Exception as e:
            print(f"  ❌ Exception executing trade for {ticker}: {e}")
            signal['status'] = 'FAILED'
            signal['execution_time'] = datetime.now().isoformat()
    
    # Save updated signals
    if save_json_file(updated_signals, signals_file):
        print(f"\n✅ Updated crypto signals saved")
    else:
        print(f"\n❌ Failed to save crypto signals")
        return False
    
    # Record trades in history
    if executed_trades:
        trades_file = "/home/sh0ter/.openclaw/workspace/daytrader/state/trade_history.json"
        existing_trades = load_json_file(trades_file) or []
        all_trades = existing_trades + executed_trades
        
        if save_json_file(all_trades, trades_file):
            print(f"✅ Recorded {len(executed_trades)} trades in history")
        else:
            print(f"❌ Failed to record trades in history")
    
    # Update P&L
    try:
        portfolio_mgr.calculate_pnl()
        print(f"✅ P&L updated")
    except Exception as e:
        print(f"❌ Failed to update P&L: {e}")
    
    print(f"\n🎯 Execution complete: {len(executed_trades)} trades executed successfully")
    return True

def get_simulated_price(ticker):
    """Simulated price lookup - in real implementation would call exchange API"""
    # Mock prices based on recent market data
    mock_prices = {
        'XRP': 2.85,
        'PEPE': 0.00001234,
        'SHIB': 0.00002567,
        'BONK': 0.00004521,
        'DOGE': 0.3256,
        'BTC': 92500.0,
        'ETH': 2850.0,
        'SOL': 205.50
    }
    
    return mock_prices.get(ticker, 1.0)  # Default to $1.0 if unknown

if __name__ == "__main__":
    success = execute_crypto_trades()
    sys.exit(0 if success else 1)