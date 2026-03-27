"""
Sentiment Analysis Aggregation Module
Task: RES-005 - Aggregate sentiment from multiple sources

Combines sentiment scores from:
- News articles (Finnhub, scraped sources)
- Social media mentions
- Market indicators (VIX, put/call ratios)
- Analyst ratings
"""

import os
import sys
import json
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Tuple
from dataclasses import dataclass, field
from enum import Enum
import statistics

# Local imports
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from utils.db import DatabaseManager


class SentimentSource(Enum):
    """Sources of sentiment data"""
    NEWS = "news"
    SOCIAL = "social"
    ANALYST = "analyst"
    MARKET = "market"
    COMBINED = "combined"


class SentimentLabel(Enum):
    """Sentiment classification labels"""
    VERY_BEARISH = -2
    BEARISH = -1
    NEUTRAL = 0
    BULLISH = 1
    VERY_BULLISH = 2


@dataclass
class SentimentScore:
    """Individual sentiment score from a source"""
    source: SentimentSource
    score: float  # -1.0 to 1.0
    confidence: float  # 0.0 to 1.0
    timestamp: datetime
    symbol: Optional[str] = None
    details: Dict = field(default_factory=dict)
    
    @property
    def label(self) -> SentimentLabel:
        """Convert numeric score to label"""
        if self.score <= -0.6:
            return SentimentLabel.VERY_BEARISH
        elif self.score <= -0.2:
            return SentimentLabel.BEARISH
        elif self.score <= 0.2:
            return SentimentLabel.NEUTRAL
        elif self.score <= 0.6:
            return SentimentLabel.BULLISH
        else:
            return SentimentLabel.VERY_BULLISH
    
    def to_dict(self) -> Dict:
        """Convert to dictionary for JSON serialization"""
        return {
            "source": self.source.value,
            "score": self.score,
            "confidence": self.confidence,
            "timestamp": self.timestamp.isoformat(),
            "symbol": self.symbol,
            "label": self.label.name,
            "details": self.details
        }


@dataclass
class AggregatedSentiment:
    """Aggregated sentiment across multiple sources"""
    symbol: str
    overall_score: float
    overall_confidence: float
    label: SentimentLabel
    timestamp: datetime
    component_scores: List[SentimentScore] = field(default_factory=list)
    momentum: float = 0.0  # Change from previous period
    distribution: Dict[str, float] = field(default_factory=dict)
    
    @property
    def is_actionable(self) -> bool:
        """Check if sentiment is strong enough to act on"""
        return abs(self.overall_score) >= 0.3 and self.overall_confidence >= 0.6
    
    def to_dict(self) -> Dict:
        """Convert to dictionary for JSON serialization"""
        return {
            "symbol": self.symbol,
            "overall_score": self.overall_score,
            "overall_confidence": self.overall_confidence,
            "label": self.label.name,
            "timestamp": self.timestamp.isoformat(),
            "component_scores": [s.to_dict() for s in self.component_scores],
            "momentum": self.momentum,
            "distribution": self.distribution,
            "is_actionable": self.is_actionable
        }


