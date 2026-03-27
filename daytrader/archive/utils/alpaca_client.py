#!/usr/bin/env python3
"""
Alpaca API Client for DayTrader
Wrapper for Alpaca paper trading API operations.

Author: DayTrader Agent System
Version: 1.0
"""

import os
from typing import Optional, List, Dict, Any
from datetime import datetime, date
from dotenv import load_dotenv

# Load environment variables
load_dotenv(os.path.expanduser("~/.openclaw/workspace/daytrader/.env"))

try:
    from alpaca_trade_api import REST, TimeFrame, TimeFrameUnit
except ImportError:
    raise ImportError("alpaca-trade-api not installed. Run: pip install alpaca-trade-api")


class AlpacaClient:
    """
    Alpaca API client wrapper for DayTrader.
    Handles account, positions, orders, and market data.
    """
    
    def __init__(self, api_key: str = None, secret_key: str = None, 
                 base_url: str = None, paper: bool = True):
        """
        Initialize Alpaca client.
        
        Args:
            api_key: Alpaca API key (defaults to env var)
            secret_key: Alpaca secret key (defaults to env var)
            base_url: API base URL (defaults to env var)
            paper: Use paper trading (default True)
        """
        self.api_key = api_key or os.getenv("ALPACA_API_KEY")
        self.secret_key = secret_key or os.getenv("ALPACA_SECRET_KEY")
        self.base_url = base_url or os.getenv("ALPACA_BASE_URL", "https://paper-api.alpaca.markets")
        
        if not self.api_key or not self.secret_key:
            raise ValueError("Alpaca API keys not found. Set ALPACA_API_KEY and ALPACA_SECRET_KEY.")
        
        # Initialize REST client
        self.api = REST(
            key_id=self.api_key,
            secret_key=self.secret_key,
            base_url=self.base_url
        )
        
        self._account = None
    
    # ==================== ACCOUNT ====================
    
    def get_account(self) -> Dict[str, Any]:
        """
        Get account information.
        
        Returns:
            Dictionary with account details
        """
        account = self.api.get_account()
        self._account = account
        return {
            'id': account.id,
            'status': account.status,
            'currency': account.currency,
            'buying_power': float(account.buying_power),
            'regt_buying_power': float(account.regt_buying_power),
            'daytrading_buying_power': float(account.daytrading_buying_power),
            'cash': float(account.cash),
            'portfolio_value': float(account.portfolio_value),
            'pattern_day_trader': account.pattern_day_trader,
            'trading_blocked': account.trading_blocked,
            'transfers_blocked': account.transfers_blocked,
            'account_blocked': account.account_blocked,
            'shorting_enabled': account.shorting_enabled,
            'equity': float(account.equity),
            'last_equity': float(account.last_equity),
            'multiplier': float(account.multiplier) if account.multiplier else 1.0,
        }
    
    def get_account_value(self) -> float:
        """Get current account equity value."""
        if not self._account:
            self._account = self.api.get_account()
        return float(self._account.equity)
    
    def get_buying_power(self) -> float:
        """Get current buying power."""
        if not self._account:
            self._account = self.api.get_account()
        return float(self._account.buying_power)
    
    def get_cash(self) -> float:
        """Get current cash balance."""
        if not self._account:
            self._account = self.api.get_account()
        return float(self._account.cash)
    
    def get_settled_cash(self) -> float:
        """Get settled cash (not including unsettled funds)."""
        if not self._account:
            self._account = self.api.get_account()
        # Alpaca doesn't have a direct "settled_cash" field
        # Cash is settled in paper trading, but in live it's:
        # settled = cash - unrealized_pl
        return float(self._account.cash)
    
    def refresh_account(self) -> Dict[str, Any]:
        """Force refresh account data."""
        return self.get_account()
    
    # ==================== POSITIONS ====================
    
    def get_positions(self) -> List[Dict[str, Any]]:
        """
        Get all open positions.
        
        Returns:
            List of position dictionaries
        """
        positions = self.api.list_positions()
        return [
            {
                'symbol': pos.symbol,
                'qty': float(pos.qty),
                'side': pos.side,
                'market_value': float(pos.market_value) if pos.market_value else 0,
                'cost_basis': float(pos.cost_basis),
                'unrealized_pl': float(pos.unrealized_pl) if pos.unrealized_pl else 0,
                'unrealized_plpc': float(pos.unrealized_plpc) if pos.unrealized_plpc else 0,
                'unrealized_intraday_pl': float(pos.unrealized_intraday_pl) if pos.unrealized_intraday_pl else 0,
                'unrealized_intraday_plpc': float(pos.unrealized_intraday_plpc) if pos.unrealized_intraday_plpc else 0,
                'current_price': float(pos.current_price) if pos.current_price else 0,
                'avg_entry_price': float(pos.avg_entry_price),
                'change_today': float(pos.change_today) if pos.change_today else 0,
                'asset_class': pos.asset_class,
                'asset_id': pos.asset_id,
            }
            for pos in positions
        ]
    
    def get_position(self, symbol: str) -> Optional[Dict[str, Any]]:
        """
        Get position for a specific symbol.
        
        Args:
            symbol: Stock/asset symbol
            
        Returns:
            Position dictionary or None
        """
        try:
            pos = self.api.get_position(symbol)
            return {
                'symbol': pos.symbol,
                'qty': float(pos.qty),
                'side': pos.side,
                'market_value': float(pos.market_value) if pos.market_value else 0,
                'cost_basis': float(pos.cost_basis),
                'unrealized_pl': float(pos.unrealized_pl) if pos.unrealized_pl else 0,
                'current_price': float(pos.current_price) if pos.current_price else 0,
                'avg_entry_price': float(pos.avg_entry_price),
            }
        except Exception:
            return None
    
    def get_total_position_value(self) -> float:
        """Get total market value of all positions."""
        positions = self.get_positions()
        return sum(p['market_value'] for p in positions)
    
    # ==================== ORDERS ====================
    
    def place_order(self, symbol: str, qty: int, side: str, order_type: str = 'market',
                   time_in_force: str = 'day', limit_price: float = None,
                   stop_price: float = None, trail_price: float = None,
                   trail_percent: float = None) -> Dict[str, Any]:
        """
        Place an order.
        
        Args:
            symbol: Stock/asset symbol
            qty: Quantity
            side: 'buy' or 'sell'
            order_type: 'market', 'limit', 'stop', 'stop_limit', 'trailing_stop'
            time_in_force: 'day', 'gtc', 'ioc', 'fok'
            limit_price: Limit price (for limit orders)
            stop_price: Stop price (for stop orders)
            trail_price: Trailing stop price
            trail_percent: Trailing stop percent
            
        Returns:
            Order dictionary
        """
        order = self.api.submit_order(
            symbol=symbol,
            qty=qty,
            side=side,
            type=order_type,
            time_in_force=time_in_force,
            limit_price=limit_price,
            stop_price=stop_price,
            trail_price=trail_price,
            trail_percent=trail_percent
        )
        
        return {
            'id': order.id,
            'client_order_id': order.client_order_id,
            'symbol': order.symbol,
            'qty': float(order.qty),
            'side': order.side,
            'type': order.type,
            'time_in_force': order.time_in_force,
            'status': order.status,
            'filled_qty': float(order.filled_qty) if order.filled_qty else 0,
            'filled_avg_price': float(order.filled_avg_price) if order.filled_avg_price else 0,
            'limit_price': float(order.limit_price) if order.limit_price else None,
            'stop_price': float(order.stop_price) if order.stop_price else None,
            'created_at': order.created_at,
            'updated_at': order.updated_at,
        }
    
    def place_stock_order(self, symbol: str, qty: int, side: str = 'buy',
                          order_type: str = 'market') -> Dict[str, Any]:
        """
        Place a simple stock order.
        
        Args:
            symbol: Stock symbol
            qty: Quantity of shares
            side: 'buy' or 'sell'
            order_type: 'market' or 'limit'
            
        Returns:
            Order dictionary
        """
        return self.place_order(
            symbol=symbol,
            qty=qty,
            side=side,
            order_type=order_type,
            time_in_force='day'
        )
    
    def place_option_order(self, symbol: str, qty: int, side: str = 'buy',
                          order_type: str = 'market', limit_price: float = None) -> Dict[str, Any]:
        """
        Place an options order.
        
        Args:
            symbol: Option symbol (e.g., 'AAPL 240315C00150000')
            qty: Number of contracts
            side: 'buy' or 'sell'
            order_type: 'market' or 'limit'
            limit_price: Limit price for limit orders
            
        Returns:
            Order dictionary
        """
        return self.place_order(
            symbol=symbol,
            qty=qty,
            side=side,
            order_type=order_type,
            time_in_force='day',
            limit_price=limit_price
        )
    
    def cancel_order(self, order_id: str) -> bool:
        """
        Cancel an order.
        
        Args:
            order_id: Order ID to cancel
            
        Returns:
            True if cancelled
        """
        try:
            self.api.cancel_order(order_id)
            return True
        except Exception as e:
            print(f"Error cancelling order {order_id}: {e}")
            return False
    
    def cancel_all_orders(self) -> bool:
        """Cancel all open orders."""
        try:
            self.api.cancel_all_orders()
            return True
        except Exception as e:
            print(f"Error cancelling all orders: {e}")
            return False
    
    def get_orders(self, status: str = None) -> List[Dict[str, Any]]:
        """
        Get orders.
        
        Args:
            status: Filter by status ('open', 'closed', 'all')
            
        Returns:
            List of order dictionaries
        """
        if status == 'open':
            orders = self.api.list_orders(status='open')
        elif status == 'closed':
            orders = self.api.list_orders(status='closed')
        else:
            orders = self.api.list_orders()
        
        return [
            {
                'id': o.id,
                'symbol': o.symbol,
                'qty': float(o.qty),
                'side': o.side,
                'type': o.type,
                'status': o.status,
                'filled_qty': float(o.filled_qty) if o.filled_qty else 0,
                'filled_avg_price': float(o.filled_avg_price) if o.filled_avg_price else 0,
                'created_at': o.created_at,
            }
            for o in orders
        ]
    
    def get_order(self, order_id: str) -> Optional[Dict[str, Any]]:
        """Get order by ID."""
        try:
            o = self.api.get_order(order_id)
            return {
                'id': o.id,
                'symbol': o.symbol,
                'qty': float(o.qty),
                'side': o.side,
                'type': o.type,
                'status': o.status,
                'filled_qty': float(o.filled_qty) if o.filled_qty else 0,
                'filled_avg_price': float(o.filled_avg_price) if o.filled_avg_price else 0,
                'created_at': o.created_at,
            }
        except Exception:
            return None
    
    # ==================== MARKET DATA ====================
    
    def get_latest_quote(self, symbol: str) -> Dict[str, Any]:
        """
        Get latest quote for a symbol.
        
        Args:
            symbol: Stock symbol
            
        Returns:
            Quote dictionary
        """
        try:
            quote = self.api.get_latest_quote(symbol)
            return {
                'symbol': symbol,
                'bid': float(quote.bid_price) if quote.bid_price else 0,
                'ask': float(quote.ask_price) if quote.ask_price else 0,
                'bid_size': int(quote.bid_size) if quote.bid_size else 0,
                'ask_size': int(quote.ask_size) if quote.ask_size else 0,
                'timestamp': quote.timestamp,
            }
        except Exception as e:
            print(f"Error getting quote for {symbol}: {e}")
            return {'symbol': symbol, 'bid': 0, 'ask': 0}
    
    def get_latest_trade(self, symbol: str) -> Dict[str, Any]:
        """Get latest trade for a symbol."""
        try:
            trade = self.api.get_latest_trade(symbol)
            return {
                'symbol': symbol,
                'price': float(trade.price),
                'size': int(trade.size),
                'timestamp': trade.timestamp,
            }
        except Exception as e:
            print(f"Error getting trade for {symbol}: {e}")
            return {'symbol': symbol, 'price': 0}
    
    def get_bars(self, symbol: str, timeframe: str = '1D', limit: int = 100,
                 start: datetime = None, end: datetime = None) -> List[Dict[str, Any]]:
        """
        Get historical bars for a symbol.
        
        Args:
            symbol: Stock symbol
            timeframe: '1Min', '5Min', '15Min', '1H', '1D'
            limit: Number of bars
            start: Start datetime
            end: End datetime
            
        Returns:
            List of bar dictionaries
        """
        try:
            # Map timeframe strings
            tf_map = {
                '1Min': TimeFrame.Minute,
                '5Min': TimeFrame(5, TimeFrameUnit.Minute),
                '15Min': TimeFrame(15, TimeFrameUnit.Minute),
                '1H': TimeFrame.Hour,
                '1D': TimeFrame.Day,
            }
            
            tf = tf_map.get(timeframe, TimeFrame.Day)
            
            bars = self.api.get_bars(
                symbol,
                tf,
                limit=limit,
                start=start.isoformat() if start else None,
                end=end.isoformat() if end else None
            )
            
            return [
                {
                    't': bar.t,
                    'o': float(bar.o),
                    'h': float(bar.h),
                    'l': float(bar.l),
                    'c': float(bar.c),
                    'v': int(bar.v),
                    'vw': float(bar.vw) if bar.vw else 0,
                }
                for bar in bars
            ]
        except Exception as e:
            print(f"Error getting bars for {symbol}: {e}")
            return []
    
    def get_current_price(self, symbol: str) -> float:
        """Get current price for a symbol."""
        quote = self.get_latest_quote(symbol)
        if quote.get('bid') and quote.get('ask'):
            # Midpoint of bid-ask spread
            return (quote['bid'] + quote['ask']) / 2
        # Fallback to last trade
        trade = self.get_latest_trade(symbol)
        return trade.get('price', 0)
    
    # ==================== ASSET INFO ====================
    
    def is_market_open(self) -> bool:
        """Check if the market is currently open."""
        try:
            clock = self.api.get_clock()
            return clock.is_open
        except Exception:
            return False
    
    def get_next_market_open(self) -> Optional[datetime]:
        """Get next market open time."""
        try:
            clock = self.api.get_clock()
            return clock.next_open
        except Exception:
            return None
    
    def get_next_market_close(self) -> Optional[datetime]:
        """Get next market close time."""
        try:
            clock = self.api.get_clock()
            return clock.next_close
        except Exception:
            return None


