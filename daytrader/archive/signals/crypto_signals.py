"""
Crypto Signal Detection Module
Task: QNT-008 - Detect trading signals in cryptocurrency markets

Detects:
- Price breakouts
- Volume anomalies
- Volatility patterns
- Correlation shifts
- On-chain signals
"""

import os
import json
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Tuple
from dataclasses import dataclass, field
from enum import Enum
import statistics
import math

# Local imports
import sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from utils.db import DatabaseManager
from signals.signal_generator import TradingSignal, SignalDirection, SignalType


class CryptoSignalType(Enum):
    """Types of crypto signals"""
    PRICE_BREAKOUT = "price_breakout"
    VOLUME_SPIKE = "volume_spike"
    VOLATILITY_EXPANSION = "volatility_expansion"
    CORRELATION_BREAK = "correlation_break"
    WHALE_MOVEMENT = "whale_movement"
    FLOW_ANOMALY = "flow_anomaly"
    EXCHANGE_OUTFLOW = "exchange_outflow"
    EXCHANGE_INFLOW = "exchange_inflow"
    FUNDING_RATE = "funding_rate"
    LIQUIDATION_CASCADE = "liquidation_cascade"


class TimeFrame(Enum):
    """Timeframes for crypto analysis"""
    MINUTE_1 = "1m"
    MINUTE_5 = "5m"
    MINUTE_15 = "15m"
    HOUR_1 = "1h"
    HOUR_4 = "4h"
    DAY_1 = "1d"


@dataclass
class CryptoPrice:
    """Crypto price data"""
    symbol: str
    price: float
    volume_24h: float
    market_cap: float
    high_24h: float
    low_24h: float
    price_change_24h: float
    price_change_7d: float
    timestamp: datetime
    
    def to_dict(self) -> Dict:
        return {
            "symbol": self.symbol,
            "price": self.price,
            "volume_24h": self.volume_24h,
            "market_cap": self.market_cap,
            "high_24h": self.high_24h,
            "low_24h": self.low_24h,
            "price_change_24h": self.price_change_24h,
            "price_change_7d": self.price_change_7d,
            "timestamp": self.timestamp.isoformat()
        }


@dataclass
class CryptoSignal:
    """Signal detected in crypto market"""
    symbol: str
    signal_type: CryptoSignalType
    direction: SignalDirection
    strength: float
    confidence: float
    timeframe: TimeFrame
    timestamp: datetime
    price: float
    details: Dict = field(default_factory=dict)
    
    def to_dict(self) -> Dict:
        return {
            "symbol": self.symbol,
            "signal_type": self.signal_type.value,
            "direction": self.direction.value,
            "strength": self.strength,
            "confidence": self.confidence,
            "timeframe": self.timeframe.value,
            "timestamp": self.timestamp.isoformat(),
            "price": self.price,
            "details": self.details
        }
    
    def to_trading_signal(self) -> TradingSignal:
        """Convert to standard TradingSignal"""
        return TradingSignal(
            symbol=self.symbol,
            direction=self.direction,
            strength=self.strength,
            confidence=self.confidence,
            signal_type=SignalType.CONGFLUENCE,
            timestamp=self.timestamp,
            price=self.price,
            metadata={"crypto_signal_type": self.signal_type.value, "timeframe": self.timeframe.value},
            components=[{"type": self.signal_type.value, "strength": self.strength}]
        )


@dataclass
class CryptoAnalysis:
    """Complete crypto analysis result"""
    symbol: str
    current_price: float
    signals: List[CryptoSignal]
    overall_direction: SignalDirection
    overall_strength: float
    volatility: float
    volume_profile: str
    correlation_with_btc: float
    correlation_with_eth: float
    on_chain_health: str
    market_sentiment: str
    timestamp: datetime
    
    def to_dict(self) -> Dict:
        return {
            "symbol": self.symbol,
            "current_price": self.current_price,
            "signals": [s.to_dict() for s in self.signals],
            "overall_direction": self.overall_direction.value,
            "overall_strength": self.overall_strength,
            "volatility": self.volatility,
            "volume_profile": self.volume_profile,
            "correlation_with_btc": self.correlation_with_btc,
            "correlation_with_eth": self.correlation_with_eth,
            "on_chain_health": self.on_chain_health,
            "market_sentiment": self.market_sentiment,
            "timestamp": self.timestamp.isoformat()
        }


