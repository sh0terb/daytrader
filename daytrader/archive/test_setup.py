"""
Test script to verify setup and configuration.
"""
import asyncio
import os
import sys
from datetime import datetime


def test_imports():
    """Test that all required modules can be imported."""
    print("\n📦 Testing imports...")
    
    modules = [
        ('config', 'Configuration module'),
        ('logger', 'Logging module'),
        ('utils', 'Utility functions'),
        ('indicators', 'Technical indicators'),
        ('strategy', 'Trading strategies'),
        ('scanner', 'Market scanner'),
        ('broker', 'Broker interface'),
        ('trader', 'Trading bot'),
        ('discord_bot', 'Discord integration'),
        ('dashboard', 'Terminal dashboard'),
        ('backtest', 'Backtesting'),
    ]
    
    failures = []
    for module_name, description in modules:
        try:
            __import__(module_name)
            print(f"  ✅ {module_name} - {description}")
        except ImportError as e:
            print(f"  ❌ {module_name} - {description}: {e}")
            failures.append((module_name, str(e)))
    
    return len(failures) == 0


def test_environment():
    """Test environment variables."""
    print("\n🔑 Testing environment...")
    
    api_key = os.getenv('ALPACA_API_KEY')
    secret_key = os.getenv('ALPACA_SECRET_KEY')
    
    if api_key:
        print(f"  ✅ ALPACA_API_KEY: {'*' * 8}{api_key[-4:]}")
    else:
        print("  ⚠️  ALPACA_API_KEY: Not set")
    
    if secret_key:
        print(f"  ✅ ALPACA_SECRET_KEY: {'*' * 8}{secret_key[-4:]}")
    else:
        print("  ⚠️  ALPACA_SECRET_KEY: Not set")
    
    if api_key and secret_key:
        print("  ✅ API keys configured")
        return True
    else:
        print("  ❌ API keys not configured")
        return False


async def test_alpaca_connection():
    """Test Alpaca API connection."""
    print("\n🌐 Testing Alpaca connection...")
    
    try:
        from broker import AlpacaBroker
        
        broker = AlpacaBroker(paper=True)
        
        # Test connection
        account = await broker.get_account()
        if account:
            print(f"  ✅ Connected to Alpaca")
            print(f"  ✅ Account status: {account.get('status', 'unknown')}")
            print(f"  ✅ Buying power: ${float(account.get('buying_power', 0)):,.2f}")
            return True
        else:
            print("  ❌ Could not get account info")
            return False
            
    except Exception as e:
        print(f"  ❌ Connection failed: {e}")
        return False


async def test_market_data():
    """Test market data retrieval."""
    print("\n📊 Testing market data...")
    
    try:
        from broker import AlpacaBroker
        from datetime import datetime, timedelta
        
        broker = AlpacaBroker(paper=True)
        
        # Test getting bars
        end = datetime.now()
        start = end - timedelta(days=5)
        
        symbols = ['SPY', 'AAPL']
        for symbol in symbols:
            bars = await broker.get_bars(symbol, start, end)
            if bars:
                print(f"  ✅ {symbol}: {len(bars)} bars retrieved")
            else:
                print(f"  ⚠️  {symbol}: No data")
        
        return True
        
    except Exception as e:
        print(f"  ❌ Market data test failed: {e}")
        return False


async def test_scanner():
    """Test market scanner."""
    print("\n🔍 Testing scanner...")
    
    try:
        from broker import AlpacaBroker
        from scanner import MarketScanner
        
        broker = AlpacaBroker(paper=True)
        scanner = MarketScanner(broker)
        
        # Test single symbol scan
        symbol = 'AAPL'
        opportunities = await scanner.scan_symbol(symbol)
        
        if opportunities:
            print(f"  ✅ Scanner found {len(opportunities)} opportunities for {symbol}")
            for opp in opportunities[:3]:
                print(f"     - {opp['signal']} (confidence: {opp['confidence']:.2f})")
        else:
            print(f"  ⚠️  No opportunities found for {symbol}")
        
        return True
        
    except Exception as e:
        print(f"  ❌ Scanner test failed: {e}")
        return False


async def test_strategy():
    """Test trading strategy."""
    print("\n📈 Testing strategy...")
    
    try:
        from broker import AlpacaBroker
        from strategy import MomentumStrategy
        from datetime import datetime, timedelta
        
        broker = AlpacaBroker(paper=True)
        strategy = MomentumStrategy()
        
        # Get data for testing
        end = datetime.now()
        start = end - timedelta(days=30)
        
        symbol = 'SPY'
        bars = await broker.get_bars(symbol, start, end)
        
        if bars:
            import pandas as pd
            df = pd.DataFrame(bars)
            df['timestamp'] = pd.to_datetime(df['timestamp'])
            df = df.set_index('timestamp')
            
            signal = await strategy.generate_signal(symbol, df)
            
            if signal:
                print(f"  ✅ Strategy generated signal: {signal.signal}")
                print(f"     Symbol: {signal.symbol}")
                print(f"     Confidence: {signal.confidence:.2f}")
            else:
                print(f"  ⚠️  No signal generated (market may be flat)")
        else:
            print(f"  ⚠️  No data available for test")
        
        return True
        
    except Exception as e:
        print(f"  ❌ Strategy test failed: {e}")
        return False


def test_config():
    """Test configuration."""
    print("\n⚙️  Testing configuration...")
    
    try:
        from config import (
            MAX_POSITIONS,
            MAX_POSITION_SIZE,
            MAX_TRADES_PER_DAY,
            STOP_LOSS_PERCENT,
            TAKE_PROFIT_PERCENT,
            TRADE_SYMBOLS
        )
        
        print(f"  ✅ Max positions: {MAX_POSITIONS}")
        print(f"  ✅ Max position size: {MAX_POSITION_SIZE}")
        print(f"  ✅ Max trades/day: {MAX_TRADES_PER_DAY}")
        print(f"  ✅ Stop loss: {STOP_LOSS_PERCENT}%")
        print(f"  ✅ Take profit: {TAKE_PROFIT_PERCENT}%")
        print(f"  ✅ Trade symbols: {len(TRADE_SYMBOLS)} configured")
        
        return True
        
    except Exception as e:
        print(f"  ❌ Configuration test failed: {e}")
        return False


async def run_tests():
    """Run all tests."""
    print("=" * 60)
    print("  Day Trading Bot - Test Suite")
    print("=" * 60)
    
    results = {}
    
    # Run sync tests
    results['imports'] = test_imports()
    results['environment'] = test_environment()
    results['config'] = test_config()
    
    # Run async tests if environment is configured
    if results['environment']:
        results['connection'] = await test_alpaca_connection()
        
        if results['connection']:
            results['market_data'] = await test_market_data()
            results['scanner'] = await test_scanner()
            results['strategy'] = await test_strategy()
    
    # Summary
    print("\n" + "=" * 60)
    print("  Test Summary")
    print("=" * 60)
    
    passed = sum(1 for v in results.values() if v)
    total = len(results)
    
    for test, result in results.items():
        status = "✅ PASS" if result else "❌ FAIL"
        print(f"  {test:<20} {status}")
    
    print(f"\n  Results: {passed}/{total} tests passed")
    
    if passed == total:
        print("\n  ✅ All tests passed! Ready to trade.")
        return 0
    else:
        print("\n  ⚠️  Some tests failed. Please check configuration.")
        return 1


if __name__ == '__main__':
    exit_code = asyncio.run(run_tests())
    sys.exit(exit_code)