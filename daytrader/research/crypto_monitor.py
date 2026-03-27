"""
Crypto Market Monitor Module
Task: RES-007 - Monitor cryptocurrency markets for signals

Tracks:
- Major crypto prices (BTC, ETH, SOL, etc.)
- Crypto-specific indicators
- DeFi protocol activity
- On-chain metrics
- Correlation with equity markets
"""

import os
import json
import asyncio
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


class CryptoExchange(Enum):
    """Supported crypto exchanges"""
    COINBASE = "coinbase"
    BINANCE = "binance"
    KRAKEN = "kraken"
    KUCOIN = "kucoin"


class CryptoAlertType(Enum):
    """Types of crypto alerts"""
    PRICE_BREAKOUT = "price_breakout"
    VOLUME_SPIKE = "volume_spike"
    VOLATILITY_SPIKE = "volatility_spike"
    CORRELATION_SHIFT = "correlation_shift"
    DEFI_ANOMALY = "defi_anomaly"
    WHALE_MOVEMENT = "whale_movement"


@dataclass
class CryptoMarketData:
    """Real-time crypto market data"""
    symbol: str
    price: float
    volume_24h: float
    market_cap: float
    price_change_24h: float
    price_change_7d: float
    high_24h: float
    low_24h: float
    timestamp: datetime
    
    # Technical indicators
    rsi: Optional[float] = None
    macd: Optional[float] = None
    ema_20: Optional[float] = None
    ema_50: Optional[float] = None
    
    # On-chain metrics
    active_addresses: Optional[int] = None
    transaction_volume: Optional[float] = None
    whale_activity: Optional[float] = None
    
    def to_dict(self) -> Dict:
        return {
            "symbol": self.symbol,
            "price": self.price,
            "volume_24h": self.volume_24h,
            "market_cap": self.market_cap,
            "price_change_24h": self.price_change_24h,
            "price_change_7d": self.price_change_7d,
            "high_24h": self.high_24h,
            "low_24h": self.low_24h,
            "timestamp": self.timestamp.isoformat(),
            "rsi": self.rsi,
            "macd": self.macd,
            "ema_20": self.ema_20,
            "ema_50": self.ema_50,
            "active_addresses": self.active_addresses,
            "transaction_volume": self.transaction_volume,
            "whale_activity": self.whale_activity
        }


@dataclass
class CryptoSignal:
    """Signal generated from crypto market analysis"""
    symbol: str
    signal_type: CryptoAlertType
    direction: str  # "bullish", "bearish", "neutral"
    strength: float  # 0.0 to 1.0
    confidence: float  # 0.0 to 1.0
    timestamp: datetime
    price: float
    details: Dict = field(default_factory=dict)
    
    def to_dict(self) -> Dict:
        return {
            "symbol": self.symbol,
            "signal_type": self.signal_type.value,
            "direction": self.direction,
            "strength": self.strength,
            "confidence": self.confidence,
            "timestamp": self.timestamp.isoformat(),
            "price": self.price,
            "details": self.details
        }