class CryptoSignalDetector:
    """Detects trading signals in cryptocurrency markets"""
    
    # Major cryptocurrencies to monitor
    MAJOR_CRYPTOS = ["BTC", "ETH", "SOL", "AVAX", "MATIC", "LINK", "UNI", "AAVE"]
    
    # Detection thresholds
    PRICE_BREAKOUT_THRESHOLD = 0.05  # 5% move
    VOLUME_SPIKE_THRESHOLD = 2.5  # 2.5x average volume
    VOLATILITY_THRESHOLD = 0.03  # 3% hourly range
    CORRELATION_BREAK_THRESHOLD = 0.3  # 0.3 correlation change
    WHALE_THRESHOLD = 1000000  # $1M transaction
    
    def __init__(self, db_path: str = None):
        """Initialize crypto signal detector"""
        self.db = DatabaseManager(db_path) if db_path else DatabaseManager()
        self._price_cache: Dict[str, List[CryptoPrice]] = {}
        self._correlation_cache: Dict[str, float] = {}
    
    def load_price_history(self, symbol: str, prices: List[Dict]) -> None:
        """Load price history for analysis"""
        self._price_cache[symbol] = [
            CryptoPrice(
                symbol=p["symbol"],
                price=p["price"],
                volume_24h=p.get("volume_24h", 0),
                market_cap=p.get("market_cap", 0),
                high_24h=p.get("high_24h", p["price"]),
                low_24h=p.get("low_24h", p["price"]),
                price_change_24h=p.get("price_change_24h", 0),
                price_change_7d=p.get("price_change_7d", 0),
                timestamp=datetime.fromisoformat(p["timestamp"]) if isinstance(p["timestamp"], str) else p["timestamp"]
            )
            for p in prices
        ]
    
    def detect_signals(self, symbol: str, current_price: CryptoPrice,
                      price_history: List[Dict] = None) -> CryptoAnalysis:
        """
        Detect all signals for a cryptocurrency.
        
        Args:
            symbol: Crypto symbol
            current_price: Current price data
            price_history: Historical prices (uses cache if None)
            
        Returns:
            CryptoAnalysis with all detected signals
        """
        if price_history:
            self.load_price_history(symbol, price_history)
        
        history = self._price_cache.get(symbol, [])
        signals = []
        
        # Detect various signal types
        signals.extend(self._detect_price_breakout(symbol, current_price, history))
        signals.extend(self._detect_volume_spike(symbol, current_price, history))
        signals.extend(self._detect_volatility_expansion(symbol, current_price, history))
        signals.extend(self._detect_correlation_break(symbol, current_price))
        signals.extend(self._detect_whale_movement(symbol, current_price))
        signals.extend(self._detect_exchange_flow(symbol, current_price))
        
        # Calculate overall metrics
        overall_direction, overall_strength = self._calculate_overall_direction(signals)
        volatility = self._calculate_volatility(history)
        volume_profile = self._analyze_volume_profile(history)
        btc_correlation = self._correlation_cache.get(f"{symbol}_BTC", 0.5)
        eth_correlation = self._correlation_cache.get(f"{symbol}_ETH", 0.5)
        
        return CryptoAnalysis(
            symbol=symbol,
            current_price=current_price.price,
            signals=signals,
            overall_direction=overall_direction,
            overall_strength=overall_strength,
            volatility=volatility,
            volume_profile=volume_profile,
            correlation_with_btc=btc_correlation,
            correlation_with_eth=eth_correlation,
            on_chain_health="unknown",  # Would need on-chain data
            market_sentiment="neutral",  # Would need sentiment analysis
            timestamp=datetime.now()
        )
    
    def _detect_price_breakout(self, symbol: str, current: CryptoPrice,
                               history: List[CryptoPrice]) -> List[CryptoSignal]:
        """Detect price breakouts"""
        signals = []
        
        if len(history) < 24:
            return signals
        
        # Get recent high/low
        recent_high = max(p.high_24h for p in history[-24:])
        recent_low = min(p.low_24h for p in history[-24:])
        range_size = (recent_high - recent_low) / recent_low if recent_low > 0 else 0
        
        # Check for breakout
        if current.price > recent_high:
            strength = min(1.0, (current.price - recent_high) / recent_high * 10)
            signals.append(CryptoSignal(
                symbol=symbol,
                signal_type=CryptoSignalType.PRICE_BREAKOUT,
                direction=SignalDirection.BULLISH,
                strength=strength,
                confidence=0.7,
                timeframe=TimeFrame.HOUR_1,
                timestamp=datetime.now(),
                price=current.price,
                details={
                    "breakout_level": recent_high,
                    "breakout_percent": (current.price - recent_high) / recent_high * 100,
                    "range_size": range_size * 100
                }
            ))
        elif current.price < recent_low:
            strength = min(1.0, (recent_low - current.price) / recent_low * 10)
            signals.append(CryptoSignal(
                symbol=symbol,
                signal_type=CryptoSignalType.PRICE_BREAKOUT,
                direction=SignalDirection.BEARISH,
                strength=strength,
                confidence=0.7,
                timeframe=TimeFrame.HOUR_1,
                timestamp=datetime.now(),
                price=current.price,
                details={
                    "breakdown_level": recent_low,
                    "breakdown_percent": (recent_low - current.price) / recent_low * 100,
                    "range_size": range_size * 100
                }
            ))
        
        # Check for significant price change
        if abs(current.price_change_24h) >= self.PRICE_BREAKOUT_THRESHOLD:
            direction = SignalDirection.BULLISH if current.price_change_24h > 0 else SignalDirection.BEARISH
            strength = min(1.0, abs(current.price_change_24h) / 0.1)  # Scale to 10%
            
            signals.append(CryptoSignal(
                symbol=symbol,
                signal_type=CryptoSignalType.PRICE_BREAKOUT,
                direction=direction,
                strength=strength,
                confidence=0.75,
                timeframe=TimeFrame.DAY_1,
                timestamp=datetime.now(),
                price=current.price,
                details={
                    "price_change_24h": current.price_change_24h * 100,
                    "price_change_7d": current.price_change_7d * 100
                }
            ))
        
        return signals
    
    def _detect_volume_spike(self, symbol: str, current: CryptoPrice,
                            history: List[CryptoPrice]) -> List[CryptoSignal]:
        """Detect volume anomalies"""
        signals = []
        
        if len(history) < 24:
            return signals
        
        # Calculate average volume
        avg_volume = statistics.mean(p.volume_24h for p in history[-24:] if p.volume_24h > 0)
        
        if avg_volume == 0:
            return signals
        
        volume_ratio = current.volume_24h / avg_volume
        
        if volume_ratio >= self.VOLUME_SPIKE_THRESHOLD:
            # Direction based on price movement
            direction = SignalDirection.BULLISH if current.price_change_24h > 0.02 else \
                       SignalDirection.BEARISH if current.price_change_24h < -0.02 else \
                       SignalDirection.NEUTRAL
            
            strength = min(1.0, volume_ratio / 5)
            
            signals.append(CryptoSignal(
                symbol=symbol,
                signal_type=CryptoSignalType.VOLUME_SPIKE,
                direction=direction,
                strength=strength,
                confidence=0.7,
                timeframe=TimeFrame.HOUR_1,
                timestamp=datetime.now(),
                price=current.price,
                details={
                    "volume_ratio": volume_ratio,
                    "current_volume": current.volume_24h,
                    "average_volume": avg_volume
                }
            ))
        
        return signals
    
    def _detect_volatility_expansion(self, symbol: str, current: CryptoPrice,
                                     history: List[CryptoPrice]) -> List[CryptoSignal]:
        """Detect volatility expansion"""
        signals = []
        
        if len(history) < 24:
            return signals
        
        # Calculate hourly ranges
        ranges = [(p.high_24h - p.low_24h) / p.price for p in history[-24:] if p.price > 0]
        avg_range = statistics.mean(ranges)
        current_range = (current.high_24h - current.low_24h) / current.price if current.price > 0 else 0
        
        # Check for volatility expansion
        if current_range > avg_range * 2 and current_range > self.VOLATILITY_THRESHOLD:
            signals.append(CryptoSignal(
                symbol=symbol,
                signal_type=CryptoSignalType.VOLATILITY_EXPANSION,
                direction=SignalDirection.NEUTRAL,
                strength=min(1.0, current_range / avg_range / 3),
                confidence=0.65,
                timeframe=TimeFrame.HOUR_1,
                timestamp=datetime.now(),
                price=current.price,
                details={
                    "current_range": current_range * 100,
                    "average_range": avg_range * 100,
                    "range_ratio": current_range / avg_range
                }
            ))
        
        return signals
    
    def _detect_correlation_break(self, symbol: str, current: CryptoPrice) -> List[CryptoSignal]:
        """Detect correlation breaks with BTC/ETH"""
        signals = []
        
        # In production, would calculate actual correlation
        # For now, use cached values
        btc_corr = self._correlation_cache.get(f"{symbol}_BTC", 0.7)
        eth_corr = self._correlation_cache.get(f"{symbol}_ETH", 0.6)
        
        # Check for correlation breaks
        if abs(btc_corr) < self.CORRELATION_BREAK_THRESHOLD:
            signals.append(CryptoSignal(
                symbol=symbol,
                signal_type=CryptoSignalType.CORRELATION_BREAK,
                direction=SignalDirection.NEUTRAL,
                strength=min(1.0, 1 - abs(btc_corr)),
                confidence=0.6,
                timeframe=TimeFrame.DAY_1,
                timestamp=datetime.now(),
                price=current.price,
                details={
                    "btc_correlation": btc_corr,
                    "correlation_break": True
                }
            ))
        
        return signals
    
    def _detect_whale_movement(self, symbol: str, current: CryptoPrice) -> List[CryptoSignal]:
        """Detect large whale movements"""
        signals = []
        
        # In production, would check on-chain data
        # For now, return placeholder
        # Would integrate with blockchain APIs to detect large transfers
        
        return signals
    
    def _detect_exchange_flow(self, symbol: str, current: CryptoPrice) -> List[CryptoSignal]:
        """Detect exchange inflows/outflows"""
        signals = []
        
        # In production, would check exchange wallet movements
        # For now, return placeholder
        # Would integrate with Glassnode or similar APIs
        
        return signals
    
    def _calculate_overall_direction(self, signals: List[CryptoSignal]) -> Tuple[SignalDirection, float]:
        """Calculate overall direction from all signals"""
        if not signals:
            return SignalDirection.NEUTRAL, 0.0
        
        bullish = sum(s.strength for s in signals if s.direction == SignalDirection.BULLISH)
        bearish = sum(s.strength for s in signals if s.direction == SignalDirection.BEARISH)
        neutral = sum(s.strength for s in signals if s.direction == SignalDirection.NEUTRAL)
        
        total = bullish + bearish + neutral
        
        if total == 0:
            return SignalDirection.NEUTRAL, 0.0
        
        if bullish > bearish and bullish > neutral:
            return SignalDirection.BULLISH, bullish / total
        elif bearish > bullish and bearish > neutral:
            return SignalDirection.BEARISH, bearish / total
        else:
            return SignalDirection.NEUTRAL, neutral / total
    
    def _calculate_volatility(self, history: List[CryptoPrice]) -> float:
        """Calculate historical volatility"""
        if len(history) < 2:
            return 0.0
        
        returns = []
        for i in range(1, len(history)):
            if history[i-1].price > 0:
                ret = (history[i].price - history[i-1].price) / history[i-1].price
                returns.append(ret)
        
        if not returns:
            return 0.0
        
        # Annualized volatility
        return statistics.stdev(returns) * math.sqrt(365) if len(returns) > 1 else 0.0
    
    def _analyze_volume_profile(self, history: List[CryptoPrice]) -> str:
        """Analyze volume profile"""
        if len(history) < 7:
            return "unknown"
        
        recent_vol = statistics.mean(p.volume_24h for p in history[-7:] if p.volume_24h > 0)
        older_vol = statistics.mean(p.volume_24h for p in history[-30:-7] if p.volume_24h > 0) if len(history) >= 30 else recent_vol
        
        if older_vol == 0:
            return "unknown"
        
        ratio = recent_vol / older_vol
        
        if ratio > 1.5:
            return "increasing"
        elif ratio < 0.67:
            return "decreasing"
        else:
            return "stable"
    
    def scan_all_cryptos(self, symbols: List[str] = None) -> Dict[str, CryptoAnalysis]:
        """
        Scan all major cryptocurrencies for signals.
        
        Args:
            symbols: List of symbols to scan (default: major cryptos)
            
        Returns:
            Dict mapping symbol to analysis
        """
        symbols = symbols or self.MAJOR_CRYPTOS
        results = {}
        
        for symbol in symbols:
            # In production, would fetch current price
            # For now, create placeholder
            current = CryptoPrice(
                symbol=symbol,
                price=0,
                volume_24h=0,
                market_cap=0,
                high_24h=0,
                low_24h=0,
                price_change_24h=0,
                price_change_7d=0,
                timestamp=datetime.now()
            )
            
            history = self._price_cache.get(symbol, [])
            results[symbol] = self.detect_signals(symbol, current, history if history else None)
        
        return results
    
    def get_top_signals(self, symbols: List[str] = None, 
                       min_strength: float = 0.5) -> List[CryptoSignal]:
        """
        Get top signals across all cryptos.
        
        Args:
            symbols: Symbols to analyze
            min_strength: Minimum signal strength
            
        Returns:
            List of strongest signals
        """
        all_signals = []
        
        for symbol in (symbols or self.MAJOR_CRYPTOS):
            history = self._price_cache.get(symbol, [])
            if history:
                current = history[-1] if history else None
                if current:
                    analysis = self.detect_signals(symbol, current, history)
                    all_signals.extend(analysis.signals)
        
        # Filter and sort by strength
        filtered = [s for s in all_signals if s.strength >= min_strength]
        return sorted(filtered, key=lambda s: s.strength, reverse=True)


