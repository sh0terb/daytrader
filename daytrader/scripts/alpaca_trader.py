#!/usr/bin/env python3
"""
Alpaca Trading Helper for DayTrader Executor Agent
Provides functions to interact with Alpaca paper trading account.
"""

import os
import sys
import json
from datetime import datetime, timezone
from dotenv import load_dotenv

# Load environment variables
load_dotenv('/home/sh0ter/.openclaw/workspace/daytrader/.env')

try:
    from alpaca.trading.client import TradingClient
    from alpaca.trading.requests import MarketOrderRequest, LimitOrderRequest, GetOrdersRequest
    from alpaca.trading.enums import OrderSide, TimeInForce, QueryOrderStatus
except ImportError:
    print("Error: alpaca-py not installed. Run: pip install alpaca-py")
    sys.exit(1)

class AlpacaTrader:
    def __init__(self):
        self.client = TradingClient(
            os.environ.get('ALPACA_API_KEY'),
            os.environ.get('ALPACA_SECRET_KEY'),
            paper=True
        )
    
    def get_account(self):
        """Get account info."""
        account = self.client.get_account()
        return {
            'equity': float(account.equity),
            'cash': float(account.cash),
            'buying_power': float(account.buying_power),
            'pattern_day_trader': account.pattern_day_trader,
            'trading_blocked': account.trading_blocked
        }
    
    def get_positions(self):
        """Get all positions."""
        positions = self.client.get_all_positions()
        result = {}
        for pos in positions:
            symbol = pos.symbol.replace('/', '')  # Normalize symbol format
            result[symbol] = {
                'symbol': pos.symbol,
                'quantity': float(pos.qty),
                'entry_price': float(pos.avg_entry_price),
                'current_price': float(pos.current_price),
                'market_value': float(pos.market_value),
                'cost_basis': float(pos.cost_basis),
                'unrealized_pnl': float(pos.unrealized_pl),
                'unrealized_pnl_pct': float(pos.unrealized_plpc) * 100
            }
        return result
    
    def get_open_orders(self):
        """Get all open orders."""
        orders = self.client.get_orders(filter=GetOrdersRequest(status=QueryOrderStatus.OPEN))
        result = []
        for order in orders:
            result.append({
                'id': str(order.id),
                'symbol': order.symbol,
                'side': str(order.side).split('.')[-1].lower(),
                'quantity': float(order.qty),
                'filled_qty': float(order.filled_qty) if order.filled_qty else 0,
                'limit_price': float(order.limit_price) if order.limit_price else None,
                'type': str(order.type).split('.')[-1].lower(),
                'status': str(order.status).split('.')[-1].lower(),
                'created_at': str(order.created_at)
            })
        return result
    
    def place_market_order(self, symbol, side, quantity):
        """Place a market order."""
        try:
            # Normalize symbol for Alpaca (remove / if present)
            alpaca_symbol = symbol.replace('/', '')
            
            # Use GTC for crypto (DAY is invalid for crypto)
            tif = TimeInForce.GTC if '/' in symbol or symbol.upper().endswith('USD') or symbol.upper() in ['BTCUSD', 'ETHUSD', 'SOLUSD', 'DOGEUSD', 'BTC', 'ETH', 'SOL', 'DOGE'] else TimeInForce.DAY
            order_data = MarketOrderRequest(
                symbol=alpaca_symbol,
                qty=quantity,
                side=OrderSide.BUY if side.lower() == 'buy' else OrderSide.SELL,
                time_in_force=tif
            )
            
            order = self.client.submit_order(order_data)
            return {
                'success': True,
                'order_id': str(order.id),
                'symbol': order.symbol,
                'side': str(order.side).split('.')[-1].lower(),
                'quantity': float(order.qty),
                'type': 'market',
                'status': str(order.status).split('.')[-1].lower(),
                'created_at': str(order.created_at)
            }
        except Exception as e:
            return {
                'success': False,
                'error': str(e)
            }
    
    def place_limit_order(self, symbol, side, quantity, limit_price):
        """Place a limit order."""
        try:
            # Normalize symbol for Alpaca (remove / if present)
            alpaca_symbol = symbol.replace('/', '')
            
            order_data = LimitOrderRequest(
                symbol=alpaca_symbol,
                qty=quantity,
                side=OrderSide.BUY if side.lower() == 'buy' else OrderSide.SELL,
                time_in_force=TimeInForce.DAY,
                limit_price=limit_price
            )
            
            order = self.client.submit_order(order_data)
            return {
                'success': True,
                'order_id': str(order.id),
                'symbol': order.symbol,
                'side': str(order.side).split('.')[-1].lower(),
                'quantity': float(order.qty),
                'limit_price': float(order.limit_price),
                'type': 'limit',
                'status': str(order.status).split('.')[-1].lower(),
                'created_at': str(order.created_at)
            }
        except Exception as e:
            return {
                'success': False,
                'error': str(e)
            }
    
    def cancel_order(self, order_id):
        """Cancel an order."""
        try:
            self.client.cancel_order_by_id(order_id)
            return {'success': True, 'order_id': order_id}
        except Exception as e:
            return {'success': False, 'error': str(e)}
    
    def cancel_all_orders(self):
        """Cancel all open orders."""
        try:
            self.client.cancel_orders()
            return {'success': True}
        except Exception as e:
            return {'success': False, 'error': str(e)}
    
    def close_position(self, symbol, quantity=None):
        """Close a position (sell all or partial)."""
        try:
            alpaca_symbol = symbol.replace('/', '')
            if quantity:
                # Partial close - place market sell
                return self.place_market_order(alpaca_symbol, 'sell', quantity)
            else:
                # Full close
                self.client.close_position(alpaca_symbol)
                return {'success': True, 'symbol': alpaca_symbol, 'action': 'close_all'}
        except Exception as e:
            return {'success': False, 'error': str(e)}
    
    def sync_state(self):
        """Sync local state file with Alpaca account."""
        account = self.get_account()
        positions = self.get_positions()
        orders = self.get_open_orders()
        
        state = {
            'timestamp': datetime.now(timezone.utc).isoformat().replace('+00:00', 'Z'),
            'source': 'alpaca_paper_api',
            'account': account,
            'positions': positions,
            'open_orders': orders,
            'circuit_breaker': {
                'tier': 'green' if account['equity'] >= 95 else ('yellow' if account['equity'] >= 90 else 'red'),
                'equity_threshold': 95.0,
                'current_equity': account['equity'],
                'can_trade': account['equity'] >= 90 and not account['trading_blocked']
            }
        }
        
        # Write to state file
        state_path = '/home/sh0ter/.openclaw/workspace/daytrader/state/current_state.json'
        with open(state_path, 'w') as f:
            json.dump(state, f, indent=2)
        
        return state


