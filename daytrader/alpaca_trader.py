#!/usr/bin/env python3
"""
Alpaca Trading API Client
Handles order placement, position checking, and order status tracking
"""

import json
import time
import os
import sys
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Tuple
import requests

# Add parent directory to path for imports
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from utils.timezone import get_est_now, format_est_timestamp, is_market_open

class AlpacaTrader:
    def __init__(self, paper: bool = True):
        """
        Initialize Alpaca Trader client
        
        Args:
            paper: Use paper trading mode (default: True)
        """
        self.paper = paper
        
        # API endpoints
        if paper:
            self.base_url = "https://paper-api.alpaca.markets"
            self.data_url = "https://data.alpaca.markets"
        else:
            self.base_url = "https://api.alpaca.markets"
            self.data_url = "https://data.alpaca.markets"
        
        # Load API credentials from environment or config
        self.api_key = os.getenv('ALPACA_API_KEY', '')
        self.api_secret = os.getenv('ALPACA_API_SECRET', '')
        
        if not self.api_key or not self.api_secret:
            try:
                with open('/home/sh0ter/.openclaw/workspace/daytrader/config/alpaca_config.json', 'r') as f:
                    config = json.load(f)
                    self.api_key = config.get('api_key', '')
                    self.api_secret = config.get('api_secret', '')
                    if paper:
                        self.api_key = config.get('paper_api_key', self.api_key)
                        self.api_secret = config.get('paper_api_secret', self.api_secret)
            except:
                pass
        
        if not self.api_key or not self.api_secret:
            raise ValueError("Alpaca API credentials not found. Set ALPACA_API_KEY and ALPACA_API_SECRET environment variables or create config/alpaca_config.json")
        
        self.headers = {
            "APCA-API-KEY-ID": self.api_key,
            "APCA-API-SECRET-KEY": self.api_secret
        }
        
        # State file paths
        self.orders_file = '/home/sh0ter/.openclaw/workspace/daytrader/state/orders.json'
        self.positions_file = '/home/sh0ter/.openclaw/workspace/daytrader/state/portfolio.json'
        
        # Ensure state directory exists
        os.makedirs(os.path.dirname(self.orders_file), exist_ok=True)
    
    def _make_request(self, method: str, endpoint: str, data: Dict = None, base_url: str = None) -> Optional[Dict]:
        """
        Make API request to Alpaca
        
        Args:
            method: HTTP method (GET, POST, etc.)
            endpoint: API endpoint
            data: Request payload
            base_url: Base URL to use (defaults to trading API)
        
        Returns:
            Response data as dictionary or None on error
        """
        if base_url is None:
            base_url = self.base_url
        
        url = f"{base_url}{endpoint}"
        
        try:
            if method.upper() == "GET":
                response = requests.get(url, headers=self.headers, timeout=30)
            elif method.upper() == "POST":
                response = requests.post(url, headers=self.headers, json=data, timeout=30)
            elif method.upper() == "DELETE":
                response = requests.delete(url, headers=self.headers, timeout=30)
            else:
                print(f"❌ Unsupported HTTP method: {method}")
                return None
            
            response.raise_for_status()
            return response.json()
            
        except requests.exceptions.RequestException as e:
            print(f"��� API request failed: {e}")
            if hasattr(e, 'response') and e.response is not None:
                try:
                    error_detail = e.response.json()
                    print(f"❌ Error details: {error_detail}")
                except:
                    print(f"❌ Response text: {e.response.text}")
            return None
        except Exception as e:
            print(f"❌ Unexpected error: {e}")
            return None
    
    def place_order(
        self,
        symbol: str,
        side: str,
        quantity: float,
        order_type: str = "market",
        limit_price: float = None,
        stop_price: float = None,
        time_in_force: str = "day",
        extended_hours: bool = False,
        client_order_id: str = None
    ) -> Tuple[bool, Optional[str], Optional[Dict]]:
        """
        Place a new order
        
        Args:
            symbol: Trading symbol (e.g., 'AAPL', 'BTCUSD')
            side: 'buy' or 'sell'
            quantity: Order quantity
            order_type: 'market', 'limit', 'stop', 'stop_limit'
            limit_price: Limit price (for limit orders)
            stop_price: Stop price (for stop orders)
            time_in_force: 'day', 'gtc', 'opg', 'cls', 'ioc', 'fok'
            extended_hours: Allow trading in extended hours
            client_order_id: Custom order ID for tracking
        
        Returns:
            Tuple of (success, order_id, order_data)
        """
        print(f"📤 Placing {order_type} {side} order for {quantity} {symbol}...")
        
        # Validate inputs
        if side.lower() not in ['buy', 'sell']:
            print(f"❌ Invalid side: {side}. Must be 'buy' or 'sell'")
            return False, None, None
        
        if order_type.lower() not in ['market', 'limit', 'stop', 'stop_limit']:
            print(f"❌ Invalid order type: {order_type}")
            return False, None, None
        
        # Build order payload
        order_data = {
            "symbol": symbol.upper(),
            "qty": quantity,
            "side": side.lower(),
            "type": order_type.lower(),
            "time_in_force": time_in_force,
        }
        
        # Add conditional fields
        if limit_price is not None:
            order_data["limit_price"] = limit_price
        
        if stop_price is not None:
            order_data["stop_price"] = stop_price
        
        if extended_hours:
            order_data["extended_hours"] = True
        
        if client_order_id:
            order_data["client_order_id"] = client_order_id
        
        # Submit order
        result = self._make_request("POST", "/v2/orders", order_data)
        
        if result is None:
            print(f"❌ Failed to place order")
            return False, None, None
        
        order_id = result.get('id')
        status = result.get('status', 'unknown')
        
        print(f"✅ Order placed successfully: ID={order_id}, Status={status}")
        
        # Save order to state file
        self._save_order_to_state(result)
        
        return True, order_id, result
    
    def _save_order_to_state(self, order_data: Dict):
        """Save order to orders.json state file"""
        try:
            # Load existing orders
            if os.path.exists(self.orders_file):
                with open(self.orders_file, 'r') as f:
                    state = json.load(f)
            else:
                state = {"timestamp": format_est_timestamp(), "orders": []}
            
            # Add new order
            order_record = {
                "order_id": order_data.get('id'),
                "client_order_id": order_data.get('client_order_id'),
                "symbol": order_data.get('symbol'),
                "side": order_data.get('side'),
                "quantity": order_data.get('qty'),
                "filled_qty": order_data.get('filled_qty', 0),
                "order_type": order_data.get('type'),
                "limit_price": order_data.get('limit_price'),
                "stop_price": order_data.get('stop_price'),
                "status": order_data.get('status'),
                "timestamp": order_data.get('submitted_at', format_est_timestamp()),
                "last_updated": format_est_timestamp(),
                "notes": f"Order placed via alpaca_trader.py"
            }
            
            # Update if exists, else add
            existing_idx = None
            for i, order in enumerate(state['orders']):
                if order['order_id'] == order_record['order_id']:
                    existing_idx = i
                    break
            
            if existing_idx is not None:
                state['orders'][existing_idx] = order_record
            else:
                state['orders'].append(order_record)
            
            # Save back
            with open(self.orders_file, 'w') as f:
                json.dump(state, f, indent=2)
                
        except Exception as e:
            print(f"⚠️  Warning: Could not save order to state file: {e}")
    
    def check_positions(self) -> Tuple[bool, Optional[Dict]]:
        """
        Get current account positions
        
        Returns:
            Tuple of (success, positions_data)
        """
        print("📊 Checking current positions...")
        
        # Get positions from API
        positions = self._make_request("GET", "/v2/positions")
        
        if positions is None:
            print("❌ Failed to get positions")
            return False, None
        
        # Get account info for cash balance
        account = self._make_request("GET", "/v2/account")
        
        if account is None:
            print("❌ Failed to get account info")
            return False, None
        
        # Build portfolio data structure
        portfolio_data = {
            "timestamp": format_est_timestamp(),
            "account": {
                "equity": float(account.get('equity', 0)),
                "cash": float(account.get('cash', 0)),
                "buying_power": float(account.get('buying_power', 0))
            },
            "positions": [],
            "summary": {
                "total_positions": len(positions),
                "total_value": 0.0,
                "total_unrealized_pnl": 0.0,
                "position_limit_violation": False,
                "position_limit_max": 10,
                "positions_over_limit": 0
            }
        }
        
        total_value = 0
        total_pnl = 0
        
        for pos in positions:
            symbol = pos.get('symbol')
            qty = float(pos.get('qty', 0))
            entry_price = float(pos.get('avg_entry_price', 0))
            current_price = float(pos.get('current_price', 0))
            market_value = float(pos.get('market_value', 0))
            unrealized_pnl = float(pos.get('unrealized_pl', 0))
            unrealized_pnl_pct = float(pos.get('unrealized_plpc', 0))
            
            position_data = {
                "symbol": symbol,
                "quantity": qty,
                "entry_price": entry_price,
                "current_price": current_price,
                "market_value": market_value,
                "unrealized_pnl": unrealized_pnl,
                "unrealized_pnl_pct": unrealized_pnl_pct
            }
            
            portfolio_data['positions'].append(position_data)
            total_value += market_value
            total_pnl += unrealized_pnl
        
        portfolio_data['summary']['total_value'] = total_value
        portfolio_data['summary']['total_unrealized_pnl'] = total_pnl
        
        # Save to state file
        try:
            with open(self.positions_file, 'w') as f:
                json.dump(portfolio_data, f, indent=2)
            print(f"✅ Positions saved to {self.positions_file}")
        except Exception as e:
            print(f"⚠️  Warning: Could not save positions to state file: {e}")
        
        print(f"✅ Found {len(positions)} positions, Total value: ${total_value:.2f}")
        return True, portfolio_data
    
    def check_order_status(self, order_id: str = None) -> Tuple[bool, Optional[Dict]]:
        """
        Check status of order(s)
        
        Args:
            order_id: Specific order ID to check, or None for all open orders
        
        Returns:
            Tuple of (success, order_data)
        """
        if order_id:
            print(f"🔍 Checking status for order {order_id}...")
            endpoint = f"/v2/orders/{order_id}"
        else:
            print("🔍 Checking all open orders...")
            endpoint = "/v2/orders?status=open"
        
        result = self._make_request("GET", endpoint)
        
        if result is None:
            print("❌ Failed to check order status")
            return False, None
        
        if order_id:
            # Single order
            status = result.get('status')
            print(f"✅ Order {order_id} status: {status}")
            return True, result
        else:
            # List of orders
            print(f"✅ Found {len(result)} open orders")
            return True, result
    
    def cancel_order(self, order_id: str) -> bool:
        """
        Cancel an existing order
        
        Args:
            order_id: Order ID to cancel
        
        Returns:
            True if successful
        """
        print(f"❌ Canceling order {order_id}...")
        
        result = self._make_request("DELETE", f"/v2/orders/{order_id}")
        
        if result is None:
            print(f"❌ Failed to cancel order {order_id}")
            return False
        
        print(f"✅ Order {order_id} cancelled successfully")
        return True
    
    def cancel_all_orders(self) -> bool:
        """
        Cancel all open orders
        
        Returns:
            True if successful
        """
        print("❌ Canceling ALL open orders...")
        
        result = self._make_request("DELETE", "/v2/orders")
        
        if result is None:
            print("❌ Failed to cancel all orders")
            return False
        
        print("✅ All orders cancelled successfully")
        return True
    
    def get_account_info(self) -> Tuple[bool, Optional[Dict]]:
        """
        Get account information
        
        Returns:
            Tuple of (success, account_data)
        """
        print("ℹ���  Getting account information...")
        
        result = self._make_request("GET", "/v2/account")
        
        if result is None:
            print("❌ Failed to get account info")
            return False, None
        
        print("✅ Account info retrieved successfully")
        return True, result