class SentimentAggregator:
    """Aggregates sentiment from multiple sources with weighted scoring"""
    
    # Source weights for aggregation
    SOURCE_WEIGHTS = {
        SentimentSource.NEWS: 0.35,
        SentimentSource.ANALYST: 0.25,
        SentimentSource.MARKET: 0.25,
        SentimentSource.SOCIAL: 0.15
    }
    
    # Decay factor for older sentiment (per hour)
    TIME_DECAY = 0.95
    
    # Minimum data points for reliable aggregation
    MIN_DATA_POINTS = 3
    
    def __init__(self, db_path: str = None):
        """Initialize sentiment aggregator"""
        self.db = DatabaseManager(db_path) if db_path else DatabaseManager()
        self._sentiment_cache: Dict[str, List[SentimentScore]] = {}
    
    def add_sentiment(self, score: SentimentScore) -> None:
        """Add a sentiment score to the cache"""
        key = score.symbol or "market"
        if key not in self._sentiment_cache:
            self._sentiment_cache[key] = []
        self._sentiment_cache[key].append(score)
    
    def add_news_sentiment(self, symbol: str, articles: List[Dict]) -> SentimentScore:
        """
        Calculate sentiment from news articles.
        
        Args:
            symbol: Stock symbol
            articles: List of articles with 'title', 'summary', 'sentiment' fields
            
        Returns:
            Aggregated news sentiment score
        """
        if not articles:
            return SentimentScore(
                source=SentimentSource.NEWS,
                score=0.0,
                confidence=0.0,
                timestamp=datetime.now(),
                symbol=symbol,
                details={"reason": "no_articles"}
            )
        
        scores = []
        weights = []
        
        for article in articles:
            # Get sentiment from article (could be from Finnhub or internal analysis)
            sentiment = article.get("sentiment", 0.0)
            relevance = article.get("relevance", 1.0)  # How relevant to the symbol
            
            # Weight by relevance and recency
            published = article.get("published_time")
            if published:
                age_hours = (datetime.now() - published).total_seconds() / 3600
                recency_weight = self.TIME_DECAY ** age_hours
            else:
                recency_weight = 0.5
            
            weight = relevance * recency_weight
            scores.append(sentiment)
            weights.append(weight)
        
        # Weighted average
        if sum(weights) > 0:
            weighted_score = sum(s * w for s, w in zip(scores, weights)) / sum(weights)
            confidence = min(1.0, len(articles) / 10) * (sum(weights) / len(weights))
        else:
            weighted_score = statistics.mean(scores) if scores else 0.0
            confidence = 0.3
        
        score = SentimentScore(
            source=SentimentSource.NEWS,
            score=weighted_score,
            confidence=confidence,
            timestamp=datetime.now(),
            symbol=symbol,
            details={
                "article_count": len(articles),
                "avg_sentiment": statistics.mean(scores) if scores else 0.0,
                "weighted_sentiment": weighted_score
            }
        )
        
        self.add_sentiment(score)
        return score
    
    def add_analyst_sentiment(self, symbol: str, ratings: List[Dict]) -> SentimentScore:
        """
        Calculate sentiment from analyst ratings.
        
        Args:
            symbol: Stock symbol
            ratings: List of ratings with 'rating' (buy/hold/sell), 'price_target'
            
        Returns:
            Aggregated analyst sentiment score
        """
        if not ratings:
            return SentimentScore(
                source=SentimentSource.ANALYST,
                score=0.0,
                confidence=0.0,
                timestamp=datetime.now(),
                symbol=symbol,
                details={"reason": "no_ratings"}
            )
        
        # Map ratings to scores
        rating_scores = {
            "strong_buy": 1.0,
            "buy": 0.75,
            "outperform": 0.6,
            "overweight": 0.6,
            "hold": 0.0,
            "neutral": 0.0,
            "underperform": -0.6,
            "underweight": -0.6,
            "sell": -0.75,
            "strong_sell": -1.0
        }
        
        scores = []
        for rating in ratings:
            rating_str = rating.get("rating", "").lower().replace(" ", "_")
            score = rating_scores.get(rating_str, 0.0)
            
            # Consider price target vs current price
            if "price_target" in rating and "current_price" in rating:
                target = rating["price_target"]
                current = rating["current_price"]
                if current > 0:
                    implied_score = (target - current) / current
                    implied_score = max(-1.0, min(1.0, implied_score * 2))  # Scale and clamp
                    score = (score + implied_score) / 2  # Average rating and price target
            
            scores.append(score)
        
        avg_score = statistics.mean(scores) if scores else 0.0
        confidence = min(1.0, len(ratings) / 5)  # More ratings = higher confidence
        
        score = SentimentScore(
            source=SentimentSource.ANALYST,
            score=avg_score,
            confidence=confidence,
            timestamp=datetime.now(),
            symbol=symbol,
            details={
                "rating_count": len(ratings),
                "distribution": self._count_rating_distribution(ratings)
            }
        )
        
        self.add_sentiment(score)
        return score
    
    def add_market_sentiment(self, symbol: str, market_data: Dict) -> SentimentScore:
        """
        Calculate sentiment from market indicators.
        
        Args:
            symbol: Stock symbol
            market_data: Dict with VIX, put/call ratio, short interest, etc.
            
        Returns:
            Market-based sentiment score
        """
        scores = []
        weights = []
        
        # VIX (fear index) - inverse relationship
        if "vix" in market_data:
            vix = market_data["vix"]
            # VIX < 15 = complacent/bullish, VIX > 25 = fearful/bearish
            vix_score = -1 * (vix - 20) / 15  # Centered at 20
            vix_score = max(-1.0, min(1.0, vix_score))
            scores.append(vix_score)
            weights.append(0.3)
        
        # Put/Call Ratio - high ratio = bearish
        if "put_call_ratio" in market_data:
            pcr = market_data["put_call_ratio"]
            # Normal range 0.7-1.3, < 1 = bullish, > 1 = bearish
            pcr_score = -1 * (pcr - 1.0)  # Negative because high PCR = bearish
            pcr_score = max(-1.0, min(1.0, pcr_score))
            scores.append(pcr_score)
            weights.append(0.3)
        
        # Short Interest - high short interest can be bearish OR short squeeze potential
        if "short_interest_ratio" in market_data:
            sir = market_data["short_interest_ratio"]
            # > 20% = high short interest (bearish sentiment or squeeze setup)
            sir_score = -1 * min(1.0, sir / 20)
            scores.append(sir_score)
            weights.append(0.2)
        
        # Options flow - unusual call activity = bullish
        if "options_flow" in market_data:
            flow = market_data["options_flow"]
            # Positive = call bias, negative = put bias
            flow_score = max(-1.0, min(1.0, flow))
            scores.append(flow_score)
            weights.append(0.2)
        
        if not scores:
            return SentimentScore(
                source=SentimentSource.MARKET,
                score=0.0,
                confidence=0.0,
                timestamp=datetime.now(),
                symbol=symbol,
                details={"reason": "no_market_data"}
            )
        
        # Weighted average
        weighted_score = sum(s * w for s, w in zip(scores, weights)) / sum(weights)
        confidence = len(scores) / 4  # More indicators = higher confidence
        
        score = SentimentScore(
            source=SentimentSource.MARKET,
            score=weighted_score,
            confidence=confidence,
            timestamp=datetime.now(),
            symbol=symbol,
            details={
                "indicators_used": list(market_data.keys()),
                "individual_scores": dict(zip(market_data.keys(), scores))
            }
        )
        
        self.add_sentiment(score)
        return score
    
    def add_social_sentiment(self, symbol: str, social_data: List[Dict]) -> SentimentScore:
        """
        Calculate sentiment from social media data.
        
        Args:
            symbol: Stock symbol
            social_data: List of social posts with sentiment scores
            
        Returns:
            Aggregated social sentiment score
        """
        if not social_data:
            return SentimentScore(
                source=SentimentSource.SOCIAL,
                score=0.0,
                confidence=0.0,
                timestamp=datetime.now(),
                symbol=symbol,
                details={"reason": "no_social_data"}
            )
        
        scores = []
        engagement_weights = []
        
        for post in social_data:
            sentiment = post.get("sentiment", 0.0)
            engagement = post.get("engagement", 1)  # likes, retweets, etc.
            
            # Log-scale engagement for weighting
            import math
            engagement_weight = 1 + math.log10(max(1, engagement))
            
            scores.append(sentiment)
            engagement_weights.append(engagement_weight)
        
        # Weighted average by engagement
        total_weight = sum(engagement_weights)
        weighted_score = sum(s * w for s, w in zip(scores, engagement_weights)) / total_weight if total_weight > 0 else 0.0
        
        # Confidence based on volume and consistency
        volume_confidence = min(1.0, len(social_data) / 50)
        consistency = 1.0 - (statistics.stdev(scores) / 2) if len(scores) > 1 else 0.5
        confidence = (volume_confidence + consistency) / 2
        
        score = SentimentScore(
            source=SentimentSource.SOCIAL,
            score=weighted_score,
            confidence=confidence,
            timestamp=datetime.now(),
            symbol=symbol,
            details={
                "post_count": len(social_data),
                "total_engagement": sum(p.get("engagement", 0) for p in social_data)
            }
        )
        
        self.add_sentiment(score)
        return score
    
    def aggregate(self, symbol: str, hours_back: int = 24) -> AggregatedSentiment:
        """
        Aggregate all sentiment sources for a symbol.
        
        Args:
            symbol: Stock symbol
            hours_back: Hours of historical data to consider
            
        Returns:
            Aggregated sentiment with all components
        """
        # Get cached scores for this symbol
        scores = self._sentiment_cache.get(symbol, [])
        scores = [s for s in scores if s.symbol == symbol]
        
        # Also get from database
        db_scores = self._get_sentiment_from_db(symbol, hours_back)
        scores.extend(db_scores)
        
        # Filter by time
        cutoff = datetime.now() - timedelta(hours=hours_back)
        scores = [s for s in scores if s.timestamp >= cutoff]
        
        # Group by source
        by_source: Dict[SentimentSource, List[SentimentScore]] = {}
        for score in scores:
            if score.source not in by_source:
                by_source[score.source] = []
            by_source[score.source].append(score)
        
        # Calculate weighted average per source
        source_scores: Dict[SentimentSource, SentimentScore] = {}
        for source, source_list in by_source.items():
            if source_list:
                # Average the scores from this source
                avg_score = statistics.mean(s.score for s in source_list)
                avg_confidence = statistics.mean(s.confidence for s in source_list)
                
                source_scores[source] = SentimentScore(
                    source=source,
                    score=avg_score,
                    confidence=avg_confidence,
                    timestamp=max(s.timestamp for s in source_list),
                    symbol=symbol,
                    details={"count": len(source_list)}
                )
        
        # Check if we have enough data
        if len(source_scores) < self.MIN_DATA_POINTS:
            # Return low-confidence result
            return AggregatedSentiment(
                symbol=symbol,
                overall_score=0.0,
                overall_confidence=0.0,
                label=SentimentLabel.NEUTRAL,
                timestamp=datetime.now(),
                component_scores=list(source_scores.values()),
                momentum=0.0,
                distribution={"insufficient_data": True}
            )
        
        # Calculate overall weighted score
        total_weight = 0.0
        weighted_sum = 0.0
        confidence_sum = 0.0
        
        for source, score in source_scores.items():
            weight = self.SOURCE_WEIGHTS.get(source, 0.1)
            # Adjust weight by confidence
            adjusted_weight = weight * score.confidence
            weighted_sum += score.score * adjusted_weight
            total_weight += adjusted_weight
            confidence_sum += score.confidence * weight
        
        overall_score = weighted_sum / total_weight if total_weight > 0 else 0.0
        overall_confidence = confidence_sum / sum(self.SOURCE_WEIGHTS.get(s, 0.1) for s in source_scores)
        
        # Calculate momentum (change from previous period)
        previous = self._get_previous_sentiment(symbol, hours_back=hours_back * 2)
        momentum = overall_score - previous if previous is not None else 0.0
        
        # Determine label
        if overall_score <= -0.6:
            label = SentimentLabel.VERY_BEARISH
        elif overall_score <= -0.2:
            label = SentimentLabel.BEARISH
        elif overall_score <= 0.2:
            label = SentimentLabel.NEUTRAL
        elif overall_score <= 0.6:
            label = SentimentLabel.BULLISH
        else:
            label = SentimentLabel.VERY_BULLISH
        
        # Calculate distribution
        distribution = {
            source.value: score.score 
            for source, score in source_scores.items()
        }
        distribution["momentum"] = momentum
        
        return AggregatedSentiment(
            symbol=symbol,
            overall_score=overall_score,
            overall_confidence=overall_confidence,
            label=label,
            timestamp=datetime.now(),
            component_scores=list(source_scores.values()),
            momentum=momentum,
            distribution=distribution
        )
    
    def _count_rating_distribution(self, ratings: List[Dict]) -> Dict[str, int]:
        """Count distribution of analyst ratings"""
        distribution = {
            "strong_buy": 0,
            "buy": 0,
            "hold": 0,
            "sell": 0,
            "strong_sell": 0
        }
        
        for rating in ratings:
            rating_str = rating.get("rating", "").lower().replace(" ", "_")
            if rating_str in ["strong_buy"]:
                distribution["strong_buy"] += 1
            elif rating_str in ["buy", "outperform", "overweight"]:
                distribution["buy"] += 1
            elif rating_str in ["hold", "neutral"]:
                distribution["hold"] += 1
            elif rating_str in ["underperform", "underweight"]:
                distribution["sell"] += 1
            elif rating_str in ["sell", "strong_sell"]:
                distribution["strong_sell"] += 1
        
        return distribution
    
    def _get_sentiment_from_db(self, symbol: str, hours_back: int) -> List[SentimentScore]:
        """Retrieve historical sentiment from database"""
        # This would query the database for stored sentiment scores
        # For now, return empty list
        return []
    
    def _get_previous_sentiment(self, symbol: str, hours_back: int) -> Optional[float]:
        """Get previous period's sentiment for momentum calculation"""
        # This would query the database for the previous aggregated sentiment
        # For now, return None
        return None
    
    def save_sentiment(self, sentiment: AggregatedSentiment) -> None:
        """Save aggregated sentiment to database"""
        # Store in signals table
        query = """
        INSERT INTO signals (symbol, signal_type, direction, strength, confidence, metadata, created_at)
        VALUES (?, 'sentiment', ?, ?, ?, ?, ?)
        """
        
        direction = "bullish" if sentiment.overall_score > 0 else "bearish" if sentiment.overall_score < 0 else "neutral"
        strength = abs(sentiment.overall_score)
        
        self.db.execute(query, (
            sentiment.symbol,
            direction,
            strength,
            sentiment.overall_confidence,
            json.dumps(sentiment.to_dict()),
            sentiment.timestamp
        ))
    
    def get_market_wide_sentiment(self) -> AggregatedSentiment:
        """
        Get overall market sentiment (SPY/QQQ based).
        
        Returns:
            Aggregated sentiment for the overall market
        """
        # This would aggregate sentiment across major indices
        # For now, return a neutral placeholder
        return AggregatedSentiment(
            symbol="MARKET",
            overall_score=0.0,
            overall_confidence=0.5,
            label=SentimentLabel.NEUTRAL,
            timestamp=datetime.now(),
            component_scores=[],
            momentum=0.0,
            distribution={"type": "market_wide"}
        )