# Convenience functions for OpenClaw integration
def detect_crypto_signals(symbol: str, current_price: Dict, 
                         price_history: List[Dict] = None) -> Dict:
    """
    Detect crypto signals for a symbol.
    
    Args:
        symbol: Crypto symbol
        current_price: Current price data
        price_history: Historical prices (optional)
        
    Returns:
        Analysis results
    """
    detector = CryptoSignalDetector()
    
    current = CryptoPrice(
        symbol=symbol,
        price=current_price["price"],
        volume_24h=current_price.get("volume_24h", 0),
        market_cap=current_price.get("market_cap", 0),
        high_24h=current_price.get("high_24h", current_price["price"]),
        low_24h=current_price.get("low_24h", current_price["price"]),
        price_change_24h=current_price.get("price_change_24h", 0),
        price_change_7d=current_price.get("price_change_7d", 0),
        timestamp=datetime.now()
    )
    
    analysis = detector.detect_signals(symbol, current, price_history)
    return analysis.to_dict()


def scan_crypto_market(symbols: List[str] = None) -> Dict:
    """
    Scan crypto market for signals.
    
    Args:
        symbols: Symbols to scan (default: major cryptos)
        
    Returns:
        Dict with all analyses
    """
    detector = CryptoSignalDetector()
    results = detector.scan_all_cryptos(symbols)
    
    return {
        "timestamp": datetime.now().isoformat(),
        "analyses": {k: v.to_dict() for k, v in results.items()}
    }


