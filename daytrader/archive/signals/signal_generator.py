"""
Signal Generator Module
Task: QNT-002 - Generate trading signals from technical analysis

Combines multiple indicators to generate actionable signals:
- RSI, MACD, Bollinger Bands
- VWAP, EMA crossovers
- Volume analysis
- Signal strength scoring
"""

import os
import json
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Tuple
from dataclasses import dataclass, field
from enum import Enum
import statistics

# Local imports
import sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from utils.db import DatabaseManager
from utils.indicators import TechnicalIndicators


class SignalDirection(Enum):
    """Signal direction"""
    BULLISH = "bullish"
    BEARISH = "bearish"
    NEUTRAL = "neutral"


class SignalStrength(Enum):
    """Signal strength levels"""
    WEAK = 1
    MODERATE = 2
    STRONG = 3
    VERY_STRONG = 4


class SignalType(Enum):
    """Types of trading signals"""
    TREND_FOLLOW = "trend_follow"
    MEAN_REVERT = "mean_revert"
    BREAKOUT = "breakout"
    MOMENTUM = "momentum"
    PATTERN = "pattern"
    CONFLUENCE = "confluence"


@dataclass
class TradingSignal:
    """A generated trading signal"""
    symbol: str
    direction: SignalDirection
    strength: float  # 0.0 to 1.0
    confidence: float  # 0.0 to 1.0
    signal_type: SignalType
    timestamp: datetime
    price: float
    indicators: Dict[str, float] = field(default_factory=dict)
    components: List[Dict] = field(default_factory=list)
    metadata: Dict = field(default_factory=dict)
    
    @property
    def is_actionable(self) -> bool:
        """Check if signal is strong enough to act on"""
        return self.strength >= 0.4 and self.confidence >= 0.6
    
    @property
    def strength_level(self) -> SignalStrength:
        """Convert numeric strength to level"""
        if self.strength >= 0.8:
            return SignalStrength.VERY_STRONG
        elif self.strength >= 0.6:
            return SignalStrength.STRONG
        elif self.strength >= 0.4:
            return SignalStrength.MODERATE
        else:
            return SignalStrength.WEAK
    
    def to_dict(self) -> Dict:
        """Convert to dictionary for serialization"""
        return {
            "symbol": self.symbol,
            "direction": self.direction.value,
            "strength": self.strength,
            "strength_level": self.strength_level.name,
            "confidence": self.confidence,
            "signal_type": self.signal_type.value,
            "timestamp": self.timestamp.isoformat(),
            "price": self.price,
            "is_actionable": self.is_actionable,
            "indicators": self.indicators,
            "components": self.components,
            "metadata": self.metadata
        }


