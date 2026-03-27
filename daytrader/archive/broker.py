"""
Alpaca broker integration for paper trading.
Supports both stocks and cryptocurrency.
"""
import asyncio
from datetime import datetime, timedelta
from typing import Optional, List, Dict, Any
import pandas as pd
from alpaca_trade_api import REST, TimeFrame, TimeFrameUnit
from alpaca_trade_api.rest import APIError

from config import (
    ALPACA_API_KEY, ALPACA_SECRET_KEY, ALPACA_BASE_URL,
    MAX_POSITION_SIZE, MAX_POSITIONS
)
from logger import logger

# Import crypto client for cryptocurrency support
try:
    from utils.crypto_client import get_crypto_client, CryptoClient
    CRYPTO_CLIENT_AVAILABLE = True
except ImportError:
    CRYPTO_CLIENT_AVAILABLE = False
    logger.warning("Crypto client not available - crypto symbols will not work")


class AlpacaBroker:
    """Handles all interactions with Alpaca API."""
    
    # Known cryptocurrency symbols
    CRYPTO_SYMBOLS = {
        'BTC', 'ETH', 'SOL', 'XRP', 'ADA', 'DOGE', 'DOT', 'MATIC',
        'LINK', 'AVAX', 'ATOM', 'UNI', 'LTC', 'BCH', 'SHIB', 'BNB',
        'XBT', 'BITCOIN', 'ETHEREUM'
    }
    
    def __init__(self, paper: bool = True):
        """Initialize broker connection."""
        self.paper = paper
        base_url = ALPACA_BASE_URL or ('https://paper-api.alpaca.markets' if paper else 'https://api.alpaca.markets')
        
        self.api = REST(
            key_id=ALPACA_API_KEY,
            secret_key=ALPACA_SECRET_KEY,
            base_url=base_url
        )
        
        # Initialize crypto client if available
        self.crypto_client = None
        if CRYPTO_CLIENT_AVAILABLE:
            try:
                self.crypto_client = get_crypto_client()
                logger.info("Crypto client initialized successfully")
            except Exception as e:
                logger.warning(f"Could not initialize crypto client: {e}")
        
        logger.info(f"Alpaca broker initialized (paper: {paper})")
    
    def _is_crypto(self, symbol: str) -> bool:
        """
        Check if a symbol is a cryptocurrency.
        
        Args:
            symbol: Trading symbol
            
        Returns:
            True if symbol is a cryptocurrency
        """
        if self.crypto_client:
            return self.crypto_client.is_crypto_symbol(symbol)
        
        # Fallback check
        symbol_upper = symbol.upper().strip()
        
        # Check known crypto symbols
        if symbol_upper in self.CRYPTO_SYMBOLS:
            return True
        
        # Check common patterns
        if any(symbol_upper.endswith(suffix) for suffix in ['-USD', '/USD', 'USD', 'USDT', 'USDC']):
            return True
        
        # Remove common suffixes and check
        base = symbol_upper.replace('-USD', '').replace('/USD', '').replace('USD', '').replace('USDT', '')
        if base in self.CRYPTO_SYMBOLS:
            return True
        
        return False
    
    async def get_account(self) -> Dict[str, Any]:
        """Get account information."""
        try:
            account = self.api.get_account()
            return {
                'buying_power': float(account.buying_power),
                'cash': float(account.cash),
                'portfolio_value': float(account.portfolio_value),
                'equity': float(account.equity),
                'last_equity': float(account.last_equity),
                'daytrade_count': account.daytrade_count,
                'pattern_day_trader': account.pattern_day_trader,
                'trading_blocked': account.trading_blocked,
                'transfers_blocked': account.transfers_blocked,
                'account_blocked': account.account_blocked
            }
        except Exception as e:
            logger.error(f"Error getting account: {e}")
            raise
    
    async def get_positions(self) -> List[Dict[str, Any]]:
        """Get all current positions."""
        try:
            positions = self.api.list_positions()
            return [{
                'symbol': pos.symbol,
                'qty': float(pos.qty),
                'avg_price': float(pos.avg_entry_price),
                'current_price': float(pos.current_price),
                'market_value': float(pos.market_value),
                'unrealized_pl': float(pos.unrealized_pl),
                'unrealized_plpc': float(pos.unrealized_plpc),
                'cost_basis': float(pos.cost_basis)
            } for pos in positions]
        except Exception as e:
            logger.error(f"Error getting positions: {e}")
            raise
    
    def _parse_timeframe(self, timeframe: str) -> TimeFrame:
        """Parse timeframe string to TimeFrame object."""
        timeframe_map = {
            '1Min': TimeFrame(1, TimeFrameUnit.Minute),
            '5Min': TimeFrame(5, TimeFrameUnit.Minute),
            '15Min': TimeFrame(15, TimeFrameUnit.Minute),
            '1Hour': TimeFrame(1, TimeFrameUnit.Hour),
            '1Day': TimeFrame(1, TimeFrameUnit.Day),
        }
        return timeframe_map.get(timeframe, TimeFrame(5, TimeFrameUnit.Minute))
    
    async def get_bars(self, symbol: str, timeframe: str = '5Min',
                       limit: int = 100) -> pd.DataFrame:
        """
        Get historical price bars for a symbol.
        
        Automatically detects if symbol is cryptocurrency and routes to
        the appropriate data source.
        
        Args:
            symbol: Trading symbol (stock or crypto)
            timeframe: Timeframe for bars (e.g., '1Min', '5Min', '1Hour')
            limit: Number of bars to retrieve
            
        Returns:
            DataFrame with columns: time, open, high, low, close, volume
        """
        # Check if this is a crypto symbol
        if self._is_crypto(symbol):
            return await self._get_crypto_bars(symbol, timeframe, limit)
        
        # Get stock bars
        return await self._get_stock_bars(symbol, timeframe, limit)
    
    async def _get_stock_bars(self, symbol: str, timeframe: str = '5Min',
                             limit: int = 100) -> pd.DataFrame:
        """Get historical price bars for a stock symbol."""
        try:
            tf = self._parse_timeframe(timeframe)
            
            bars = self.api.get_bars(
                symbol,
                tf,
                limit=limit
            )
            
            if bars is None or len(bars) == 0:
                logger.warning(f"No bars found for {symbol}")
                return pd.DataFrame()
            
            df = bars.df
            
            # Reset index and rename columns
            df = df.reset_index()
            df = df.rename(columns={
                'timestamp': 'time',
                'open': 'open',
                'high': 'high',
                'low': 'low',
                'close': 'close',
                'volume': 'volume'
            })
            
            # Ensure time column exists
            if 'time' not in df.columns and 'timestamp' in df.columns:
                df = df.rename(columns={'timestamp': 'time'})
            
            logger.debug(f"Retrieved {len(df)} stock bars for {symbol}")
            return df[['time', 'open', 'high', 'low', 'close', 'volume']]
            
        except Exception as e:
            logger.error(f"Error getting stock bars for {symbol}: {e}")
            raise
    
    async def _get_crypto_bars(self, symbol: str, timeframe: str = '5Min',
                               limit: int = 100) -> pd.DataFrame:
        """Get historical price bars for a cryptocurrency symbol."""
        if not self.crypto_client:
            logger.error(f"Crypto client not available, cannot get bars for {symbol}")
            return pd.DataFrame()
        
        try:
            data = await self.crypto_client.get_bars(symbol, timeframe, limit)
            # crypto_client returns List[Dict], convert to DataFrame
            if isinstance(data, list):
                if not data:
                    return pd.DataFrame()
                df = pd.DataFrame(data)
                # Ensure standard column names
                col_map = {'timestamp': 'time', 'Time': 'time',
                           'Open': 'open', 'High': 'high', 'Low': 'low',
                           'Close': 'close', 'Volume': 'volume',
                           # Short-key format from alpaca crypto client
                           't': 'time', 'o': 'open', 'h': 'high',
                           'l': 'low', 'c': 'close', 'v': 'volume'}
                df = df.rename(columns={k: v for k, v in col_map.items() if k in df.columns})
                expected = ['time', 'open', 'high', 'low', 'close', 'volume']
                for col in expected:
                    if col not in df.columns:
                        df[col] = 0
                df = df[expected]
            else:
                df = data
            if not df.empty:
                logger.debug(f"Retrieved {len(df)} crypto bars for {symbol}")
            return df
        except Exception as e:
            logger.error(f"Error getting crypto bars for {symbol}: {e}")
            raise
    
    async def get_current_price(self, symbol: str) -> Optional[float]:
        """
        Get current price for a symbol.
        
        Automatically detects if symbol is cryptocurrency and routes to
        the appropriate data source.
        
        Args:
            symbol: Trading symbol (stock or crypto)
            
        Returns:
            Current price or None if not available
        """
        # Check if this is a crypto symbol
        if self._is_crypto(symbol):
            return await self._get_crypto_price(symbol)
        
        # Get stock price
        return await self._get_stock_price(symbol)
    
    async def _get_stock_price(self, symbol: str) -> Optional[float]:
        """Get current price for a stock symbol."""
        try:
            # Get latest trade or quote
            try:
                trade = self.api.get_latest_trade(symbol)
                return float(trade.price)
            except:
                # Fallback to quote
                quote = self.api.get_latest_quote(symbol)
                return float((quote.bid_price + quote.ask_price) / 2)
        except Exception as e:
            logger.error(f"Error getting current price for {symbol}: {e}")
            return None
    
    async def _get_crypto_price(self, symbol: str) -> Optional[float]:
        """Get current price for a cryptocurrency symbol."""
        if not self.crypto_client:
            logger.error(f"Crypto client not available, cannot get price for {symbol}")
            return None
        
        try:
            price = await self.crypto_client.get_current_price(symbol)
            if price:
                logger.debug(f"Got {symbol} price: ${price:,.2f}")
                return price
            return None
        except Exception as e:
            logger.error(f"Error getting crypto price for {symbol}: {e}")
            return None
    
    async def place_market_order(self, symbol: str, side: str, qty: int) -> Dict[str, Any]:
        """Place a market order."""
        try:
            # Ensure quantity is within limits
            qty = min(qty, MAX_POSITION_SIZE)
            
            # Crypto orders require 'gtc' or 'ioc' time_in_force
            if self._is_crypto(symbol):
                time_in_force = 'gtc'
                logger.debug(f"Using 'gtc' time_in_force for crypto order {symbol}")
            else:
                time_in_force = 'day'
            
            order = self.api.submit_order(
                symbol=symbol,
                qty=qty,
                side=side.lower(),
                type='market',
                time_in_force=time_in_force
            )
            logger.info(f"Placed market {side} order for {qty} shares of {symbol}")
            
            return {
                'id': order.id,
                'symbol': order.symbol,
                'qty': float(order.qty),
                'side': order.side,
                'type': order.type,
                'status': order.status
            }
        except Exception as e:
            logger.error(f"Error placing market order for {symbol}: {e}")
            raise
    
    async def place_limit_order(self, symbol: str, side: str, qty: int,
                                 limit_price: float) -> Dict[str, Any]:
        """Place a limit order."""
        try:
            qty = min(qty, MAX_POSITION_SIZE)
            tif = 'gtc' if self._is_crypto(symbol) else 'day'
            
            order = self.api.submit_order(
                symbol=symbol,
                qty=qty,
                side=side.lower(),
                type='limit',
                time_in_force=tif,
                limit_price=limit_price
            )
            logger.info(f"Placed limit {side} order for {qty} shares of {symbol} at ${limit_price:.2f}")
            
            return {
                'id': order.id,
                'symbol': order.symbol,
                'qty': float(order.qty),
                'side': order.side,
                'type': order.type,
                'status': order.status
            }
        except Exception as e:
            logger.error(f"Error placing limit order for {symbol}: {e}")
            raise
    
    async def place_stop_loss(self, symbol: str, qty: int, stop_price: float) -> Dict[str, Any]:
        """Place a stop-loss order."""
        try:
            tif = 'gtc' if self._is_crypto(symbol) else 'day'
            order = self.api.submit_order(
                symbol=symbol,
                qty=qty,
                side='sell',
                type='stop',
                time_in_force=tif,
                stop_price=stop_price
            )
            logger.info(f"Placed stop-loss for {qty} shares of {symbol} at ${stop_price:.2f}")
            
            return {
                'id': order.id,
                'symbol': order.symbol,
                'qty': float(order.qty),
                'side': 'sell',
                'type': 'stop',
                'status': order.status
            }
        except Exception as e:
            logger.error(f"Error placing stop-loss for {symbol}: {e}")
            raise
    
    async def cancel_order(self, order_id: str) -> bool:
        """Cancel an order by ID."""
        try:
            self.api.cancel_order(order_id)
            logger.info(f"Cancelled order {order_id}")
            return True
        except Exception as e:
            logger.error(f"Error cancelling order {order_id}: {e}")
            return False
    
    async def cancel_all_orders(self) -> bool:
        """Cancel all open orders."""
        try:
            self.api.cancel_all_orders()
            logger.info("Cancelled all open orders")
            return True
        except Exception as e:
            logger.error(f"Error cancelling all orders: {e}")
            return False
    
    async def get_orders(self, status: Optional[str] = None) -> List[Dict[str, Any]]:
        """Get orders, optionally filtered by status."""
        try:
            orders = self.api.list_orders(status=status)
            
            return [{
                'id': order.id,
                'symbol': order.symbol,
                'qty': float(order.qty) if order.qty else 0,
                'filled_qty': float(order.filled_qty) if order.filled_qty else 0,
                'side': order.side,
                'type': order.type,
                'status': order.status,
                'limit_price': float(order.limit_price) if order.limit_price else None,
                'stop_price': float(order.stop_price) if order.stop_price else None,
                'created_at': order.created_at,
                'filled_at': order.filled_at
            } for order in orders]
        except Exception as e:
            logger.error(f"Error getting orders: {e}")
            raise
    
    async def is_market_open(self) -> bool:
        """Check if market is currently open."""
        try:
            clock = self.api.get_clock()
            return clock.is_open
        except Exception as e:
            logger.error(f"Error checking market status: {e}")
            return False
    
    async def get_market_clock(self) -> Dict[str, Any]:
        """Get market clock information."""
        try:
            clock = self.api.get_clock()
            return {
                'is_open': clock.is_open,
                'next_open': clock.next_open,
                'next_close': clock.next_close,
                'timestamp': clock.timestamp
            }
        except Exception as e:
            logger.error(f"Error getting market clock: {e}")
            raise
    
    async def close_all_positions(self) -> List[Dict[str, Any]]:
        """Close all open positions."""
        try:
            positions = await self.get_positions()
            results = []
            
            for pos in positions:
                if pos['qty'] > 0:
                    result = await self.place_market_order(
                        pos['symbol'], 'sell', int(pos['qty'])
                    )
                    results.append(result)
            
            logger.info(f"Closed {len(results)} positions")
            return results
        except Exception as e:
            logger.error(f"Error closing positions: {e}")
            raise
    
    async def get_buying_power(self) -> float:
        """Get available buying power."""
        try:
            account = await self.get_account()
            return account['buying_power']
        except Exception as e:
            logger.error(f"Error getting buying power: {e}")
            return 0.0
    
    async def get_position(self, symbol: str) -> Optional[Dict[str, Any]]:
        """Get position for a specific symbol."""
        try:
            positions = await self.get_positions()
            for pos in positions:
                if pos['symbol'] == symbol:
                    return pos
            return None
        except Exception as e:
            logger.error(f"Error getting position for {symbol}: {e}")
            return None
    
    async def place_trailing_stop(self, symbol: str, qty: int, 
                                    trail_percent: float = 5.0) -> Dict[str, Any]:
        """
        Place a trailing stop order.
        
        Args:
            symbol: Stock symbol
            qty: Number of shares
            trail_percent: Trailing percentage (e.g., 5.0 for 5%)
        
        Returns:
            Order details
        """
        try:
            tif = 'gtc' if self._is_crypto(symbol) else 'day'
            order = self.api.submit_order(
                symbol=symbol,
                qty=qty,
                side='sell',
                type='trailing_stop',
                time_in_force=tif,
                trail_percent=trail_percent
            )
            logger.info(f"Placed trailing stop for {qty} shares of {symbol} with {trail_percent}% trail")
            
            return {
                'id': order.id,
                'symbol': order.symbol,
                'qty': float(order.qty),
                'side': 'sell',
                'type': 'trailing_stop',
                'trail_percent': trail_percent,
                'status': order.status
            }
        except Exception as e:
            logger.error(f"Error placing trailing stop for {symbol}: {e}")
            raise
    
    async def update_trailing_stop(self, symbol: str, order_id: str,
                                    new_trail_percent: float) -> Dict[str, Any]:
        """
        Update an existing trailing stop order.
        
        Args:
            symbol: Stock symbol
            order_id: Existing order ID to update
            new_trail_percent: New trailing percentage
        
        Returns:
            Updated order details
        """
        try:
            # Cancel existing order
            await self.cancel_order(order_id)
            logger.info(f"Cancelled existing trailing stop {order_id}")
            
            # Get current position
            position = await self.get_position(symbol)
            if not position:
                raise ValueError(f"No position found for {symbol}")
            
            qty = int(float(position['qty']))
            
            # Place new trailing stop
            return await self.place_trailing_stop(symbol, qty, new_trail_percent)
            
        except Exception as e:
            logger.error(f"Error updating trailing stop for {symbol}: {e}")
            raise
    
    async def get_open_orders(self, symbol: str = None) -> List[Dict[str, Any]]:
        """Get all open orders, optionally filtered by symbol."""
        try:
            orders = await self.get_orders(status='open')
            if symbol:
                orders = [o for o in orders if o['symbol'] == symbol.upper()]
            return orders
        except Exception as e:
            logger.error(f"Error getting open orders: {e}")
            return []
    
    async def cancel_trailing_stops(self, symbol: str) -> int:
        """Cancel all trailing stop orders for a symbol."""
        try:
            orders = await self.get_open_orders(symbol)
            cancelled = 0
            for order in orders:
                if order['type'] == 'trailing_stop' or 'trail' in str(order).lower():
                    await self.cancel_order(order['id'])
                    cancelled += 1
            logger.info(f"Cancelled {cancelled} trailing stop orders for {symbol}")
            return cancelled
        except Exception as e:
            logger.error(f"Error cancelling trailing stops for {symbol}: {e}")
            return 0