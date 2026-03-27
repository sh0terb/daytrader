"""
Confluence Factor Analyzer Module
Task: QNT-006 - Analyze confluence of multiple signals

Analyzes:
- Signal confluence across timeframes
- Multi-indicator agreement
- Signal strength weighting
- Confluence scoring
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
from signals.signal_generator import SignalDirection, SignalType


class ConfluenceLevel(Enum):
    """Confluence strength levels"""
    NONE = "none"
    WEAK = "weak"
    MODERATE = "moderate"
    STRONG = "strong"
    VERY_STRONG = "very_strong"


class TimeFrame(Enum):
    """Timeframes for confluence analysis"""
    TICK = "1tick"
    MINUTE_1 = "1m"
    MINUTE_5 = "5m"
    MINUTE_15 = "15m"
    HOUR_1 = "1h"
    HOUR_4 = "4h"
    DAY_1 = "1d"
    WEEK_1 = "1w"


@dataclass
class ConfluenceFactor:
    """A single confluence factor"""
    name: str
    category: str
    direction: SignalDirection
    strength: float
    weight: float
    timeframe: TimeFrame
    details: Dict = field(default_factory=dict)
    
    def to_dict(self) -> Dict:
        return {
            "name": self.name,
            "category": self.category,
            "direction": self.direction.value,
            "strength": self.strength,
            "weight": self.weight,
            "timeframe": self.timeframe.value,
            "details": self.details
        }


@dataclass
class ConfluenceResult:
    """Result of confluence analysis"""
    symbol: str
    overall_direction: SignalDirection
    confluence_score: float
    confluence_level: ConfluenceLevel
    factors: List[ConfluenceFactor]
    bullish_score: float
    bearish_score: float
    neutral_score: float
    timeframe_alignment: Dict[str, float]
    category_alignment: Dict[str, float]
    confidence: float
    timestamp: datetime
    metadata: Dict = field(default_factory=dict)
    
    @property
    def is_high_confluence(self) -> bool:
        return self.confluence_score >= 0.7
    
    @property
    def directional_strength(self) -> float:
        """How strong the directional bias is"""
        return abs(self.bullish_score - self.bearish_score)
    
    def to_dict(self) -> Dict:
        return {
            "symbol": self.symbol,
            "overall_direction": self.overall_direction.value,
            "confluence_score": self.confluence_score,
            "confluence_level": self.confluence_level.value,
            "factors": [f.to_dict() for f in self.factors],
            "bullish_score": self.bullish_score,
            "bearish_score": self.bearish_score,
            "neutral_score": self.neutral_score,
            "directional_strength": self.directional_strength,
            "timeframe_alignment": self.timeframe_alignment,
            "category_alignment": self.category_alignment,
            "confidence": self.confidence,
            "is_high_confluence": self.is_high_confluence,
            "timestamp": self.timestamp.isoformat(),
            "metadata": self.metadata
        }


class ConfluenceAnalyzer:
    """Analyzes confluence of multiple signals"""
    
    # Factor weights by category
    CATEGORY_WEIGHTS = {
        "technical": 1.0,
        "sentiment": 0.8,
        "options": 0.9,
        "momentum": 0.85,
        "volume": 0.75,
        "pattern": 0.7,
        "fundamental": 0.6
    }
    
    # Individual factor weights
    FACTOR_WEIGHTS = {
        # Technical factors
        "rsi_oversold": 0.8,
        "rsi_overbought": 0.8,
        "macd_cross": 0.7,
        "ema_alignment": 0.75,
        "vwap_position": 0.65,
        "bollinger_squeeze": 0.6,
        "support_test": 0.7,
        "resistance_break": 0.75,
        
        # Momentum factors
        "momentum_positive": 0.7,
        "trend_strength": 0.75,
        
        # Volume factors
        "volume_spike": 0.65,
        "volume_confirmation": 0.7,
        
        # Sentiment factors
        "news_sentiment": 0.6,
        "analyst_rating": 0.5,
        "social_sentiment": 0.4,
        
        # Options factors
        "put_call_ratio": 0.7,
        "unusual_activity": 0.75,
        "max_pain": 0.55,
        
        # Pattern factors
        "chart_pattern": 0.65,
        "candlestick_pattern": 0.6
    }
    
    # Timeframe weights (higher timeframes more important)
    TIMEFRAME_WEIGHTS = {
        TimeFrame.WEEK_1: 1.0,
        TimeFrame.DAY_1: 0.9,
        TimeFrame.HOUR_4: 0.8,
        TimeFrame.HOUR_1: 0.7,
        TimeFrame.MINUTE_15: 0.6,
        TimeFrame.MINUTE_5: 0.5,
        TimeFrame.MINUTE_1: 0.4,
        TimeFrame.TICK: 0.3
    }
    
    def __init__(self, db_path: str = None):
        """Initialize confluence analyzer"""
        self.db = DatabaseManager(db_path) if db_path else DatabaseManager()
        self._factor_cache: Dict[str, List[ConfluenceFactor]] = {}
    
    def add_factor(self, symbol: str, factor: ConfluenceFactor) -> None:
        """Add a confluence factor for analysis"""
        if symbol not in self._factor_cache:
            self._factor_cache[symbol] = []
        self._factor_cache[symbol].append(factor)
    
    def clear_factors(self, symbol: str = None) -> None:
        """Clear cached factors"""
        if symbol:
            self._factor_cache[symbol] = []
        else:
            self._factor_cache.clear()
    
    def analyze(self, symbol: str, factors: List[ConfluenceFactor] = None) -> ConfluenceResult:
        """
        Analyze confluence of all factors for a symbol.
        
        Args:
            symbol: Stock symbol
            factors: List of confluence factors (uses cache if None)
            
        Returns:
            ConfluenceResult with comprehensive analysis
        """
        if factors is None:
            factors = self._factor_cache.get(symbol, [])
        
        if not factors:
            return self._empty_result(symbol)
        
        # Calculate scores by direction
        bullish_score, bearish_score, neutral_score = self._calculate_directional_scores(factors)
        
        # Calculate timeframe alignment
        timeframe_alignment = self._calculate_timeframe_alignment(factors)
        
        # Calculate category alignment
        category_alignment = self._calculate_category_alignment(factors)
        
        # Determine overall direction
        overall_direction = self._determine_direction(bullish_score, bearish_score, neutral_score)
        
        # Calculate confluence score
        confluence_score = self._calculate_confluence_score(
            bullish_score, bearish_score, neutral_score, 
            timeframe_alignment, category_alignment
        )
        
        # Determine confluence level
        confluence_level = self._determine_confluence_level(confluence_score)
        
        # Calculate confidence
        confidence = self._calculate_confidence(factors, confluence_score)
        
        return ConfluenceResult(
            symbol=symbol,
            overall_direction=overall_direction,
            confluence_score=confluence_score,
            confluence_level=confluence_level,
            factors=factors,
            bullish_score=bullish_score,
            bearish_score=bearish_score,
            neutral_score=neutral_score,
            timeframe_alignment=timeframe_alignment,
            category_alignment=category_alignment,
            confidence=confidence,
            timestamp=datetime.now()
        )
    
    def _calculate_directional_scores(self, factors: List[ConfluenceFactor]) -> Tuple[float, float, float]:
        """Calculate weighted scores for each direction"""
        bullish_weighted = 0.0
        bearish_weighted = 0.0
        neutral_weighted = 0.0
        total_weight = 0.0
        
        for factor in factors:
            # Get factor weight
            factor_weight = self.FACTOR_WEIGHTS.get(factor.name, 0.5)
            category_weight = self.CATEGORY_WEIGHTS.get(factor.category, 1.0)
            timeframe_weight = self.TIMEFRAME_WEIGHTS.get(factor.timeframe, 0.5)
            
            # Combined weight
            weight = factor_weight * category_weight * timeframe_weight * factor.weight
            
            # Add to directional score
            if factor.direction == SignalDirection.BULLISH:
                bullish_weighted += factor.strength * weight
            elif factor.direction == SignalDirection.BEARISH:
                bearish_weighted += factor.strength * weight
            else:
                neutral_weighted += factor.strength * weight
            
            total_weight += weight
        
        # Normalize
        if total_weight > 0:
            bullish_score = bullish_weighted / total_weight
            bearish_score = bearish_weighted / total_weight
            neutral_score = neutral_weighted / total_weight
        else:
            bullish_score = bearish_score = neutral_score = 0.33
        
        return bullish_score, bearish_score, neutral_score
    
    def _calculate_timeframe_alignment(self, factors: List[ConfluenceFactor]) -> Dict[str, float]:
        """Calculate how aligned signals are across timeframes"""
        timeframe_directions: Dict[TimeFrame, Dict[SignalDirection, float]] = {}
        
        for tf in TimeFrame:
            timeframe_directions[tf] = {SignalDirection.BULLISH: 0.0, 
                                       SignalDirection.BEARISH: 0.0,
                                       SignalDirection.NEUTRAL: 0.0}
        
        for factor in factors:
            if factor.timeframe in timeframe_directions:
                timeframe_directions[factor.timeframe][factor.direction] += factor.strength
        
        # Calculate alignment per timeframe
        alignment = {}
        for tf, directions in timeframe_directions.items():
            total = sum(directions.values())
            if total > 0:
                # Directional alignment: how much does one direction dominate
                max_direction = max(directions.values())
                alignment[tf.value] = max_direction / total
            else:
                alignment[tf.value] = 0.0
        
        return alignment
    
    def _calculate_category_alignment(self, factors: List[ConfluenceFactor]) -> Dict[str, float]:
        """Calculate how aligned signals are across categories"""
        category_directions: Dict[str, Dict[SignalDirection, float]] = {}
        
        for factor in factors:
            if factor.category not in category_directions:
                category_directions[factor.category] = {SignalDirection.BULLISH: 0.0,
                                                         SignalDirection.BEARISH: 0.0,
                                                         SignalDirection.NEUTRAL: 0.0}
            category_directions[factor.category][factor.direction] += factor.strength
        
        # Calculate alignment per category
        alignment = {}
        for category, directions in category_directions.items():
            total = sum(directions.values())
            if total > 0:
                max_direction = max(directions.values())
                alignment[category] = max_direction / total
            else:
                alignment[category] = 0.0
        
        return alignment
    
    def _determine_direction(self, bullish: float, bearish: float, 
                           neutral: float) -> SignalDirection:
        """Determine overall direction from scores"""
        if bullish > bearish and bullish > neutral:
            return SignalDirection.BULLISH
        elif bearish > bullish and bearish > neutral:
            return SignalDirection.BEARISH
        else:
            return SignalDirection.NEUTRAL
    
    def _calculate_confluence_score(self, bullish: float, bearish: float, neutral: float,
                                   timeframe_alignment: Dict, category_alignment: Dict) -> float:
        """Calculate overall confluence score"""
        # Directional strength
        directional_strength = abs(bullish - bearish)
        
        # Timeframe agreement (how many timeframes agree)
        tf_values = list(timeframe_alignment.values())
        tf_agreement = statistics.mean(tf_values) if tf_values else 0
        
        # Category agreement
        cat_values = list(category_alignment.values())
        cat_agreement = statistics.mean(cat_values) if cat_values else 0
        
        # Combined score
        # High confluence = strong direction + agreement across timeframes + agreement across categories
        confluence = (
            directional_strength * 0.4 +
            tf_agreement * 0.3 +
            cat_agreement * 0.3
        )
        
        return min(1.0, confluence)
    
    def _determine_confluence_level(self, score: float) -> ConfluenceLevel:
        """Determine confluence level from score"""
        if score >= 0.85:
            return ConfluenceLevel.VERY_STRONG
        elif score >= 0.7:
            return ConfluenceLevel.STRONG
        elif score >= 0.5:
            return ConfluenceLevel.MODERATE
        elif score >= 0.3:
            return ConfluenceLevel.WEAK
        else:
            return ConfluenceLevel.NONE
    
    def _calculate_confidence(self, factors: List[ConfluenceFactor], 
                             confluence_score: float) -> float:
        """Calculate confidence in the confluence result"""
        # Base confidence on number of factors
        factor_confidence = min(1.0, len(factors) / 10)  # Max at 10 factors
        
        # Adjust for confluence score
        score_confidence = confluence_score
        
        # Adjust for factor quality (average strength)
        avg_strength = statistics.mean(f.strength for f in factors) if factors else 0
        quality_confidence = avg_strength
        
        # Combined confidence
        confidence = (
            factor_confidence * 0.3 +
            score_confidence * 0.4 +
            quality_confidence * 0.3
        )
        
        return min(1.0, confidence)
    
    def _empty_result(self, symbol: str) -> ConfluenceResult:
        """Return empty result when no factors"""
        return ConfluenceResult(
            symbol=symbol,
            overall_direction=SignalDirection.NEUTRAL,
            confluence_score=0.0,
            confluence_level=ConfluenceLevel.NONE,
            factors=[],
            bullish_score=0.0,
            bearish_score=0.0,
            neutral_score=1.0,
            timeframe_alignment={},
            category_alignment={},
            confidence=0.0,
            timestamp=datetime.now()
        )
    
    def get_high_confluence_signals(self, symbol: str, 
                                    min_score: float = 0.7) -> List[ConfluenceFactor]:
        """Get factors that contribute to high confluence"""
        factors = self._factor_cache.get(symbol, [])
        
        # Filter for strong factors
        high_confluence = [
            f for f in factors 
            if f.strength >= 0.5 and f.weight >= 0.5
        ]
        
        return sorted(high_confluence, key=lambda f: f.strength * f.weight, reverse=True)
    
    def get_aligned_factors(self, symbol: str, direction: SignalDirection) -> List[ConfluenceFactor]:
        """Get all factors aligned with a direction"""
        factors = self._factor_cache.get(symbol, [])
        return [f for f in factors if f.direction == direction]
    
    def get_conflicting_factors(self, symbol: str) -> List[Tuple[ConfluenceFactor, ConfluenceFactor]]:
        """Get pairs of conflicting factors"""
        factors = self._factor_cache.get(symbol, [])
        conflicts = []
        
        bullish = [f for f in factors if f.direction == SignalDirection.BULLISH]
        bearish = [f for f in factors if f.direction == SignalDirection.BEARISH]
        
        for b in bullish:
            for br in bearish:
                # Check if they're in similar categories
                if b.category == br.category:
                    conflicts.append((b, br))
        
        return conflicts


# Convenience functions for OpenClaw integration
def analyze_confluence(symbol: str, factors: List[Dict] = None) -> Dict:
    """
    Analyze confluence of multiple factors.
    
    Args:
        symbol: Stock symbol
        factors: List of factor dictionaries
        
    Returns:
        Confluence analysis results
    """
    analyzer = ConfluenceAnalyzer()
    
    # Convert dicts to ConfluenceFactor objects
    if factors:
        for f in factors:
            factor = ConfluenceFactor(
                name=f.get("name", "unknown"),
                category=f.get("category", "technical"),
                direction=SignalDirection(f.get("direction", "neutral")),
                strength=f.get("strength", 0.5),
                weight=f.get("weight", 1.0),
                timeframe=TimeFrame(f.get("timeframe", "1d")),
                details=f.get("details", {})
            )
            analyzer.add_factor(symbol, factor)
    
    result = analyzer.analyze(symbol)
    return result.to_dict()


def get_confluence_score(symbol: str, factors: List[Dict] = None) -> float:
    """
    Get confluence score for a symbol.
    
    Args:
        symbol: Stock symbol
        factors: List of factor dictionaries
        
    Returns:
        Confluence score (0-1)
    """
    result = analyze_confluence(symbol, factors)
    return result["confluence_score"]


def check_high_confluence(symbol: str, min_score: float = 0.7, 
                         factors: List[Dict] = None) -> Dict:
    """
    Check if symbol has high confluence.
    
    Args:
        symbol: Stock symbol
        min_score: Minimum confluence score
        factors: List of factor dictionaries
        
    Returns:
        Dict with is_high_confluence, score, and direction
    """
    result = analyze_confluence(symbol, factors)
    
    return {
        "symbol": symbol,
        "is_high_confluence": result["confluence_score"] >= min_score,
        "confluence_score": result["confluence_score"],
        "confluence_level": result["confluence_level"],
        "direction": result["overall_direction"],
        "confidence": result["confidence"]
    }


if __name__ == "__main__":
    # Test the confluence analyzer
    print("Testing Confluence Analyzer...")
    
    analyzer = ConfluenceAnalyzer()
    
    # Add various factors
    factors = [
        ConfluenceFactor(
            name="rsi_oversold",
            category="technical",
            direction=SignalDirection.BULLISH,
            strength=0.8,
            weight=1.0,
            timeframe=TimeFrame.HOUR_1
        ),
        ConfluenceFactor(
            name="macd_cross",
            category="technical",
            direction=SignalDirection.BULLISH,
            strength=0.7,
            weight=1.0,
            timeframe=TimeFrame.HOUR_1
        ),
        ConfluenceFactor(
            name="ema_alignment",
            category="technical",
            direction=SignalDirection.BULLISH,
            strength=0.75,
            weight=1.0,
            timeframe=TimeFrame.DAY_1
        ),
        ConfluenceFactor(
            name="volume_spike",
            category="volume",
            direction=SignalDirection.BULLISH,
            strength=0.65,
            weight=0.8,
            timeframe=TimeFrame.MINUTE_5
        ),
        ConfluenceFactor(
            name="put_call_ratio",
            category="options",
            direction=SignalDirection.BULLISH,
            strength=0.7,
            weight=0.9,
            timeframe=TimeFrame.DAY_1
        ),
        ConfluenceFactor(
            name="support_test",
            category="technical",
            direction=SignalDirection.BULLISH,
            strength=0.7,
            weight=0.8,
            timeframe=TimeFrame.HOUR_4
        )
    ]
    
    result = analyzer.analyze("AAPL", factors)
    print(f"Confluence Result: {json.dumps(result.to_dict(), indent=2)}")