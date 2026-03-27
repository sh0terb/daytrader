#!/usr/bin/env python3
"""
Crypto Client for DayTrader
Supports cryptocurrency price quotes via multiple data sources.

Author: DayTrader Agent System
Version: 1.0
"""

import os
import asyncio
from typing import Optional, Dict, Any, List
from datetime import datetime, timedelta
from dotenv import load_dotenv

# Load environment variables
load_dotenv(os.path.expanduser("~/.openclaw/workspace/daytrader/.env"))

# Try to import various crypto data sources
try:
    import yfinance as yf
    YFINANCE_AVAILABLE = True
except ImportError:
    YFINANCE_AVAILABLE = False

try:
    from alpaca.data.historical.crypto import CryptoHistoricalDataClient
    from alpaca.data.requests import CryptoLatestQuoteRequest
    ALPACA_CRYPTO_AVAILABLE = True
except ImportError:
    ALPACA_CRYPTO_AVAILABLE = False

from logger import logger


class CryptoClient:
    """
    Crypto data client supporting multiple data sources.
    Falls back through Alpaca -> yfinance -> CoinGecko API.
    """
    
    # Common crypto symbol mappings
    CRYPTO_SYMBOLS = {
        # Bitcoin variations
        'BTC': 'BTC-USD',
        'BTCUSD': 'BTC-USD',
        'BTC/USD': 'BTC-USD',
        'XBT': 'BTC-USD',
        'BITCOIN': 'BTC-USD',
        
        # Ethereum variations
        'ETH': 'ETH-USD',
        'ETHUSD': 'ETH-USD',
        'ETH/USD': 'ETH-USD',
        'ETHEREUM': 'ETH-USD',
        
        # Other major cryptos
        'SOL': 'SOL-USD',
        'SOLUSD': 'SOL-USD',
        'XRP': 'XRP-USD',
        'XRPUSD': 'XRP-USD',
        'ADA': 'ADA-USD',
        'ADAUSD': 'ADA-USD',
        'DOGE': 'DOGE-USD',
        'DOGEUSD': 'DOGE-USD',
        'DOT': 'DOT-USD',
        'DOTUSD': 'DOT-USD',
        'MATIC': 'MATIC-USD',
        'LINK': 'LINK-USD',
        'LINKUSD': 'LINK-USD',
        'AVAX': 'AVAX-USD',
        'ATOM': 'ATOM-USD',
        'UNI': 'UNI-USD',
        'LTC': 'LTC-USD',
        'LTCUSD': 'LTC-USD',
        'BCH': 'BCH-USD',
        'BCHUSD': 'BCH-USD',
    }
    
    # Alpaca-supported crypto pairs (BTC, ETH, LTC, BCH on Alpaca)
    ALPACA_CRYPTO_PAIRS = {
        'BTC/USD': 'BTC/USD',
        'ETH/USD': 'ETH/USD',
        'LTC/USD': 'LTC/USD',
        'BCH/USD': 'BCH/USD',
    }
    
    def __init__(self, api_key: str = None, secret_key: str = None):
        """
        Initialize crypto client.
        
        Args:
            api_key: Alpaca API key (optional)
            secret_key: Alpaca secret key (optional)
        """
        self.api_key = api_key or os.getenv("ALPACA_API_KEY")
        self.secret_key = secret_key or os.getenv("ALPACA_SECRET_KEY")
        
        # Initialize Alpaca crypto client if available
        self.alpaca_client = None
        if ALPACA_CRYPTO_AVAILABLE and self.api_key and self.secret_key:
            try:
                self.alpaca_client = CryptoHistoricalDataClient(
                    api_key=self.api_key,
                    secret_key=self.secret_key
                )
                logger.info("Alpaca crypto client initialized")
            except Exception as e:
                logger.warning(f"Could not initialize Alpaca crypto client: {e}")
        
        # Track which source we're using
        self.source_priority = []
        if self.alpaca_client:
            self.source_priority.append('alpaca')
        if YFINANCE_AVAILABLE:
            self.source_priority.append('yfinance')
        
        if not self.source_priority:
            logger.warning("No crypto data sources available!")
    
    def normalize_symbol(self, symbol: str) -> str:
        """
        Normalize crypto symbol to standard format.
        
        Args:
            symbol: Raw symbol (BTC, BTCUSD, BTC/USD, etc.)
            
        Returns:
            Normalized symbol (BTC-USD for yfinance, BTC/USD for Alpaca)
        """
        symbol_upper = symbol.upper().strip()
        
        # Check if it's in our known symbols
        if symbol_upper in self.CRYPTO_SYMBOLS:
            return self.CRYPTO_SYMBOLS[symbol_upper]
        
        # If already in correct format
        if symbol_upper.endswith('-USD'):
            return symbol_upper
        
        # Handle XX/USD format (Alpaca style)
        if '/USD' in symbol_upper:
            return symbol_upper
        
        # Handle XXUSD format
        if len(symbol_upper) >= 4 and symbol_upper.endswith('USD'):
            base = symbol_upper[:-3]
            return f"{base}-USD"
        
        # Assume it's just the base symbol
        return f"{symbol_upper}-USD"
    
    def is_crypto_symbol(self, symbol: str) -> bool:
        """
        Check if a symbol is a cryptocurrency.
        
        Args:
            symbol: Symbol to check
            
        Returns:
            True if it's a crypto symbol
        """
        symbol_upper = symbol.upper().strip()
        
        # Check known crypto symbols
        if symbol_upper in self.CRYPTO_SYMBOLS:
            return True
        
        # Check common patterns
        if any(symbol_upper.endswith(suffix) for suffix in ['-USD', '/USD', 'USD', 'USDT', 'USDC']):
            return True
        
        # Check common crypto names
        crypto_names = ['BTC', 'ETH', 'SOL', 'XRP', 'ADA', 'DOGE', 'DOT', 'MATIC', 
                       'LINK', 'AVAX', 'ATOM', 'UNI', 'LTC', 'BCH', 'SHIB', 'BNB']
        if symbol_upper in crypto_names:
            return True
        
        return False
    
    async def get_current_price(self, symbol: str) -> Optional[float]:
        """
        Get current price for a crypto symbol.
        
        Args:
            symbol: Crypto symbol (BTC, ETH, BTC-USD, etc.)
            
        Returns:
            Current price or None
        """
        # Try each source in priority order
        for source in self.source_priority:
            try:
                if source == 'alpaca':
                    price = await self._get_price_alpaca(symbol)
                    if price:
                        return price
                elif source == 'yfinance':
                    price = await self._get_price_yfinance(symbol)
                    if price:
                        return price
            except Exception as e:
                logger.debug(f"Failed to get {symbol} price from {source}: {e}")
                continue
        
        return None
    
    async def _get_price_alpaca(self, symbol: str) -> Optional[float]:
        """Get price from Alpaca crypto API."""
        if not self.alpaca_client:
            return None
        
        # Convert symbol to Alpaca format (BTC/USD)
        alpaca_symbol = self.normalize_symbol(symbol).replace('-USD', '/USD')
        
        # Only certain pairs supported by Alpaca
        if alpaca_symbol not in self.ALPACA_CRYPTO_PAIRS:
            return None
        
        try:
            request = CryptoLatestQuoteRequest(
                symbol_or_symbols=alpaca_symbol
            )
            quote = self.alpaca_client.get_crypto_latest_quote(request)
            
            if quote and alpaca_symbol in quote:
                q = quote[alpaca_symbol]
                bid = float(q.bid_price) if q.bid_price else 0
                ask = float(q.ask_price) if q.ask_price else 0
                if bid and ask:
                    return (bid + ask) / 2
                return float(q.ask_price) if ask else float(q.bid_price) if bid else None
        except Exception as e:
            logger.debug(f"Alpaca crypto quote error for {symbol}: {e}")
        
        return None
    
    async def _get_price_yfinance(self, symbol: str) -> Optional[float]:
        """Get price from Yahoo Finance."""
        if not YFINANCE_AVAILABLE:
            return None
        
        yf_symbol = self.normalize_symbol(symbol)
        
        try:
            # Run in thread pool since yfinance is sync
            loop = asyncio.get_event_loop()
            ticker = await loop.run_in_executor(None, yf.Ticker, yf_symbol)
            info = await loop.run_in_executor(None, lambda: ticker.info)
            
            if info:
                # Try multiple price fields
                price = (info.get('regularMarketPrice') or 
                        info.get('currentPrice') or 
                        info.get('ask') or 
                        info.get('bid') or
                        info.get('previousClose'))
                
                if price:
                    return float(price)
            
            # Fallback to fast info
            fast_info = getattr(ticker, 'fast_info', None)
            if fast_info:
                last_price = fast_info.get('last_price') or fast_info.get('lastPrice')
                if last_price:
                    return float(last_price)
            
            # Last resort: try to get last price from history
            hist = await loop.run_in_executor(
                None, 
                lambda: ticker.history(period='1d', interval='1m')
            )
            if not hist.empty:
                return float(hist['Close'].iloc[-1])
                
        except Exception as e:
            logger.debug(f"YFinance quote error for {symbol}: {e}")
        
        return None
    
    async def get_quote(self, symbol: str) -> Optional[Dict[str, Any]]:
        """
        Get full quote for a crypto symbol.
        
        Args:
            symbol: Crypto symbol
            
        Returns:
            Quote dictionary or None
        """
        normalized = self.normalize_symbol(symbol)
        
        # Try Alpaca first
        if self.alpaca_client:
            quote = await self._get_quote_alpaca(symbol)
            if quote:
                return quote
        
        # Fall back to yfinance
        if YFINANCE_AVAILABLE:
            quote = await self._get_quote_yfinance(symbol)
            if quote:
                return quote
        
        return None
    
    async def _get_quote_alpaca(self, symbol: str) -> Optional[Dict[str, Any]]:
        """Get quote from Alpaca."""
        if not self.alpaca_client:
            return None
        
        alpaca_symbol = self.normalize_symbol(symbol).replace('-USD', '/USD')
        
        if alpaca_symbol not in self.ALPACA_CRYPTO_PAIRS:
            return None
        
        try:
            request = CryptoLatestQuoteRequest(symbol_or_symbols=alpaca_symbol)
            quote = self.alpaca_client.get_crypto_latest_quote(request)
            
            if quote and alpaca_symbol in quote:
                q = quote[alpaca_symbol]
                return {
                    'symbol': symbol.upper(),
                    'normalized': alpaca_symbol,
                    'source': 'alpaca',
                    'bid': float(q.bid_price) if q.bid_price else 0,
                    'ask': float(q.ask_price) if q.ask_price else 0,
                    'bid_size': float(q.bid_size) if q.bid_size else 0,
                    'ask_size': float(q.ask_size) if q.ask_size else 0,
                    'timestamp': q.timestamp,
                }
        except Exception as e:
            logger.debug(f"Alpaca quote error: {e}")
        
        return None
    
    async def _get_quote_yfinance(self, symbol: str) -> Optional[Dict[str, Any]]:
        """Get quote from Yahoo Finance."""
        if not YFINANCE_AVAILABLE:
            return None
        
        yf_symbol = self.normalize_symbol(symbol)
        
        try:
            loop = asyncio.get_event_loop()
            ticker = await loop.run_in_executor(None, yf.Ticker, yf_symbol)
            info = await loop.run_in_executor(None, lambda: ticker.info)
            
            if not info:
                return None
            
            return {
                'symbol': symbol.upper(),
                'normalized': yf_symbol,
                'source': 'yfinance',
                'bid': float(info.get('bid', 0) or 0),
                'ask': float(info.get('ask', 0) or 0),
                'bid_size': 0,
                'ask_size': 0,
                'price': float(info.get('regularMarketPrice') or info.get('currentPrice') or 0),
                'high': float(info.get('dayHigh', 0) or 0),
                'low': float(info.get('dayLow', 0) or 0),
                'volume': int(info.get('volume', 0) or 0),
                'previous_close': float(info.get('previousClose', 0) or 0),
                'market_cap': info.get('marketCap', 0),
                'timestamp': datetime.now(),
            }
        except Exception as e:
            logger.debug(f"YFinance quote error: {e}")
        
        return None
    
    async def get_bars(self, symbol: str, timeframe: str = '1D', 
                       limit: int = 100) -> List[Dict[str, Any]]:
        """
        Get historical bars for a crypto symbol.
        
        Args:
            symbol: Crypto symbol
            timeframe: '1Min', '5Min', '15Min', '1H', '1D'
            limit: Number of bars
            
        Returns:
            List of bar dictionaries
        """
        # Prefer yfinance for historical data
        if YFINANCE_AVAILABLE:
            return await self._get_bars_yfinance(symbol, timeframe, limit)
        
        return []
    
    async def _get_bars_yfinance(self, symbol: str, timeframe: str, 
                                  limit: int) -> List[Dict[str, Any]]:
        """Get historical bars from Yahoo Finance."""
        if not YFINANCE_AVAILABLE:
            return []
        
        yf_symbol = self.normalize_symbol(symbol)
        
        # Map timeframes
        period_map = {
            '1Min': '1d',
            '5Min': '5d',
            '15Min': '1mo',
            '1H': '1mo',
            '1D': '1y',
        }
        interval_map = {
            '1Min': '1m',
            '5Min': '5m',
            '15Min': '15m',
            '1H': '1h',
            '1D': '1d',
        }
        
        period = period_map.get(timeframe, '1y')
        interval = interval_map.get(timeframe, '1d')
        
        try:
            loop = asyncio.get_event_loop()
            ticker = await loop.run_in_executor(None, yf.Ticker, yf_symbol)
            hist = await loop.run_in_executor(
                None,
                lambda: ticker.history(period=period, interval=interval)
            )
            
            if hist.empty:
                return []
            
            bars = []
            for idx, row in hist.iterrows():
                bars.append({
                    't': idx,
                    'o': float(row['Open']),
                    'h': float(row['High']),
                    'l': float(row['Low']),
                    'c': float(row['Close']),
                    'v': int(row['Volume']),
                })
            
            return bars[-limit:] if len(bars) > limit else bars
            
        except Exception as e:
            logger.error(f"Error getting bars for {symbol}: {e}")
            return []


# Singleton instance
_crypto_client = None


def get_crypto_client() -> CryptoClient:
    """Get crypto client singleton."""
    global _crypto_client
    if _crypto_client is None:
        _crypto_client = CryptoClient()
    return _crypto_client


# Test the client
if __name__ == "__main__":
    async def test():
        print("Testing Crypto Client...")
        client = get_crypto_client()
        
        # Test symbol normalization
        print("\n🔤 Testing symbol normalization:")
        for symbol in ['BTC', 'btc', 'BTCUSD', 'BTC/USD', 'bitcoin']:
            print(f"   {symbol} -> {client.normalize_symbol(symbol)}")
        
        # Test price fetching
        print("\n💰 Testing price fetching:")
        for symbol in ['BTC', 'ETH', 'SOL']:
            print(f"\n   Testing {symbol}:")
            price = await client.get_current_price(symbol)
            if price:
                print(f"   Price: ${price:,.2f}")
            else:
                print(f"   Could not get price")
        
        print("\n✅ Crypto client test complete!")
    
    asyncio.run(test())