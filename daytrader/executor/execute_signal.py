import os
import json
import time
from datetime import datetime
import sys

# Add the project root to path to import modules
sys.path.insert(0, '/home/sh0ter/.openclaw/workspace/daytrader')

try:
    from config.config import Config
    from providers.alpaca import AlpacaProvider
    from providers.binance import BinanceProvider
except ImportError as e:
    print(f"Import error: {e}")
    sys.exit(1)

class SignalExecutor:
    def __init__(self):
        self.config = Config()
        self.alpaca = AlpacaProvider()
        self.binance = BinanceProvider()
        self.history_file = '/home/sh0ter/.openclaw/workspace/daytrader/state/execution_history.json'
        self.execution_history = self.load_execution_history()
        
    def load_execution_history(self):
        """Load execution history from file or create if doesn't exist"""
        if os.path.exists(self.history_file):
            try:
                with open(self.history_file, 'r') as f:
                    return json.load(f)
            except:
                return {"executed_signals": [], "last_updated": None}
        return {"executed_signals": [], "last_updated": None}
    
    def save_execution_history(self):
        """Save execution history to file"""
        os.makedirs(os.path.dirname(self.history_file), exist_ok=True)
        with open(self.history_file, 'w') as f:
            json.dump(self.execution_history, f, indent=2)
    
    def execute_stock_signal(self, signal):
        """Execute a stock signal via Alpaca"""
        try:
            symbol = signal['symbol']
            order_type = signal['order_type']
            side = signal['side']
            
            print(f"Executing stock signal: {symbol} {side} {order_type}")
            
            if order_type == 'market':
                result = self.alpaca.place_market_order(
                    symbol=symbol,
                    side=side,
                    qty=signal.get('qty'),
                    notional=signal.get('notional')
                )
            elif order_type == 'limit':
                result = self.alpaca.place_limit_order(
                    symbol=symbol,
                    side=side,
                    limit_price=signal['limit_price'],
                    qty=signal.get('qty'),
                    notional=signal.get('notional')
                )
            else:
                raise ValueError(f"Unsupported order type: {order_type}")
            
            if result and 'id' in result:
                print(f"✓ Order placed successfully: {result['id']}")
                return {
                    'success': True,
                    'order_id': result['id'],
                    'status': result.get('status', 'pending'),
                    'filled_qty': result.get('filled_qty', 0),
                    'filled_avg_price': result.get('filled_avg_price')
                }
            else:
                print(f"✗ Order failed: {result}")
                return {'success': False, 'error': str(result)}
                
        except Exception as e:
            print(f"✗ Exception executing stock signal: {e}")
            return {'success': False, 'error': str(e)}
    
    def execute_crypto_signal(self, signal):
        """Execute a crypto signal via Binance"""
        try:
            symbol = signal['symbol']
            order_type = signal['order_type']
            side = signal['side']
            
            print(f"Executing crypto signal: {symbol} {side} {order_type}")
            
            if order_type == 'market':
                result = self.binance.place_market_order(
                    symbol=symbol,
                    side=side,
                    quantity=signal.get('qty')
                )
            elif order_type == 'limit':
                result = self.binance.place_limit_order(
                    symbol=symbol,
                    side=side,
                    price=signal['limit_price'],
                    quantity=signal.get('qty')
                )
            else:
                raise ValueError(f"Unsupported order type: {order_type}")
            
            if result and 'orderId' in result:
                print(f"✓ Order placed successfully: {result['orderId']}")
                return {
                    'success': True,
                    'order_id': result['orderId'],
                    'status': result.get('status', 'NEW'),
                    'executed_qty': result.get('executedQty', 0),
                    'avg_price': result.get('avgPrice')
                }
            else:
                print(f"✗ Order failed: {result}")
                return {'success': False, 'error': str(result)}
                
        except Exception as e:
            print(f"✗ Exception executing crypto signal: {e}")
            return {'success': False, 'error': str(e)}
    
    def execute_signal(self, signal_id, signal_data):
        """Execute a signal and record it in history"""
        print(f"\n{'='*60}")
        print(f"Executing Signal: {signal_id}")
        print(f"{'='*60}")
        
        # Skip if already executed
        if any(e['signal_id'] == signal_id for e in self.execution_history['executed_signals']):
            print(f"Signal {signal_id} already executed, skipping")
            return False
        
        # Execute based on asset type
        asset_type = signal_data.get('asset_type', 'stock')
        
        if asset_type == 'stock':
            execution_result = self.execute_stock_signal(signal_data)
        elif asset_type == 'crypto':
            execution_result = self.execute_crypto_signal(signal_data)
        else:
            execution_result = {'success': False, 'error': f"Unknown asset type: {asset_type}"}
        
        # Record execution
        execution_record = {
            'signal_id': signal_id,
            'timestamp': datetime.now().isoformat(),
            'signal_data': signal_data,
            'result': execution_result
        }
        
        self.execution_history['executed_signals'].append(execution_record)
        self.execution_history['last_updated'] = datetime.now().isoformat()
        self.save_execution_history()
        
        print(f"Execution {'✓ SUCCEEDED' if execution_result['success'] else '✗ FAILED'}")
        return execution_result['success']
    
    def execute_pending_signals(self):
        """Execute all pending signals from signal files"""
        print("Loading pending signals...")
        
        # Load stock signals
        stock_signals_file = '/home/sh0ter/.openclaw/workspace/daytrader/state/stock_signals.json'
        crypto_signals_file = '/home/sh0ter/.openclaw/workspace/daytrader/state/crypto_signals.json'
        
        signals_to_execute = []
        
        if os.path.exists(stock_signals_file):
            with open(stock_signals_file, 'r') as f:
                stock_data = json.load(f)
                for signal_id, signal in stock_data.items():
                    if signal.get('status') == 'NEW':
                        signals_to_execute.append((signal_id, signal))
        
        if os.path.exists(crypto_signals_file):
            with open(crypto_signals_file, 'r') as f:
                crypto_data = json.load(f)
                for signal_id, signal in crypto_data.items():
                    if signal.get('status') == 'NEW':
                        signals_to_execute.append((signal_id, signal))
        
        # Sort by confidence (highest first)
        signals_to_execute.sort(key=lambda x: x[1].get('confidence', 0), reverse=True)
        
        print(f"Found {len(signals_to_execute)} pending signals to execute")
        
        # Execute each signal
        results = []
        for signal_id, signal in signals_to_execute:
            # Check for manual execution requirement
            if signal.get('manual_execution', False):
                print(f"\n⚠️  Signal {signal_id} requires MANUAL execution")
                result = {
                    'signal_id': signal_id,
                    'status': 'MANUAL_REQUIRED',
                    'reason': 'Manual execution required for this signal type'
                }
                results.append(result)
                continue
            
            # Execute the signal
            success = self.execute_signal(signal_id, signal)
            result = {
                'signal_id': signal_id,
                'status': 'EXECUTED' if success else 'FAILED',
                'success': success
            }
            results.append(result)
        
        return results

