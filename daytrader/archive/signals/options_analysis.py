"""
Options Chain Analysis Module
Task: QNT-004 - Analyze options chain for trading signals

Analyzes:
- Implied volatility
- Put/call ratios
- Unusual options activity
- Gamma exposure
- Max pain levels
- Strike concentration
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


class OptionType(Enum):
    """Option type"""
    CALL = "call"
    PUT = "put"


class ActivityType(Enum):
    """Types of unusual activity"""
    VOLUME_SPIKE = "volume_spike"
    LARGE_TRADE = "large_trade"
    IV_CHANGE = "iv_change"
    STRIKE_CONCENTRATION = "strike_concentration"
    EXPIRATION_SWEEP = "expiration_sweep"


@dataclass
class OptionsData:
    """Options chain data"""
    symbol: str
    strike: float
    expiration: datetime
    option_type: OptionType
    bid: float
    ask: float
    last: float
    volume: int
    open_interest: int
    implied_volatility: float
    delta: float
    gamma: float
    theta: float
    vega: float
    itm_probability: float
    
    def to_dict(self) -> Dict:
        return {
            "symbol": self.symbol,
            "strike": self.strike,
            "expiration": self.expiration.isoformat(),
            "option_type": self.option_type.value,
            "bid": self.bid,
            "ask": self.ask,
            "last": self.last,
            "volume": self.volume,
            "open_interest": self.open_interest,
            "implied_volatility": self.implied_volatility,
            "delta": self.delta,
            "gamma": self.gamma,
            "theta": self.theta,
            "vega": self.vega,
            "itm_probability": self.itm_probability
        }


@dataclass
class OptionsSignal:
    """Signal generated from options analysis"""
    symbol: str
    signal_type: ActivityType
    direction: str  # "bullish", "bearish", "neutral"
    strength: float
    confidence: float
    timestamp: datetime
    details: Dict = field(default_factory=dict)
    
    def to_dict(self) -> Dict:
        return {
            "symbol": self.symbol,
            "signal_type": self.signal_type.value,
            "direction": self.direction,
            "strength": self.strength,
            "confidence": self.confidence,
            "timestamp": self.timestamp.isoformat(),
            "details": self.details
        }


@dataclass
class OptionsAnalysis:
    """Complete options analysis result"""
    symbol: str
    current_price: float
    put_call_ratio: float
    implied_volatility: float
    iv_percentile: float
    max_pain: float
    gamma_exposure: float
    unusual_activity: List[OptionsSignal]
    strike_concentration: Dict
    expiration_concentration: Dict
    sentiment: str  # "bullish", "bearish", "neutral"
    timestamp: datetime
    
    def to_dict(self) -> Dict:
        return {
            "symbol": self.symbol,
            "current_price": self.current_price,
            "put_call_ratio": self.put_call_ratio,
            "implied_volatility": self.implied_volatility,
            "iv_percentile": self.iv_percentile,
            "max_pain": self.max_pain,
            "gamma_exposure": self.gamma_exposure,
            "unusual_activity": [a.to_dict() for a in self.unusual_activity],
            "strike_concentration": self.strike_concentration,
            "expiration_concentration": self.expiration_concentration,
            "sentiment": self.sentiment,
            "timestamp": self.timestamp.isoformat()
        }


class OptionsAnalyzer:
    """Analyzes options chain for trading signals"""
    
    # Thresholds for unusual activity
    VOLUME_SPIKE_THRESHOLD = 3.0  # 3x average volume
    LARGE_TRADE_THRESHOLD = 100  # Contracts
    IV_CHANGE_THRESHOLD = 0.20  # 20% IV change
    
    # Put/call ratio thresholds
    PCR_BULLISH_THRESHOLD = 0.7
    PCR_BEARISH_THRESHOLD = 1.3
    
    # IV percentile thresholds
    IV_LOW_PERCENTILE = 25
    IV_HIGH_PERCENTILE = 75
    
    def __init__(self, db_path: str = None):
        """Initialize options analyzer"""
        self.db = DatabaseManager(db_path) if db_path else DatabaseManager()
        self._options_cache: Dict[str, List[OptionsData]] = {}
    
    def load_options_chain(self, symbol: str, options_data: List[Dict]) -> None:
        """Load options chain data"""
        self._options_cache[symbol] = [
            OptionsData(
                symbol=o["symbol"],
                strike=o["strike"],
                expiration=datetime.fromisoformat(o["expiration"]) if isinstance(o["expiration"], str) else o["expiration"],
                option_type=OptionType(o["option_type"]),
                bid=o.get("bid", 0),
                ask=o.get("ask", 0),
                last=o.get("last", 0),
                volume=o.get("volume", 0),
                open_interest=o.get("open_interest", 0),
                implied_volatility=o.get("implied_volatility", 0),
                delta=o.get("delta", 0),
                gamma=o.get("gamma", 0),
                theta=o.get("theta", 0),
                vega=o.get("vega", 0),
                itm_probability=o.get("itm_probability", 0)
            )
            for o in options_data
        ]
    
    def analyze(self, symbol: str, current_price: float, 
                options_chain: List[Dict] = None) -> OptionsAnalysis:
        """
        Perform complete options analysis.
        
        Args:
            symbol: Stock symbol
            current_price: Current stock price
            options_chain: Options data (optional, uses cache if None)
            
        Returns:
            OptionsAnalysis with all metrics and signals
        """
        if options_chain:
            self.load_options_chain(symbol, options_chain)
        
        options = self._options_cache.get(symbol, [])
        
        if not options:
            return self._empty_analysis(symbol, current_price)
        
        # Calculate metrics
        pcr = self._calculate_put_call_ratio(options)
        avg_iv = self._calculate_average_iv(options)
        iv_percentile = self._calculate_iv_percentile(options)
        max_pain = self._calculate_max_pain(options, current_price)
        gamma_exp = self._calculate_gamma_exposure(options, current_price)
        
        # Detect unusual activity
        unusual_activity = self._detect_unusual_activity(options, current_price)
        
        # Analyze concentration
        strike_concentration = self._analyze_strike_concentration(options, current_price)
        exp_concentration = self._analyze_expiration_concentration(options)
        
        # Determine sentiment
        sentiment = self._determine_sentiment(pcr, avg_iv, gamma_exp, max_pain, current_price)
        
        return OptionsAnalysis(
            symbol=symbol,
            current_price=current_price,
            put_call_ratio=pcr,
            implied_volatility=avg_iv,
            iv_percentile=iv_percentile,
            max_pain=max_pain,
            gamma_exposure=gamma_exp,
            unusual_activity=unusual_activity,
            strike_concentration=strike_concentration,
            expiration_concentration=exp_concentration,
            sentiment=sentiment,
            timestamp=datetime.now()
        )
    
    def _calculate_put_call_ratio(self, options: List[OptionsData]) -> float:
        """Calculate put/call ratio"""
        put_volume = sum(o.volume for o in options if o.option_type == OptionType.PUT)
        call_volume = sum(o.volume for o in options if o.option_type == OptionType.CALL)
        
        if call_volume == 0:
            return float('inf') if put_volume > 0 else 1.0
        
        return put_volume / call_volume
    
    def _calculate_average_iv(self, options: List[OptionsData]) -> float:
        """Calculate average implied volatility"""
        ivs = [o.implied_volatility for o in options if o.implied_volatility > 0]
        
        if not ivs:
            return 0.0
        
        return statistics.mean(ivs)
    
    def _calculate_iv_percentile(self, options: List[OptionsData]) -> float:
        """Calculate IV percentile (0-100)"""
        ivs = [o.implied_volatility for o in options if o.implied_volatility > 0]
        
        if not ivs:
            return 50.0
        
        current_iv = statistics.mean(ivs)
        # In production, would compare to historical IV
        # For now, estimate based on IV distribution
        sorted_ivs = sorted(ivs)
        percentile = 0
        
        for i, iv in enumerate(sorted_ivs):
            if iv >= current_iv:
                percentile = (i / len(sorted_ivs)) * 100
                break
        
        return percentile
    
    def _calculate_max_pain(self, options: List[OptionsData], current_price: float) -> float:
        """
        Calculate max pain price.
        
        Max pain is the strike where options writers would lose least money.
        """
        # Group by strike
        strikes = set(o.strike for o in options)
        pain_by_strike: Dict[float, float] = {}
        
        for strike in strikes:
            call_oi = sum(o.open_interest for o in options 
                         if o.strike == strike and o.option_type == OptionType.CALL)
            put_oi = sum(o.open_interest for o in options 
                        if o.strike == strike and o.option_type == OptionType.PUT)
            
            # Calculate pain at each price level
            call_pain = max(0, current_price - strike) * call_oi * 100
            put_pain = max(0, strike - current_price) * put_oi * 100
            
            pain_by_strike[strike] = call_pain + put_pain
        
        # Find strike with minimum pain
        if not pain_by_strike:
            return current_price
        
        min_pain_strike = min(pain_by_strike, key=pain_by_strike.get)
        return min_pain_strike
    
    def _calculate_gamma_exposure(self, options: List[OptionsData], 
                                  current_price: float) -> float:
        """Calculate total gamma exposure"""
        total_gamma = 0.0
        
        for option in options:
            # Gamma exposure = gamma * open interest * 100 (contract multiplier)
            gamma_exp = abs(option.gamma) * option.open_interest * 100
            
            # Adjust for position relative to strike
            if option.option_type == OptionType.CALL:
                if option.strike < current_price:  # ITM call
                    total_gamma += gamma_exp
                else:  # OTM call
                    total_gamma -= gamma_exp
            else:  # Put
                if option.strike > current_price:  # ITM put
                    total_gamma += gamma_exp
                else:  # OTM put
                    total_gamma -= gamma_exp
        
        return total_gamma
    
    def _detect_unusual_activity(self, options: List[OptionsData], 
                                current_price: float) -> List[OptionsSignal]:
        """Detect unusual options activity"""
        signals = []
        
        for option in options:
            # Volume spike detection
            if option.open_interest > 0:
                vol_oi_ratio = option.volume / option.open_interest
                if vol_oi_ratio >= self.VOLUME_SPIKE_THRESHOLD:
                    direction = "bullish" if option.option_type == OptionType.CALL else "bearish"
                    signals.append(OptionsSignal(
                        symbol=option.symbol,
                        signal_type=ActivityType.VOLUME_SPIKE,
                        direction=direction,
                        strength=min(1.0, vol_oi_ratio / 5),
                        confidence=0.7,
                        timestamp=datetime.now(),
                        details={
                            "strike": option.strike,
                            "option_type": option.option_type.value,
                            "volume": option.volume,
                            "open_interest": option.open_interest,
                            "vol_oi_ratio": vol_oi_ratio
                        }
                    ))
            
            # Large trade detection
            if option.volume >= self.LARGE_TRADE_THRESHOLD:
                direction = "bullish" if option.option_type == OptionType.CALL else "bearish"
                signals.append(OptionsSignal(
                    symbol=option.symbol,
                    signal_type=ActivityType.LARGE_TRADE,
                    direction=direction,
                    strength=min(1.0, option.volume / 500),
                    confidence=0.65,
                    timestamp=datetime.now(),
                    details={
                        "strike": option.strike,
                        "option_type": option.option_type.value,
                        "volume": option.volume
                    }
                ))
            
            # IV spike detection
            if option.implied_volatility > 0:
                iv_zscore = option.implied_volatility  # Would compare to historical
                if iv_zscore > 0.5:  # IV > 50%
                    signals.append(OptionsSignal(
                        symbol=option.symbol,
                        signal_type=ActivityType.IV_CHANGE,
                        direction="neutral",
                        strength=min(1.0, iv_zscore),
                        confidence=0.6,
                        timestamp=datetime.now(),
                        details={
                            "strike": option.strike,
                            "option_type": option.option_type.value,
                            "iv": option.implied_volatility
                        }
                    ))
        
        return signals
    
    def _analyze_strike_concentration(self, options: List[OptionsData], 
                                      current_price: float) -> Dict:
        """Analyze concentration of activity at different strikes"""
        strike_oi: Dict[float, Dict] = {}
        
        for option in options:
            if option.strike not in strike_oi:
                strike_oi[option.strike] = {"calls": 0, "puts": 0, "total": 0}
            
            if option.option_type == OptionType.CALL:
                strike_oi[option.strike]["calls"] += option.open_interest
            else:
                strike_oi[option.strike]["puts"] += option.open_interest
            strike_oi[option.strike]["total"] += option.open_interest
        
        # Find strikes with highest concentration
        sorted_strikes = sorted(strike_oi.items(), key=lambda x: x[1]["total"], reverse=True)
        
        # Find nearest support/resistance
        atm_strike = min(strike_oi.keys(), key=lambda x: abs(x - current_price))
        
        call_resistance = max(
            (s for s in strike_oi if s > current_price and strike_oi[s]["calls"] > 0),
            key=lambda x: strike_oi[x]["calls"],
            default=current_price
        )
        
        put_support = max(
            (s for s in strike_oi if s < current_price and strike_oi[s]["puts"] > 0),
            key=lambda x: strike_oi[x]["puts"],
            default=current_price
        )
        
        return {
            "atm_strike": atm_strike,
            "call_resistance": call_resistance,
            "put_support": put_support,
            "top_strikes": [{"strike": s, "data": d} for s, d in sorted_strikes[:5]]
        }
    
    def _analyze_expiration_concentration(self, options: List[OptionsData]) -> Dict:
        """Analyze concentration by expiration date"""
        exp_oi: Dict[datetime, Dict] = {}
        
        for option in options:
            if option.expiration not in exp_oi:
                exp_oi[option.expiration] = {"calls": 0, "puts": 0, "total": 0}
            
            if option.option_type == OptionType.CALL:
                exp_oi[option.expiration]["calls"] += option.open_interest
            else:
                exp_oi[option.expiration]["puts"] += option.open_interest
            exp_oi[option.expiration]["total"] += option.open_interest
        
        # Find upcoming expirations with high activity
        today = datetime.now()
        near_term = sorted(
            [(exp, data) for exp, data in exp_oi.items() 
             if (exp - today).days <= 30],
            key=lambda x: x[1]["total"],
            reverse=True
        )
        
        return {
            "nearest_expiry": near_term[0][0].isoformat() if near_term else None,
            "expirations": [
                {"expiration": exp.isoformat(), "data": data}
                for exp, data in sorted(exp_oi.items())[:5]
            ]
        }
    
    def _determine_sentiment(self, pcr: float, iv: float, gamma: float, 
                            max_pain: float, current_price: float) -> str:
        """Determine overall options sentiment"""
        bullish_signals = 0
        bearish_signals = 0
        
        # Put/call ratio
        if pcr < self.PCR_BULLISH_THRESHOLD:
            bullish_signals += 1
        elif pcr > self.PCR_BEARISH_THRESHOLD:
            bearish_signals += 1
        
        # IV analysis
        if iv > 0.4:  # High IV = uncertainty
            pass  # Neutral
        elif iv < 0.2:  # Low IV = complacency
            bearish_signals += 1
        
        # Max pain
        if max_pain > current_price * 1.02:  # Max pain above price
            bullish_signals += 1
        elif max_pain < current_price * 0.98:  # Max pain below price
            bearish_signals += 1
        
        # Gamma exposure
        if gamma > 0:  # Positive gamma = dealers buying on dips
            bullish_signals += 1
        elif gamma < 0:  # Negative gamma = dealers selling on rallies
            bearish_signals += 1
        
        # Determine sentiment
        if bullish_signals > bearish_signals + 1:
            return "bullish"
        elif bearish_signals > bullish_signals + 1:
            return "bearish"
        else:
            return "neutral"
    
    def _empty_analysis(self, symbol: str, current_price: float) -> OptionsAnalysis:
        """Return empty analysis when no data available"""
        return OptionsAnalysis(
            symbol=symbol,
            current_price=current_price,
            put_call_ratio=1.0,
            implied_volatility=0.0,
            iv_percentile=50.0,
            max_pain=current_price,
            gamma_exposure=0.0,
            unusual_activity=[],
            strike_concentration={},
            expiration_concentration={},
            sentiment="neutral",
            timestamp=datetime.now()
        )
    
    def get_support_resistance(self, symbol: str, current_price: float) -> Dict:
        """Get support and resistance levels from options"""
        analysis = self.analyze(symbol, current_price)
        
        return {
            "symbol": symbol,
            "current_price": current_price,
            "support": analysis.strike_concentration.get("put_support", current_price),
            "resistance": analysis.strike_concentration.get("call_resistance", current_price),
            "max_pain": analysis.max_pain,
            "sentiment": analysis.sentiment
        }
    
    def get_options_flow(self, symbol: str) -> List[OptionsSignal]:
        """Get recent unusual options flow"""
        options = self._options_cache.get(symbol, [])
        current_price = 0  # Would need to fetch
        
        # Find price from ITM options
        for opt in options:
            if opt.delta > 0.5:  # ITM
                current_price = opt.strike / (1 - opt.delta)
                break
        
        if current_price == 0:
            return []
        
        return self._detect_unusual_activity(options, current_price)


# Convenience functions for OpenClaw integration
def analyze_options(symbol: str, current_price: float, options_chain: List[Dict] = None) -> Dict:
    """
    Analyze options chain for a symbol.
    
    Args:
        symbol: Stock symbol
        current_price: Current stock price
        options_chain: Options data (optional)
        
    Returns:
        Options analysis results
    """
    analyzer = OptionsAnalyzer()
    analysis = analyzer.analyze(symbol, current_price, options_chain)
    return analysis.to_dict()


def get_options_sentiment(symbol: str, current_price: float) -> Dict:
    """
    Get options-based sentiment for a symbol.
    
    Args:
        symbol: Stock symbol
        current_price: Current stock price
        
    Returns:
        Dict with sentiment and key metrics
    """
    analyzer = OptionsAnalyzer()
    analysis = analyzer.analyze(symbol, current_price)
    
    return {
        "symbol": symbol,
        "sentiment": analysis.sentiment,
        "put_call_ratio": analysis.put_call_ratio,
        "implied_volatility": analysis.implied_volatility,
        "max_pain": analysis.max_pain,
        "gamma_exposure": analysis.gamma_exposure
    }


def detect_unusual_options_activity(symbol: str, options_chain: List[Dict]) -> List[Dict]:
    """
    Detect unusual options activity.
    
    Args:
        symbol: Stock symbol
        options_chain: Options data
        
    Returns:
        List of unusual activity signals
    """
    analyzer = OptionsAnalyzer()
    analyzer.load_options_chain(symbol, options_chain)
    
    # Get current price from options
    current_price = 100  # Default
    for opt in options_chain:
        if opt.get("delta", 0) > 0.5:
            current_price = opt["strike"]
            break
    
    signals = analyzer._detect_unusual_activity(
        analyzer._options_cache.get(symbol, []),
        current_price
    )
    
    return [s.to_dict() for s in signals]


if __name__ == "__main__":
    # Test the options analyzer
    print("Testing Options Analyzer...")
    
    analyzer = OptionsAnalyzer()
    
    # Create mock options data
    mock_options = []
    for strike in range(140, 161, 5):
        for opt_type in ["call", "put"]:
            mock_options.append({
                "symbol": "AAPL",
                "strike": strike,
                "expiration": (datetime.now() + timedelta(days=30)).isoformat(),
                "option_type": opt_type,
                "bid": 2.5 - abs(150 - strike) * 0.1,
                "ask": 2.6 - abs(150 - strike) * 0.1,
                "last": 2.55 - abs(150 - strike) * 0.1,
                "volume": 1000 + int(500 / (1 + abs(150 - strike))),
                "open_interest": 5000 + int(2000 / (1 + abs(150 - strike))),
                "implied_volatility": 0.25 + abs(150 - strike) * 0.01,
                "delta": 0.5 + (strike - 150) * 0.05 if opt_type == "call" else 0.5 - (strike - 150) * 0.05,
                "gamma": 0.1,
                "theta": -0.02,
                "vega": 0.15,
                "itm_probability": max(0, min(1, 0.5 + (150 - strike) * 0.05)) if opt_type == "call" else max(0, min(1, 0.5 + (strike - 150) * 0.05))
            })
    
    analysis = analyzer.analyze("AAPL", 150.0, mock_options)
    print(f"Options Analysis: {json.dumps(analysis.to_dict(), indent=2)}")