class SignalGenerator:
    """Generates trading signals from technical analysis"""
    
    # Indicator weights for signal generation
    INDICATOR_WEIGHTS = {
        "rsi": 0.20,
        "macd": 0.20,
        "ema_cross": 0.15,
        "vwap": 0.15,
        "bollinger": 0.10,
        "volume": 0.10,
        "momentum": 0.10
    }
    
    # Thresholds for signal generation
    RSI_OVERSOLD = 30
    RSI_OVERBOUGHT = 70
    VOLUME_SPIKE_THRESHOLD = 2.0  # 2x average volume
    
    def __init__(self, db_path: str = None):
        """Initialize signal generator"""
        self.db = DatabaseManager(db_path) if db_path else DatabaseManager()
        self._price_cache: Dict[str, List[Dict]] = {}
    
    def load_price_history(self, symbol: str, bars: List[Dict]) -> None:
        """Load price history for analysis"""
        self._price_cache[symbol] = bars
    
    def generate_signal(self, symbol: str, current_price: float, 
                       price_history: List[Dict] = None) -> TradingSignal:
        """
        Generate a trading signal for a symbol.
        
        Args:
            symbol: Stock symbol
            current_price: Current price
            price_history: List of OHLCV bars (optional, uses cache if None)
            
        Returns:
            TradingSignal with direction, strength, and components
        """
        if price_history:
            self._price_cache[symbol] = price_history
        
        bars = self._price_cache.get(symbol, [])
        if len(bars) < 50:
            return self._create_neutral_signal(symbol, current_price, "insufficient_data")
        
        # Extract price data
        closes = [b["close"] for b in bars]
        highs = [b["high"] for b in bars]
        lows = [b["low"] for b in bars]
        volumes = [b.get("volume", 0) for b in bars]
        
        # Calculate all indicators
        indicators = self._calculate_all_indicators(closes, highs, lows, volumes)
        
        # Generate component signals
        components = []
        
        # RSI signal
        rsi_signal = self._analyze_rsi(indicators["rsi"])
        components.append(rsi_signal)
        
        # MACD signal
        macd_signal = self._analyze_macd(indicators["macd"])
        components.append(macd_signal)
        
        # EMA crossover signal
        ema_signal = self._analyze_ema_cross(
            current_price, 
            indicators["ema_20"], 
            indicators["ema_50"]
        )
        components.append(ema_signal)
        
        # Bollinger Bands signal
        bb_signal = self._analyze_bollinger(
            current_price,
            indicators["bb_upper"],
            indicators["bb_middle"],
            indicators["bb_lower"]
        )
        components.append(bb_signal)
        
        # Volume signal
        vol_signal = self._analyze_volume(volumes, current_price)
        components.append(vol_signal)
        
        # VWAP signal
        vwap_signal = self._analyze_vwap(current_price, indicators["vwap"])
        components.append(vwap_signal)
        
        # Aggregate signals
        direction, strength, confidence = self._aggregate_signals(components)
        
        # Determine signal type
        signal_type = self._determine_signal_type(components)
        
        return TradingSignal(
            symbol=symbol,
            direction=direction,
            strength=strength,
            confidence=confidence,
            signal_type=signal_type,
            timestamp=datetime.now(),
            price=current_price,
            indicators=indicators,
            components=components,
            metadata={"bars_analyzed": len(bars)}
        )
    
    def _calculate_all_indicators(self, closes: List[float], 
                                   highs: List[float], 
                                   lows: List[float],
                                   volumes: List[float]) -> Dict:
        """Calculate all technical indicators"""
        indicators = {}
        
        # RSI
        indicators["rsi"] = TechnicalIndicators.calculate_rsi(closes, period=14)
        
        # MACD
        macd_result = TechnicalIndicators.calculate_macd(closes)
        indicators["macd"] = macd_result.get("macd", 0)
        indicators["macd_signal"] = macd_result.get("signal", 0)
        indicators["macd_histogram"] = macd_result.get("histogram", 0)
        
        # EMAs
        indicators["ema_20"] = TechnicalIndicators.calculate_ema(closes, period=20)
        indicators["ema_50"] = TechnicalIndicators.calculate_ema(closes, period=50)
        
        # Bollinger Bands
        bb_result = TechnicalIndicators.calculate_bollinger_bands(closes, period=20)
        indicators["bb_upper"] = bb_result.get("upper", 0)
        indicators["bb_middle"] = bb_result.get("middle", 0)
        indicators["bb_lower"] = bb_result.get("lower", 0)
        
        # VWAP (simplified - uses average of high/low/close)
        if volumes and len(volumes) > 0:
            typical_prices = [(h + l + c) / 3 for h, l, c in zip(highs, lows, closes)]
            cumulative_tp_vol = sum(tp * v for tp, v in zip(typical_prices, volumes))
            cumulative_vol = sum(volumes)
            indicators["vwap"] = cumulative_tp_vol / cumulative_vol if cumulative_vol > 0 else closes[-1]
        else:
            indicators["vwap"] = closes[-1]
        
        # ATR for volatility
        indicators["atr"] = TechnicalIndicators.calculate_atr(highs, lows, closes)
        
        return indicators
    
    def _analyze_rsi(self, rsi: float) -> Dict:
        """Analyze RSI for signal"""
        if rsi <= self.RSI_OVERSOLD:
            return {
                "indicator": "rsi",
                "direction": SignalDirection.BULLISH,
                "strength": min(1.0, (self.RSI_OVERSOLD - rsi) / 20 + 0.5),
                "value": rsi,
                "reason": "oversold"
            }
        elif rsi >= self.RSI_OVERBOUGHT:
            return {
                "indicator": "rsi",
                "direction": SignalDirection.BEARISH,
                "strength": min(1.0, (rsi - self.RSI_OVERBOUGHT) / 20 + 0.5),
                "value": rsi,
                "reason": "overbought"
            }
        else:
            # Neutral zone - check momentum
            if 40 <= rsi <= 60:
                return {
                    "indicator": "rsi",
                    "direction": SignalDirection.NEUTRAL,
                    "strength": 0.2,
                    "value": rsi,
                    "reason": "neutral_zone"
                }
            else:
                direction = SignalDirection.BULLISH if rsi > 50 else SignalDirection.BEARISH
                return {
                    "indicator": "rsi",
                    "direction": direction,
                    "strength": 0.3,
                    "value": rsi,
                    "reason": "momentum"
                }
    
    def _analyze_macd(self, macd_data: Dict) -> Dict:
        """Analyze MACD for signal"""
        macd = macd_data.get("macd", 0)
        signal = macd_data.get("signal", 0)
        histogram = macd_data.get("histogram", 0)
        
        if histogram > 0 and macd > signal:
            # Bullish crossover
            strength = min(1.0, abs(histogram) * 10)
            return {
                "indicator": "macd",
                "direction": SignalDirection.BULLISH,
                "strength": strength,
                "value": {"macd": macd, "signal": signal, "histogram": histogram},
                "reason": "bullish_crossover"
            }
        elif histogram < 0 and macd < signal:
            # Bearish crossover
            strength = min(1.0, abs(histogram) * 10)
            return {
                "indicator": "macd",
                "direction": SignalDirection.BEARISH,
                "strength": strength,
                "value": {"macd": macd, "signal": signal, "histogram": histogram},
                "reason": "bearish_crossover"
            }
        else:
            return {
                "indicator": "macd",
                "direction": SignalDirection.NEUTRAL,
                "strength": 0.2,
                "value": {"macd": macd, "signal": signal, "histogram": histogram},
                "reason": "no_crossover"
            }
    
    def _analyze_ema_cross(self, price: float, ema_20: float, ema_50: float) -> Dict:
        """Analyze EMA crossover"""
        if ema_20 > ema_50 and price > ema_20:
            # Bullish alignment
            distance = (price - ema_20) / ema_20
            strength = min(1.0, distance * 10)
            return {
                "indicator": "ema_cross",
                "direction": SignalDirection.BULLISH,
                "strength": strength,
                "value": {"ema_20": ema_20, "ema_50": ema_50, "price": price},
                "reason": "bullish_alignment"
            }
        elif ema_20 < ema_50 and price < ema_20:
            # Bearish alignment
            distance = (ema_20 - price) / ema_20
            strength = min(1.0, distance * 10)
            return {
                "indicator": "ema_cross",
                "direction": SignalDirection.BEARISH,
                "strength": strength,
                "value": {"ema_20": ema_20, "ema_50": ema_50, "price": price},
                "reason": "bearish_alignment"
            }
        else:
            return {
                "indicator": "ema_cross",
                "direction": SignalDirection.NEUTRAL,
                "strength": 0.2,
                "value": {"ema_20": ema_20, "ema_50": ema_50, "price": price},
                "reason": "mixed_alignment"
            }
    
    def _analyze_bollinger(self, price: float, upper: float, middle: float, lower: float) -> Dict:
        """Analyze Bollinger Bands"""
        bandwidth = (upper - lower) / middle if middle > 0 else 0
        
        if price <= lower:
            # Price at lower band - potential bounce
            return {
                "indicator": "bollinger",
                "direction": SignalDirection.BULLISH,
                "strength": min(1.0, bandwidth * 5 + 0.3),
                "value": {"upper": upper, "middle": middle, "lower": lower, "bandwidth": bandwidth},
                "reason": "lower_band_touch"
            }
        elif price >= upper:
            # Price at upper band - potential reversal
            return {
                "indicator": "bollinger",
                "direction": SignalDirection.BEARISH,
                "strength": min(1.0, bandwidth * 5 + 0.3),
                "value": {"upper": upper, "middle": middle, "lower": lower, "bandwidth": bandwidth},
                "reason": "upper_band_touch"
            }
        else:
            # Price within bands
            position = (price - lower) / (upper - lower) if upper != lower else 0.5
            if position > 0.7:
                return {
                    "indicator": "bollinger",
                    "direction": SignalDirection.BEARISH,
                    "strength": 0.3,
                    "value": {"upper": upper, "middle": middle, "lower": lower, "position": position},
                    "reason": "near_upper"
                }
            elif position < 0.3:
                return {
                    "indicator": "bollinger",
                    "direction": SignalDirection.BULLISH,
                    "strength": 0.3,
                    "value": {"upper": upper, "middle": middle, "lower": lower, "position": position},
                    "reason": "near_lower"
                }
            else:
                return {
                    "indicator": "bollinger",
                    "direction": SignalDirection.NEUTRAL,
                    "strength": 0.1,
                    "value": {"upper": upper, "middle": middle, "lower": lower, "position": position},
                    "reason": "middle_range"
                }
    
    def _analyze_volume(self, volumes: List[float], current_price: float) -> Dict:
        """Analyze volume for confirmation"""
        if len(volumes) < 20:
            return {
                "indicator": "volume",
                "direction": SignalDirection.NEUTRAL,
                "strength": 0.1,
                "value": 0,
                "reason": "insufficient_data"
            }
        
        avg_volume = statistics.mean(volumes[-20:])
        current_volume = volumes[-1]
        volume_ratio = current_volume / avg_volume if avg_volume > 0 else 1
        
        if volume_ratio >= self.VOLUME_SPIKE_THRESHOLD:
            return {
                "indicator": "volume",
                "direction": SignalDirection.NEUTRAL,  # Volume alone doesn't indicate direction
                "strength": min(1.0, volume_ratio / 3),
                "value": {"current_volume": current_volume, "avg_volume": avg_volume, "ratio": volume_ratio},
                "reason": "volume_spike"
            }
        else:
            return {
                "indicator": "volume",
                "direction": SignalDirection.NEUTRAL,
                "strength": 0.1,
                "value": {"current_volume": current_volume, "avg_volume": avg_volume, "ratio": volume_ratio},
                "reason": "normal_volume"
            }
    
    def _analyze_vwap(self, price: float, vwap: float) -> Dict:
        """Analyze VWAP position"""
        if vwap <= 0:
            return {
                "indicator": "vwap",
                "direction": SignalDirection.NEUTRAL,
                "strength": 0.1,
                "value": 0,
                "reason": "invalid_vwap"
            }
        
        distance = (price - vwap) / vwap
        
        if price > vwap:
            # Above VWAP - bullish
            strength = min(1.0, abs(distance) * 20)
            return {
                "indicator": "vwap",
                "direction": SignalDirection.BULLISH,
                "strength": strength,
                "value": {"price": price, "vwap": vwap, "distance": distance},
                "reason": "above_vwap"
            }
        else:
            # Below VWAP - bearish
            strength = min(1.0, abs(distance) * 20)
            return {
                "indicator": "vwap",
                "direction": SignalDirection.BEARISH,
                "strength": strength,
                "value": {"price": price, "vwap": vwap, "distance": distance},
                "reason": "below_vwap"
            }
    
    def _aggregate_signals(self, components: List[Dict]) -> Tuple[SignalDirection, float, float]:
        """Aggregate component signals into overall signal"""
        bullish_score = 0.0
        bearish_score = 0.0
        total_weight = 0.0
        
        for component in components:
            indicator = component["indicator"]
            weight = self.INDICATOR_WEIGHTS.get(indicator, 0.1)
            strength = component["strength"]
            direction = component["direction"]
            
            if direction == SignalDirection.BULLISH:
                bullish_score += strength * weight
            elif direction == SignalDirection.BEARISH:
                bearish_score += strength * weight
            
            total_weight += weight
        
        # Normalize scores
        if total_weight > 0:
            bullish_score /= total_weight
            bearish_score /= total_weight
        
        # Determine direction
        if bullish_score > bearish_score and bullish_score > 0.3:
            direction = SignalDirection.BULLISH
            strength = bullish_score
        elif bearish_score > bullish_score and bearish_score > 0.3:
            direction = SignalDirection.BEARISH
            strength = bearish_score
        else:
            direction = SignalDirection.NEUTRAL
            strength = abs(bullish_score - bearish_score)
        
        # Calculate confidence based on agreement
        total_score = bullish_score + bearish_score
        agreement = max(bullish_score, bearish_score) / total_score if total_score > 0 else 0.5
        confidence = agreement * (1 - abs(bullish_score - bearish_score))
        
        return direction, min(1.0, strength), min(1.0, max(0.3, confidence))
    
    def _determine_signal_type(self, components: List[Dict]) -> SignalType:
        """Determine the type of signal"""
        # Check for trend following
        ema_cross = next((c for c in components if c["indicator"] == "ema_cross"), None)
        if ema_cross and ema_cross["strength"] > 0.5:
            return SignalType.TREND_FOLLOW
        
        # Check for mean reversion
        rsi = next((c for c in components if c["indicator"] == "rsi"), None)
        bb = next((c for c in components if c["indicator"] == "bollinger"), None)
        
        if (rsi and rsi["reason"] in ["oversold", "overbought"]) or \
           (bb and bb["reason"] in ["lower_band_touch", "upper_band_touch"]):
            return SignalType.MEAN_REVERT
        
        # Check for momentum
        macd = next((c for c in components if c["indicator"] == "macd"), None)
        if macd and macd["strength"] > 0.5:
            return SignalType.MOMENTUM
        
        return SignalType.CONFLUENCE
    
    def _create_neutral_signal(self, symbol: str, price: float, reason: str) -> TradingSignal:
        """Create a neutral signal"""
        return TradingSignal(
            symbol=symbol,
            direction=SignalDirection.NEUTRAL,
            strength=0.0,
            confidence=0.3,
            signal_type=SignalType.CONFLUENCE,
            timestamp=datetime.now(),
            price=price,
            indicators={},
            components=[],
            metadata={"reason": reason}
        )
    
    def save_signal(self, signal: TradingSignal) -> int:
        """Save signal to database"""
        query = """
        INSERT INTO signals (symbol, signal_type, direction, strength, confidence, metadata, created_at)
        VALUES (?, ?, ?, ?, ?, ?, ?)
        """
        
        result = self.db.execute(query, (
            signal.symbol,
            signal.signal_type.value,
            signal.direction.value,
            signal.strength,
            signal.confidence,
            json.dumps(signal.to_dict()),
            signal.timestamp
        ))
        
        return result.lastrowid
    
    def get_recent_signals(self, symbol: str, hours: int = 24) -> List[TradingSignal]:
        """Get recent signals for a symbol"""
        query = """
        SELECT * FROM signals 
        WHERE symbol = ? AND created_at >= datetime('now', ?)
        ORDER BY created_at DESC
        """
        
        rows = self.db.fetch_all(query, (symbol, f'-{hours} hours'))
        
        signals = []
        for row in rows:
            signals.append(TradingSignal(
                symbol=row['symbol'],
                direction=SignalDirection(row['direction']),
                strength=row['strength'],
                confidence=row['confidence'],
                signal_type=SignalType(row['signal_type']),
                timestamp=datetime.fromisoformat(row['created_at']),
                price=0,  # Would need to extract from metadata
                metadata=json.loads(row['metadata']) if row['metadata'] else {}
            ))
        
        return signals