def main():
    """Command line interface"""
    import argparse
    
    parser = argparse.ArgumentParser(description='Alpaca Trading Client')
    parser.add_argument('--live', action='store_true', help='Use live trading (default: paper)')
    
    subparsers = parser.add_subparsers(dest='command', help='Commands')
    
    # Place order command
    place_parser = subparsers.add_parser('place', help='Place an order')
    place_parser.add_argument('symbol', help='Trading symbol')
    place_parser.add_argument('side', choices=['buy', 'sell'], help='Order side')
    place_parser.add_argument('quantity', type=float, help='Order quantity')
    place_parser.add_argument('--type', default='market', choices=['market', 'limit', 'stop', 'stop_limit'], help='Order type')
    place_parser.add_argument('--limit-price', type=float, help='Limit price')
    place_parser.add_argument('--stop-price', type=float, help='Stop price')
    place_parser.add_argument('--time-in-force', default='day', help='Time in force')
    place_parser.add_argument('--extended-hours', action='store_true', help='Allow extended hours trading')
    place_parser.add_argument('--client-id', help='Client order ID')
    
    # Check positions command
    positions_parser = subparsers.add_parser('positions', help='Check positions')
    
    # Check order status command
    status_parser = subparsers.add_parser('status', help='Check order status')
    status_parser.add_argument('--order-id', help='Specific order ID')
    
    # Cancel order command
    cancel_parser = subparsers.add_parser('cancel', help='Cancel order(s)')
    cancel_parser.add_argument('--order-id', help='Specific order ID to cancel')
    cancel_parser.add_argument('--all', action='store_true', help='Cancel all orders')
    
    # Account info command
    account_parser = subparsers.add_parser('account', help='Get account info')
    
    args = parser.parse_args()
    
    if not args.command:
        parser.print_help()
        return
    
    try:
        trader = AlpacaTrader(paper=not args.live)
        
        if args.command == 'place':
            success, order_id, order_data = trader.place_order(
                symbol=args.symbol,
                side=args.side,
                quantity=args.quantity,
                order_type=args.type,
                limit_price=args.limit_price,
                stop_price=args.stop_price,
                time_in_force=args.time_in_force,
                extended_hours=args.extended_hours,
                client_order_id=args.client_id
            )
            if success:
                print(f"\n🎯 Order Details:")
                print(json.dumps(order_data, indent=2))
        
        elif args.command == 'positions':
            success, positions = trader.check_positions()
            if success:
                print(f"\n📊 Positions Summary:")
                print(f"Equity: ${positions['account']['equity']:.2f}")
                print(f"Cash: ${positions['account']['cash']:.2f}")
                print(f"Buying Power: ${positions['account']['buying_power']:.2f}")
                print(f"\nOpen Positions:")
                for pos in positions['positions']:
                    print(f"  {pos['symbol']}: {pos['quantity']} @ ${pos['entry_price']:.4f} = ${pos['market_value']:.2f} (P&L: ${pos['unrealized_pnl']:.2f})")
        
        elif args.command == 'status':
            success, orders = trader.check_order_status(order_id=args.order_id)
            if success:
                if args.order_id:
                    print(f"\n🎯 Order Status:")
                    print(json.dumps(orders, indent=2))
                else:
                    print(f"\n📋 Open Orders:")
                    for order in orders:
                        print(f"  {order['symbol']} {order['side']} {order['qty']} - Status: {order['status']}")
        
        elif args.command == 'cancel':
            if args.all:
                trader.cancel_all_orders()
            elif args.order_id:
                trader.cancel_order(args.order_id)
            else:
                print("❌ Must specify --order-id or --all")
        
        elif args.command == 'account':
            success, account = trader.get_account_info()
            if success:
                print(f"\nℹ️  Account Information:")
                print(json.dumps(account, indent=2))
    
    except Exception as e:
        print(f"❌ Error: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()