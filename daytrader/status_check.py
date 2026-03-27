#!/usr/bin/env python3
"""
Trading System Status Check and Signal Execution
Checks current Alpaca state and prepares next execution steps
"""

import os
import sys
import json
from pathlib import Path

# Add workspace to path
workspace = Path('/home/sh0ter/.openclaw/workspace/daytrader')
sys.path.insert(0, str(workspace))

from utils.logger import setup_logger
from utils.alpaca_utils import get_alpaca_api

logger = setup_logger('status_check')

def check_alpaca_status():
    """Check current Alpaca account status"""
    try:
        api = get_alpaca_api()
        if not api:
            logger.warning("Alpaca API not available - skipping live check")
            return None
            
        # Get account info
        account = api.get_account()
        positions = api.list_positions()
        orders = api.list_orders(status='open')
        
        status = {
            'cash': float(account.cash),
            'portfolio_value': float(account.portfolio_value),
            'buying_power': float(account.buying_power),
            'positions': len(positions),
            'open_orders': len(orders),
            'daily_pl': float(account.equity) - float(account.last_equity) if account.last_equity else 0,
            'status': account.status
        }
        
        logger.info(f"Account Status: ${status['cash']:.2f} cash, {status['positions']} positions, {status['open_orders']} open orders")
        return status
        
    except Exception as e:
        logger.error(f"Error checking Alpaca status: {e}")
        return None

def load_signals():
    """Load current trading signals"""
    signals_dir = workspace / 'state'
    
    crypto_signals = []
    stock_signals = []
    
    # Load crypto signals
    crypto_file = signals_dir / 'crypto_signals.json'
    if crypto_file.exists():
        with open(crypto_file, 'r') as f:
            data = json.load(f)
            crypto_signals = data.get('signals', [])
    
    # Load stock signals
    stock_file = signals_dir / 'stock_signals.json'
    if stock_file.exists():
        with open(stock_file, 'r') as f:
            data = json.load(f)
            stock_signals = data.get('signals', [])
    
    return crypto_signals, stock_signals

def analyze_signals(crypto_signals, stock_signals):
    """Analyze signals and determine execution priority"""
    
    # Filter signals ready for execution
    ready_signals = []
    
    for signal in crypto_signals:
        if signal.get('status') in ['PENDING_EXECUTION', 'READY_FOR_EXECUTION']:
            ready_signals.append(signal)
    
    for signal in stock_signals:
        if signal.get('status') in ['PENDING_EXECUTION', 'READY_FOR_EXECUTION']:
            ready_signals.append(signal)
    
    # Sort by priority (lower number = higher priority)
    ready_signals.sort(key=lambda x: x.get('priority', 999))
    
    logger.info(f"Found {len(ready_signals)} signals ready for execution")
    for sig in ready_signals:
        logger.info(f"  - {sig['symbol']}: {sig['type']} (priority {sig.get('priority', 'N/A')}, conf: {sig.get('confidence', 'N/A')})")
    
    return ready_signals

def main():
    """Main execution"""
    logger.info("=" * 60)
    logger.info("TRADING SYSTEM STATUS CHECK")
    logger.info("=" * 60)
    
    # Check Alpaca status
    alpaca_status = check_alpaca_status()
    
    # Load signals
    crypto_signals, stock_signals = load_signals()
    logger.info(f"Loaded {len(crypto_signals)} crypto signals, {len(stock_signals)} stock signals")
    
    # Analyze ready signals
    ready_signals = analyze_signals(crypto_signals, stock_signals)
    
    # Determine next actions
    if not ready_signals:
        logger.info("No signals ready for execution")
        return
    
    if not alpaca_status:
        logger.warning("Cannot verify Alpaca status - execution may be simulated or offline")
        print("\n=== NEXT ACTIONS ===")
        for signal in ready_signals[:3]:  # Show top 3
            print(f"- Execute {signal['symbol']} {signal['type']} (confidence: {signal.get('confidence', 'N/A')})")
        return
    
    # Check capital availability
    cash = alpaca_status['cash']
    logger.info(f"Available cash: ${cash:.2f}")
    
    print("\n=== EXECUTION PLAN ===")
    total_needed = 0
    for signal in ready_signals:
        allocated = signal.get('allocated_capital', 0)
        total_needed += allocated
        status = "✓ CAN EXECUTE" if cash >= allocated else "✗ INSUFFICIENT CASH"
        print(f"{signal['symbol']:6} {signal['type']:6} ${allocated:8.2f} - {status}")
    
    print(f"\nTotal needed: ${total_needed:.2f}")
    print(f"Available: ${cash:.2f}")
    
    if cash < total_needed:
        print(f"\n⚠️  Capital shortfall: ${total_needed - cash:.2f}")
        print("Will execute highest priority signals first")
    
    # Show top priority signal to execute
    if ready_signals:
        top_signal = ready_signals[0]
        print(f"\n🎯 NEXT EXECUTION: {top_signal['symbol']} {top_signal['type']}")
        print(f"   Confidence: {top_signal.get('confidence', 'N/A')}")
        print(f"   Position size: {top_signal.get('position_size', 'N/A')}")
        print(f"   Entry: {top_signal.get('entry_price', 'N/A')}")
        print(f"   Stop: {top_signal.get('stop_loss', 'N/A')}")
        print(f"   Target: {top_signal.get('take_profit', 'N/A')}")

if __name__ == '__main__':
    main()