# Convenience functions for OpenClaw integration
def generate_trading_signal(symbol: str, price: float, price_history: List[Dict] = None) -> Dict:
    """
    Generate a trading signal for a symbol.
    
    Args:
        symbol: Stock symbol
        price: Current price
        price_history: OHLCV bars (optional)
        
    Returns:
        Dict with signal details
    """
    generator = SignalGenerator()
    signal = generator.generate_signal(symbol, price, price_history)
    return signal.to_dict()


def batch_generate_signals(symbols: List[str], prices: Dict[str, float], 
                          histories: Dict[str, List[Dict]] = None) -> Dict[str, Dict]:
    """
    Generate signals for multiple symbols.
    
    Args:
        symbols: List of stock symbols
        prices: Dict mapping symbol to current price
        histories: Dict mapping symbol to price history (optional)
        
    Returns:
        Dict mapping symbol to signal
    """
    generator = SignalGenerator()
    results = {}
    
    for symbol in symbols:
        price = prices.get(symbol, 0)
        history = histories.get(symbol) if histories else None
        
        signal = generator.generate_signal(symbol, price, history)
        results[symbol] = signal.to_dict()
    
    return results


if __name__ == "__main__":
    # Test the signal generator
    print("Testing Signal Generator...")
    
    generator = SignalGenerator()
    
    # Create mock price history
    import random
    base_price = 150
    mock_history = []
    for i in range(100):
        mock_history.append({
            "open": base_price + random.uniform(-2, 2),
            "high": base_price + random.uniform(2, 5),
            "low": base_price + random.uniform(-5, -2),
            "close": base_price + random.uniform(-2, 2),
            "volume": random.randint(500000, 2000000)
        })
        base_price += random.uniform(-0.5, 0.5)
    
    signal = generator.generate_signal("AAPL", base_price, mock_history)
    print(f"Signal: {json.dumps(signal.to_dict(), indent=2)}")