class CryptoMonitor:
    """Monitors cryptocurrency markets for trading signals"""
    
    # Major cryptocurrencies to track
    MAJOR_CRYPTOS = ["BTC", "ETH", "SOL", "AVAX", "MATIC", "LINK", "UNI", "AAVE"]
    
    # Correlation pairs (crypto vs equity)
    CORRELATION_PAIRS = {
        "BTC": ["SPY", "QQQ"],
        "ETH": ["QQQ", "SPY"],
        "SOL": ["QQQ"],
    }
    
    # Thresholds for alerts
    PRICE_BREAKOUT_THRESHOLD = 0.05  # 5% move
    VOLUME_SPIKE_THRESHOLD = 2.0  # 2x average volume
    VOLATILITY_SPIKE_THRESHOLD = 3.0  # 3x average range
    
    def __init__(self, db_path: str = None):
        """Initialize crypto monitor"""
        self.db = DatabaseManager(db_path) if db_path else DatabaseManager()
        self._price_cache: Dict[str, List[Dict]] = {}
        self._signal_history: Dict[str, List[CryptoSignal]] = {}
    
    async def fetch_price_data(self, symbol: str, exchange: CryptoExchange = CryptoExchange.COINBASE) -> CryptoMarketData:
        """
        Fetch current price data for a cryptocurrency.
        
        In production, this would call exchange APIs. For now, returns placeholder.
        """
        # Placeholder - in production would call:
        # - Coinbase API
        # - Binance API
        # - Coingecko API
        
        # Return placeholder data
        return CryptoMarketData(
            symbol=symbol,
            price=0.0,  # Would be fetched from API
            volume_24h=0.0,
            market_cap=0.0,
            price_change_24h=0.0,
            price_change_7d=0.0,
            high_24h=0.0,
            low_24h=0.0,
            timestamp=datetime.now()
        )
    
    def calculate_indicators(self, data: CryptoMarketData, price_history: List[Dict]) -> CryptoMarketData:
        """Calculate technical indicators for crypto"""
        if not price_history or len(price_history) < 50:
            return data
        
        prices = [p["price"] for p in price_history[-50:]]
        
        # RSI
        data.rsi = TechnicalIndicators.calculate_rsi(prices, period=14)
        
        # MACD
        macd_result = TechnicalIndicators.calculate_macd(prices)
        data.macd = macd_result.get("macd", None)
        
        # EMAs
        data.ema_20 = TechnicalIndicators.calculate_ema(prices, period=20)
        data.ema_50 = TechnicalIndicators.calculate_ema(prices, period=50)
        
        return data
    
    def detect_price_breakout(self, symbol: str, data: CryptoMarketData) -> Optional[CryptoSignal]:
        """Detect significant price movements"""
        if abs(data.price_change_24h) >= self.PRICE_BREAKOUT_THRESHOLD:
            direction = "bullish" if data.price_change_24h > 0 else "bearish"
            strength = min(1.0, abs(data.price_change_24h) / 0.1)  # Scale to 10%
            
            return CryptoSignal(
                symbol=symbol,
                signal_type=CryptoAlertType.PRICE_BREAKOUT,
                direction=direction,
                strength=strength,
                confidence=0.7,
                timestamp=datetime.now(),
                price=data.price,
                details={
                    "price_change_24h": data.price_change_24h,
                    "high_24h": data.high_24h,
                    "low_24h": data.low_24h
                }
            )
        return None
    
    def detect_volume_spike(self, symbol: str, data: CryptoMarketData, avg_volume: float) -> Optional[CryptoSignal]:
        """Detect unusual volume"""
        if avg_volume > 0 and data.volume_24h >= avg_volume * self.VOLUME_SPIKE_THRESHOLD:
            strength = min(1.0, data.volume_24h / (avg_volume * 5))  # Scale to 5x
            
            # Direction based on price movement
            direction = "bullish" if data.price_change_24h > 0.02 else "bearish" if data.price_change_24h < -0.02 else "neutral"
            
            return CryptoSignal(
                symbol=symbol,
                signal_type=CryptoAlertType.VOLUME_SPIKE,
                direction=direction,
                strength=strength,
                confidence=0.75,
                timestamp=datetime.now(),
                price=data.price,
                details={
                    "volume_24h": data.volume_24h,
                    "avg_volume": avg_volume,
                    "volume_ratio": data.volume_24h / avg_volume if avg_volume > 0 else 0
                }
            )
        return None
    
    def detect_volatility_spike(self, symbol: str, price_history: List[Dict]) -> Optional[CryptoSignal]:
        """Detect unusual volatility"""
        if len(price_history) < 20:
            return None
        
        # Calculate recent range
        recent_highs = [p["high"] for p in price_history[-20:]]
        recent_lows = [p["low"] for p in price_history[-20:]]
        current_price = price_history[-1]["price"]
        
        current_range = (max(recent_highs) - min(recent_lows)) / current_price
        avg_range = sum((p["high"] - p["low"]) / p["price"] for p in price_history[-20:]) / 20
        
        if current_range >= avg_range * self.VOLATILITY_SPIKE_THRESHOLD:
            return CryptoSignal(
                symbol=symbol,
                signal_type=CryptoAlertType.VOLATILITY_SPIKE,
                direction="neutral",  # Volatility is direction-neutral
                strength=min(1.0, current_range / (avg_range * 5)),
                confidence=0.8,
                timestamp=datetime.now(),
                price=current_price,
                details={
                    "current_range": current_range,
                    "avg_range": avg_range,
                    "range_ratio": current_range / avg_range if avg_range > 0 else 0
                }
            )
        return None
    
    def check_correlation_shift(self, symbol: str, crypto_prices: List[float], equity_prices: List[float]) -> Optional[CryptoSignal]:
        """
        Check for significant correlation shifts between crypto and equity.
        
        A correlation shift can indicate market regime changes.
        """
        if len(crypto_prices) < 30 or len(equity_prices) < 30:
            return None
        
        # Calculate rolling correlation
        def correlation(x: List[float], y: List[float]) -> float:
            n = len(x)
            if n != len(y) or n < 2:
                return 0.0
            mean_x = sum(x) / n
            mean_y = sum(y) / n
            numerator = sum((x[i] - mean_x) * (y[i] - mean_y) for i in range(n))
            denom_x = sum((x[i] - mean_x) ** 2 for i in range(n)) ** 0.5
            denom_y = sum((y[i] - mean_y) ** 2 for i in range(n)) ** 0.5
            if denom_x == 0 or denom_y == 0:
                return 0.0
            return numerator / (denom_x * denom_y)
        
        # Recent correlation (last 10 days)
        recent_corr = correlation(
            [crypto_prices[i] for i in range(-10, 0)],
            [equity_prices[i] for i in range(-10, 0)]
        )
        
        # Historical correlation (previous 20 days)
        historical_corr = correlation(
            [crypto_prices[i] for i in range(-30, -10)],
            [equity_prices[i] for i in range(-30, -10)]
        )
        
        # Detect significant shift
        corr_change = abs(recent_corr - historical_corr)
        if corr_change >= 0.3:  # 30% correlation shift
            direction = "bullish" if recent_corr > historical_corr else "bearish"
            
            return CryptoSignal(
                symbol=symbol,
                signal_type=CryptoAlertType.CORRELATION_SHIFT,
                direction=direction,
                strength=min(1.0, corr_change),
                confidence=0.6,
                timestamp=datetime.now(),
                price=crypto_prices[-1],
                details={
                    "recent_correlation": recent_corr,
                    "historical_correlation": historical_corr,
                    "correlation_change": corr_change
                }
            )
        return None
    
    def analyze_defi_activity(self, symbol: str) -> Optional[CryptoSignal]:
        """
        Analyze DeFi protocol activity for signals.
        
        Checks TVL changes, protocol activity, yield rates.
        """
        # Placeholder - in production would:
        # - Query DeFi Llama API
        # - Check TVL changes
        # - Monitor yield rates
        # - Track protocol activity
        
        return None
    
    def detect_whale_movement(self, symbol: str, data: CryptoMarketData) -> Optional[CryptoSignal]:
        """
        Detect large wallet movements.
        
        Uses on-chain metrics to identify whale activity.
        """
        if data.whale_activity and data.whale_activity > 0.5:  # Threshold
            direction = "bearish" if data.whale_activity > 0.7 else "bullish"
            
            return CryptoSignal(
                symbol=symbol,
                signal_type=CryptoAlertType.WHALE_MOVEMENT,
                direction=direction,
                strength=min(1.0, data.whale_activity),
                confidence=0.65,
                timestamp=datetime.now(),
                price=data.price,
                details={
                    "whale_activity": data.whale_activity,
                    "active_addresses": data.active_addresses,
                    "transaction_volume": data.transaction_volume
                }
            )
        return None
    
    def scan_all_cryptos(self) -> Dict[str, List[CryptoSignal]]:
        """
        Scan all monitored cryptocurrencies for signals.
        
        Returns:
            Dict mapping symbol to list of signals
        """
        all_signals: Dict[str, List[CryptoSignal]] = {}
        
        for symbol in self.MAJOR_CRYPTOS:
            signals = []
            
            # In production, would fetch real data
            # data = await self.fetch_price_data(symbol)
            # For now, placeholder
            
            # Detect various signals
            # signals.extend(self._detect_all_signals(symbol, data))
            
            all_signals[symbol] = signals
        
        return all_signals
    
    def get_crypto_briefing(self) -> Dict:
        """
        Generate a crypto market briefing for the morning report.
        
        Returns:
            Dict with market summary, notable movements, and signals
        """
        # In production, this would aggregate real data
        # For now, return structured placeholder
        
        briefing = {
            "timestamp": datetime.now().isoformat(),
            "market_summary": {
                "total_market_cap": 0,
                "btc_dominance": 0,
                "eth_dominance": 0,
                "defi_tvl": 0,
                "market_sentiment": "neutral"
            },
            "top_movers": {
                "gainers": [],  # Top 5 gainers
                "losers": [],   # Top 5 losers
                "volume_leaders": []  # Top 5 by volume
            },
            "signals": {
                "btc": [],
                "eth": [],
                "others": []
            },
            "correlation_alerts": [],
            "whale_activity": [],
            "defi_highlights": []
        }
        
        return briefing
    
    def check_crypto_equity_correlation(self) -> Dict:
        """
        Check if crypto markets are leading or lagging equity markets.
        
        Returns:
            Dict with correlation metrics and regime detection
        """
        # In production, would calculate real correlations
        # between BTC/ETH and SPY/QQQ
        
        return {
            "btc_spy_correlation": 0.0,
            "eth_qqq_correlation": 0.0,
            "regime": "risk_on",  # or "risk_off", "neutral"
            "lead_lag": "crypto_leading"  # or "crypto_lagging", "synchronized"
        }
    
    def save_signal(self, signal: CryptoSignal) -> None:
        """Save signal to database"""
        query = """
        INSERT INTO signals (symbol, signal_type, direction, strength, confidence, metadata, created_at)
        VALUES (?, ?, ?, ?, ?, ?, ?)
        """
        
        self.db.execute(query, (
            signal.symbol,
            signal.signal_type.value,
            signal.direction,
            signal.strength,
            signal.confidence,
            json.dumps(signal.to_dict()),
            signal.timestamp
        ))