# Convenience function
def get_client() -> AlpacaClient:
    """Get Alpaca client instance."""
    return AlpacaClient()


# Test the client
if __name__ == "__main__":
    print("Testing Alpaca client...")
    
    client = get_client()
    
    # Test account
    print("\n📡 Testing account...")
    account = client.get_account()
    print(f"   Account ID: {account['id']}")
    print(f"   Status: {account['status']}")
    print(f"   Equity: ${account['equity']:.2f}")
    print(f"   Cash: ${account['cash']:.2f}")
    print(f"   Buying Power: ${account['buying_power']:.2f}")
    
    # Test positions
    print("\n📊 Testing positions...")
    positions = client.get_positions()
    print(f"   Open positions: {len(positions)}")
    
    # Test market status
    print("\n⏰ Testing market status...")
    is_open = client.is_market_open()
    print(f"   Market open: {is_open}")
    if is_open:
        print(f"   Market is currently open")
    else:
        next_open = client.get_next_market_open()
        print(f"   Next market open: {next_open}")
    
    # Test quote
    print("\n📈 Testing quote...")
    quote = client.get_latest_quote('AAPL')
    print(f"   AAPL Bid: ${quote['bid']:.2f}")
    print(f"   AAPL Ask: ${quote['ask']:.2f}")
    
    print("\n✅ Alpaca client working correctly!")