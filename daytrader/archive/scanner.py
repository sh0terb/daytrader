"""
Market scanner for finding trading opportunities.
"""
import asyncio
from datetime import datetime, timedelta
from typing import List, Dict, Optional, Set
import pandas as pd

from broker import AlpacaBroker
from strategy import Strategy, TradeSignal, Signal, MomentumStrategy
from config import MAX_POSITIONS, TRADE_SYMBOLS
from logger import logger


class MarketScanner:
    """Scans market for trading opportunities."""
    
    def __init__(self, broker: AlpacaBroker, strategy: Optional[Strategy] = None):
        self.broker = broker
        self.strategy = strategy or MomentumStrategy()
        self.scanned_symbols: Set[str] = set()
        self.opportunities: List[Dict] = []
        self.logger = logger
    
    async def scan_symbol(self, symbol: str, timeframe: str = '5Min',
                          limit: int = 100) -> Optional[Dict]:
        """Scan a single symbol for trading opportunities."""
        try:
            # Get historical data
            df = await self.broker.get_bars(symbol, timeframe, limit)
            
            if df.empty or len(df) < 50:
                self.logger.debug(f"Not enough data for {symbol}")
                return None
            
            # Add symbol to dataframe
            df['symbol'] = symbol
            
            # Check if we have a position
            position = await self.broker.get_position(symbol)
            
            # Generate signal
            signal = self.strategy.generate_signal(df, position)
            
            # Only return if there's a meaningful signal
            if signal.signal == Signal.HOLD:
                return None
            
            if signal.confidence < 0.3:
                return None
            
            opportunity = {
                'symbol': symbol,
                'signal': signal.signal.name,
                'confidence': signal.confidence,
                'price': signal.entry_price,
                'stop_loss': signal.stop_loss,
                'take_profit': signal.take_profit,
                'reason': signal.reason,
                'position': position
            }
            
            return opportunity
            
        except Exception as e:
            self.logger.error(f"Error scanning {symbol}: {e}")
            return None
    
    async def scan_all(self, symbols: Optional[List[str]] = None,
                       timeframe: str = '5Min') -> List[Dict]:
        """Scan all symbols for opportunities."""
        symbols = symbols or TRADE_SYMBOLS
        self.opportunities = []
        
        self.logger.info(f"Scanning {len(symbols)} symbols...")
        
        # Scan symbols concurrently
        tasks = [self.scan_symbol(symbol, timeframe) for symbol in symbols]
        results = await asyncio.gather(*tasks)
        
        # Filter valid opportunities
        for result in results:
            if result:
                self.opportunities.append(result)
        
        # Sort by confidence
        self.opportunities.sort(key=lambda x: x['confidence'], reverse=True)
        
        self.logger.info(f"Found {len(self.opportunities)} opportunities")
        return self.opportunities
    
    async def scan_top_gainers(self, limit: int = 10) -> List[str]:
        """Scan for top gaining stocks."""
        # This would require a screener API - for now return configured symbols
        return TRADE_SYMBOLS[:limit]
    
    async def scan_top_losers(self, limit: int = 10) -> List[str]:
        """Scan for top losing stocks."""
        # This would require a screener API - for now return configured symbols
        return TRADE_SYMBOLS[-limit:] if len(TRADE_SYMBOLS) > limit else TRADE_SYMBOLS
    
    async def scan_high_volume(self, min_volume_ratio: float = 2.0) -> List[Dict]:
        """Scan for stocks with unusually high volume."""
        opportunities = []
        
        for symbol in TRADE_SYMBOLS:
            try:
                df = await self.broker.get_bars(symbol, '5Min', 50)
                if df.empty:
                    continue
                
                # Calculate volume ratio
                avg_volume = df['volume'].iloc[:-1].mean()
                current_volume = df['volume'].iloc[-1]
                
                if avg_volume > 0:
                    volume_ratio = current_volume / avg_volume
                    
                    if volume_ratio >= min_volume_ratio:
                        # Also check for price movement
                        price_change = (df['close'].iloc[-1] - df['close'].iloc[-2]) / df['close'].iloc[-2] * 100
                        
                        opportunities.append({
                            'symbol': symbol,
                            'volume_ratio': volume_ratio,
                            'price_change': price_change,
                            'volume': current_volume,
                            'avg_volume': avg_volume
                        })
            except Exception as e:
                self.logger.debug(f"Error scanning volume for {symbol}: {e}")
                continue
        
        # Sort by volume ratio
        opportunities.sort(key=lambda x: x['volume_ratio'], reverse=True)
        return opportunities
    
    async def scan_breakouts(self, lookback: int = 20) -> List[Dict]:
        """Scan for potential breakouts."""
        opportunities = []
        
        for symbol in TRADE_SYMBOLS:
            try:
                df = await self.broker.get_bars(symbol, '5Min', lookback + 10)
                if df.empty or len(df) < lookback:
                    continue
                
                # Calculate resistance and support
                resistance = df['high'].iloc[:-1].max()
                support = df['low'].iloc[:-1].min()
                current_price = df['close'].iloc[-1]
                
                # Check for breakout setup
                distance_to_resistance = (resistance - current_price) / current_price * 100
                distance_to_support = (current_price - support) / current_price * 100
                
                # Near resistance with potential breakout
                if abs(distance_to_resistance) < 1:  # Within 1% of resistance
                    opportunities.append({
                        'symbol': symbol,
                        'type': 'resistance_breakout',
                        'price': current_price,
                        'resistance': resistance,
                        'support': support,
                        'distance_pct': distance_to_resistance
                    })
                
                # Near support with potential breakdown
                if abs(distance_to_support) < 1:  # Within 1% of support
                    opportunities.append({
                        'symbol': symbol,
                        'type': 'support_breakdown',
                        'price': current_price,
                        'resistance': resistance,
                        'support': support,
                        'distance_pct': distance_to_support
                    })
                    
            except Exception as e:
                self.logger.debug(f"Error scanning breakout for {symbol}: {e}")
                continue
        
        return opportunities
    
    async def get_market_status(self) -> Dict:
        """Get overall market status and sentiment."""
        try:
            # Get market clock
            clock = await self.broker.get_market_clock()
            
            # Get account info
            account = await self.broker.get_account()
            
            # Get positions
            positions = await self.broker.get_positions()
            
            return {
                'market_open': clock['is_open'],
                'next_open': clock['next_open'],
                'next_close': clock['next_close'],
                'buying_power': account['buying_power'],
                'portfolio_value': account['portfolio_value'],
                'day_trade_count': account['daytrade_count'],
                'positions_count': len(positions),
                'positions': positions
            }
        except Exception as e:
            self.logger.error(f"Error getting market status: {e}")
            return {}
    
    def filter_by_confidence(self, min_confidence: float = 0.5) -> List[Dict]:
        """Filter opportunities by minimum confidence."""
        return [o for o in self.opportunities if o['confidence'] >= min_confidence]
    
    def filter_by_signal(self, signal_type: Signal) -> List[Dict]:
        """Filter opportunities by signal type."""
        return [o for o in self.opportunities if o['signal'] == signal_type.name]
    
    def get_buy_opportunities(self) -> List[Dict]:
        """Get all buy opportunities."""
        return [o for o in self.opportunities if 'BUY' in o['signal']]
    
    def get_sell_opportunities(self) -> List[Dict]:
        """Get all sell opportunities."""
        return [o for o in self.opportunities if 'SELL' in o['signal']]


class ContinuousScanner:
    """Runs continuous scanning during market hours."""
    
    def __init__(self, broker: AlpacaBroker, interval_seconds: int = 60):
        self.broker = broker
        self.scanner = MarketScanner(broker)
        self.interval_seconds = interval_seconds
        self.running = False
        self.logger = logger
    
    async def start(self, on_opportunity: callable):
        """Start continuous scanning."""
        self.running = True
        self.logger.info("Starting continuous scanner...")
        
        while self.running:
            try:
                # Check if market is open
                is_open = await self.broker.is_market_open()
                
                if is_open:
                    # Scan for opportunities
                    opportunities = await self.scanner.scan_all()
                    
                    # Call callback with opportunities
                    if opportunities:
                        await on_opportunity(opportunities)
                
                # Wait for next interval
                await asyncio.sleep(self.interval_seconds)
                
            except Exception as e:
                self.logger.error(f"Error in continuous scanner: {e}")
                await asyncio.sleep(5)
    
    def stop(self):
        """Stop continuous scanning."""
        self.running = False
        self.logger.info("Stopped continuous scanner")