# OpenClaw tool definitions
def get_crypto_prices(symbols: List[str] = None) -> Dict:
    """
    Get current prices for specified cryptocurrencies.
    
    Args:
        symbols: List of crypto symbols (default: BTC, ETH, SOL)
        
    Returns:
        Dict with current prices and market data
    """
    monitor = CryptoMonitor()
    symbols = symbols or ["BTC", "ETH", "SOL"]
    
    # In production, would fetch real prices
    return {
        "timestamp": datetime.now().isoformat(),
        "prices": {s: 0.0 for s in symbols},
        "status": "placeholder"
    }


def scan_crypto_signals() -> Dict:
    """
    Scan crypto markets for trading signals.
    
    Returns:
        Dict with all detected signals
    """
    monitor = CryptoMonitor()
    signals = monitor.scan_all_cryptos()
    
    return {
        "timestamp": datetime.now().isoformat(),
        "signals": {k: [s.to_dict() for s in v] for k, v in signals.items()},
        "total_signals": sum(len(v) for v in signals.values())
    }


def get_crypto_correlation_report() -> Dict:
    """
    Get correlation report between crypto and equity markets.
    
    Returns:
        Dict with correlation metrics and regime analysis
    """
    monitor = CryptoMonitor()
    return monitor.check_crypto_equity_correlation()


if __name__ == "__main__":
    # Test the crypto monitor
    print("Testing Crypto Monitor...")
    
    monitor = CryptoMonitor()
    
    # Test briefing generation
    briefing = monitor.get_crypto_briefing()
    print(f"Crypto Briefing: {json.dumps(briefing, indent=2)}")
    
    # Test correlation check
    correlation = monitor.check_crypto_equity_correlation()
    print(f"Correlation Report: {json.dumps(correlation, indent=2)}")
    
    print("\nCrypto Monitor module loaded successfully.")