def main():
    """Main execution function"""
    print("🚀 OpenClaw Signal Executor")
    print("="*60)
    
    executor = SignalExecutor()
    
    # Check if specific signal ID provided
    if len(sys.argv) > 2 and sys.argv[1] == '--signal_id':
        signal_id = sys.argv[2]
        print(f"Executing specific signal: {signal_id}")
        
        # Load the signal from files
        stock_signals_file = '/home/sh0ter/.openclaw/workspace/daytrader/state/stock_signals.json'
        crypto_signals_file = '/home/sh0ter/.openclaw/workspace/daytrader/state/crypto_signals.json'
        
        signal_data = None
        if os.path.exists(stock_signals_file):
            with open(stock_signals_file, 'r') as f:
                stock_data = json.load(f)
                if signal_id in stock_data:
                    signal_data = stock_data[signal_id]
        
        if not signal_data and os.path.exists(crypto_signals_file):
            with open(crypto_signals_file, 'r') as f:
                crypto_data = json.load(f)
                if signal_id in crypto_data:
                    signal_data = crypto_data[signal_id]
        
        if signal_data:
            executor.execute_signal(signal_id, signal_data)
        else:
            print(f"Signal {signal_id} not found in pending signals")
            sys.exit(1)
    else:
        # Execute all pending signals
        results = executor.execute_pending_signals()
        
        print(f"\n{'='*60}")
        print("EXECUTION SUMMARY")
        print(f"{'='*60}")
        for result in results:
            status_icon = "✓" if result.get('success') else "⚠️" if result.get('status') == 'MANUAL_REQUIRED' else "✗"
            print(f"{status_icon} {result['signal_id']}: {result['status']}")
        
        executed_count = sum(1 for r in results if r.get('success'))
        manual_count = sum(1 for r in results if r.get('status') == 'MANUAL_REQUIRED')
        failed_count = sum(1 for r in results if not r.get('success') and r.get('status') != 'MANUAL_REQUIRED')
        
        print(f"\nTotal: {len(results)} | Executed: {executed_count} | Manual: {manual_count} | Failed: {failed_count}")

if __name__ == "__main__":
    main()