def get_crypto_breakouts(symbols: List[str] = None, 
                        min_strength: float = 0.5) -> List[Dict]:
    """
    Get crypto breakouts.
    
    Args:
        symbols: Symbols to check
        min_strength: Minimum strength threshold
        
    Returns:
        List of breakout signals
    """
    detector = CryptoSignalDetector()
    signals = detector.get_top_signals(symbols, min_strength)
    
    breakouts = [s for s in signals if s.signal_type == CryptoSignalType.PRICE_BREAKOUT]
    return [s.to_dict() for s in breakouts]


if __name__ == "__main__":
    # Test the crypto signal detector
    print("Testing Crypto Signal Detector...")
    
    detector = CryptoSignalDetector()
    
    # Create mock price history
    import random
    mock_history = []
    base_price = 45000
    
    for i in range(48):
        price = base_price + random.uniform(-1000, 1000)
        mock_history.append({
            "symbol": "BTC",
            "price": price,
            "volume_24h": random.uniform(1e9, 3e9),
            "market_cap": 8e11,
            "high_24h": price + random.uniform(200, 500),
            "low_24h": price - random.uniform(200, 500),
            "price_change_24h": random.uniform(-0.05, 0.05),
            "price_change_7d": random.uniform(-0.1, 0.1),
            "timestamp": (datetime.now() - timedelta(hours=i)).isoformat()
        })
    
    current_price = {
        "price": base_price + 1000,  # Breakout
        "volume_24h": 5e9,  # High volume
        "market_cap": 8e11,
        "high_24h": base_price + 1500,
        "low_24h": base_price - 500,
        "price_change_24h": 0.06,
        "price_change_7d": 0.08
    }
    
    analysis = detector.detect_signals("BTC", 
        CryptoPrice(**{"symbol": "BTC", **current_price, "timestamp": datetime.now()}),
        mock_history)
    
    print(f"Crypto Analysis: {json.dumps(analysis.to_dict(), indent=2)}")