# Alias for backwards compatibility
SentimentAnalyzer = SentimentAggregator


# Convenience functions for OpenClaw integration
def analyze_sentiment(symbol: str, news_articles: List[Dict] = None, 
                      analyst_ratings: List[Dict] = None,
                      market_data: Dict = None,
                      social_data: List[Dict] = None) -> Dict:
    """
    Analyze sentiment for a symbol from all available sources.
    
    Args:
        symbol: Stock symbol
        news_articles: List of news articles with sentiment
        analyst_ratings: List of analyst ratings
        market_data: Market indicators (VIX, put/call, etc.)
        social_data: Social media posts with sentiment
        
    Returns:
        Aggregated sentiment analysis
    """
    aggregator = SentimentAggregator()
    
    if news_articles:
        aggregator.add_news_sentiment(symbol, news_articles)
    
    if analyst_ratings:
        aggregator.add_analyst_sentiment(symbol, analyst_ratings)
    
    if market_data:
        aggregator.add_market_sentiment(symbol, market_data)
    
    if social_data:
        aggregator.add_social_sentiment(symbol, social_data)
    
    result = aggregator.aggregate(symbol)
    return result.to_dict()


if __name__ == "__main__":
    # Test the sentiment aggregator
    print("Testing Sentiment Aggregator...")
    
    aggregator = SentimentAggregator()
    
    # Test news sentiment
    test_articles = [
        {"title": "AAPL surges on strong earnings", "sentiment": 0.8, "relevance": 1.0, "published_time": datetime.now()},
        {"title": "Analysts raise price targets for AAPL", "sentiment": 0.6, "relevance": 0.9, "published_time": datetime.now()},
        {"title": "AAPL faces supply chain concerns", "sentiment": -0.4, "relevance": 0.8, "published_time": datetime.now()},
    ]
    
    news_score = aggregator.add_news_sentiment("AAPL", test_articles)
    print(f"News Score: {news_score.score:.3f} ({news_score.label.name})")
    
    # Test analyst sentiment
    test_ratings = [
        {"rating": "buy", "price_target": 200, "current_price": 180},
        {"rating": "outperform", "price_target": 195, "current_price": 180},
        {"rating": "hold", "price_target": 180, "current_price": 180},
    ]
    
    analyst_score = aggregator.add_analyst_sentiment("AAPL", test_ratings)
    print(f"Analyst Score: {analyst_score.score:.3f} ({analyst_score.label.name})")
    
    # Test market sentiment
    test_market = {
        "vix": 18.5,
        "put_call_ratio": 0.85,
        "short_interest_ratio": 1.2
    }
    
    market_score = aggregator.add_market_sentiment("AAPL", test_market)
    print(f"Market Score: {market_score.score:.3f} ({market_score.label.name})")
    
    # Aggregate
    result = aggregator.aggregate("AAPL")
    print(f"\nAggregated Sentiment for AAPL:")
    print(f"  Score: {result.overall_score:.3f}")
    print(f"  Label: {result.label.name}")
    print(f"  Confidence: {result.overall_confidence:.3f}")
    print(f"  Momentum: {result.momentum:.3f}")
    print(f"  Actionable: {result.is_actionable}")