def main():
    """CLI interface for testing."""
    trader = AlpacaTrader()
    
    if len(sys.argv) < 2:
        # Default: sync state
        state = trader.sync_state()
        print(json.dumps(state, indent=2))
        return
    
    command = sys.argv[1]
    
    if command == 'account':
        result = trader.get_account()
    elif command == 'positions':
        result = trader.get_positions()
    elif command == 'orders':
        result = trader.get_open_orders()
    elif command == 'sync':
        result = trader.sync_state()
    elif command == 'buy':
        if len(sys.argv) < 4:
            print("Usage: buy <symbol> <quantity> [limit_price]")
            return
        symbol = sys.argv[2]
        quantity = float(sys.argv[3])
        if len(sys.argv) > 4:
            result = trader.place_limit_order(symbol, 'buy', quantity, float(sys.argv[4]))
        else:
            result = trader.place_market_order(symbol, 'buy', quantity)
    elif command == 'sell':
        if len(sys.argv) < 4:
            print("Usage: sell <symbol> <quantity> [limit_price]")
            return
        symbol = sys.argv[2]
        quantity = float(sys.argv[3])
        if len(sys.argv) > 4:
            result = trader.place_limit_order(symbol, 'sell', quantity, float(sys.argv[4]))
        else:
            result = trader.place_market_order(symbol, 'sell', quantity)
    elif command == 'cancel':
        if len(sys.argv) < 3:
            result = trader.cancel_all_orders()
        else:
            result = trader.cancel_order(sys.argv[2])
    elif command == 'close':
        if len(sys.argv) < 3:
            print("Usage: close <symbol> [quantity]")
            return
        symbol = sys.argv[2]
        quantity = float(sys.argv[3]) if len(sys.argv) > 3 else None
        result = trader.close_position(symbol, quantity)
    else:
        result = {'error': f'Unknown command: {command}'}
    
    print(json.dumps(result, indent=2))


if __name__ == '__main__':
    main()