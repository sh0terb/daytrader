#!/usr/bin/env python3
"""
Market Scanner with Multi-Factor Scoring

Features:
- Multi-factor stock scoring (technical, fundamental, sentiment, options flow)
- Correlation heatmap generation
- Sector rotation detection
- Unusual options flow detection
- Real-time market breadth analysis
"""

import json
import math
import sys
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from pathlib import Path
from typing import Dict, List, Optional, Tuple, Any
from collections import defaultdict
import heapq

# Add parent directory to path for imports
sys.path.insert(0, str(Path(__file__).parent))

from utils.timezone import get_est_now, get_market_session


@dataclass
class FactorScore:
    """Individual factor score component."""
    name: str
    weight: float
    raw_score: float  # 0-100
    normalized_score: float  # -1 to 1 after normalization
    details: Dict[str, Any] = field(default_factory=dict)


@dataclass
class MultiFactorResult:
    """Complete multi-factor analysis result."""
    symbol: str
    sector: str
    price: float
    market_cap: float
    composite_score: float  # -1 to 1
    technical_score: FactorScore
    momentum_score: FactorScore
    volatility_score: FactorScore
    sentiment_score: FactorScore
    options_flow_score: FactorScore
    timestamp: datetime
    rank: int = 0
    percentile: float = 0.0

    def to_dict(self) -> Dict:
        return {
            'symbol': self.symbol,
            'sector': self.sector,
            'price': round(self.price, 2),
            'market_cap': self.market_cap,
            'composite_score': round(self.composite_score, 3),
            'technical': {
                'score': round(self.technical_score.normalized_score, 3),
                'details': self.technical_score.details
            },
            'momentum': {
                'score': round(self.momentum_score.normalized_score, 3),
                'details': self.momentum_score.details
            },
            'volatility': {
                'score': round(self.volatility_score.normalized_score, 3),
                'details': self.volatility_score.details
            },
            'sentiment': {
                'score': round(self.sentiment_score.normalized_score, 3),
                'details': self.sentiment_score.details
            },
            'options_flow': {
                'score': round(self.options_flow_score.normalized_score, 3),
                'details': self.options_flow_score.details
            },
            'rank': self.rank,
            'percentile': round(self.percentile, 1)
        }


@dataclass
class SectorRotation:
    """Sector rotation detection result."""
    sector: str
    relative_strength: float  # vs SPY
    momentum_1m: float
    momentum_3m: float
    momentum_6m: float
    money_flow: float  # + inflow, - outflow
    rotation_signal: str  # 'accumulating', 'distributing', 'neutral'
    leadership_score: float  # 0-100

    def to_dict(self) -> Dict:
        return {
            'sector': self.sector,
            'relative_strength': round(self.relative_strength, 3),
            'momentum_1m': round(self.momentum_1m, 3),
            'momentum_3m': round(self.momentum_3m, 3),
            'momentum_6m': round(self.momentum_6m, 3),
            'money_flow': round(self.money_flow, 2),
            'rotation_signal': self.rotation_signal,
            'leadership_score': round(self.leadership_score, 1)
        }


@dataclass
class UnusualOptionsFlow:
    """Unusual options activity detection."""
    symbol: str
    total_volume: int
    call_volume: int
    put_volume: int
    put_call_ratio: float
    volume_vs_avg: float  # Multiple of average volume
    premium_total: float
    large_block_trades: List[Dict]
    sentiment: str  # 'bullish', 'bearish', 'neutral'
    urgency_score: float  # 0-100, how unusual is the flow

    def to_dict(self) -> Dict:
        return {
            'symbol': self.symbol,
            'total_volume': self.total_volume,
            'call_volume': self.call_volume,
            'put_volume': self.put_volume,
            'put_call_ratio': round(self.put_call_ratio, 2),
            'volume_vs_avg': round(self.volume_vs_avg, 1),
            'premium_total': round(self.premium_total, 2),
            'large_blocks': len(self.large_block_trades),
            'sentiment': self.sentiment,
            'urgency_score': round(self.urgency_score, 1)
        }


class TechnicalFactorCalculator:
    """Calculate technical analysis factor scores."""

    # Standard weights for technical factors
    FACTOR_WEIGHTS = {
        'trend_alignment': 0.25,
        'support_resistance': 0.20,
        'volume_pattern': 0.20,
        'mean_reversion': 0.15,
        'price_structure': 0.20
    }

    def calculate(self, price_data: Dict) -> FactorScore:
        """
        Calculate technical factor score.

        Args:
            price_data: Dict with 'prices', 'volumes', 'highs', 'lows', 'closes'

        Returns:
            FactorScore for technical component
        """
        prices = price_data.get('prices', [])
        volumes = price_data.get('volumes', [])

        if len(prices) < 20:
            return FactorScore('technical', 0.25, 50.0, 0.0, {'error': 'insufficient_data'})

        details = {}
        scores = []

        # 1. Trend alignment (price vs moving averages)
        sma_20 = sum(prices[-20:]) / 20
        sma_50 = sum(prices[-50:]) / 50 if len(prices) >= 50 else sma_20
        current_price = prices[-1]

        trend_score = 0
        if current_price > sma_20 > sma_50:
            trend_score = (current_price / sma_20 - 1) * 100 + 50  # Bullish
        elif current_price < sma_20 < sma_50:
            trend_score = 50 - (sma_20 / current_price - 1) * 100  # Bearish
        else:
            trend_score = 50  # Mixed

        trend_score = max(0, min(100, trend_score))
        scores.append(('trend_alignment', trend_score))
        details['trend'] = 'bullish' if trend_score > 60 else 'bearish' if trend_score < 40 else 'neutral'
        details['price_vs_sma20'] = round(current_price / sma_20 - 1, 3)

        # 2. Support/Resistance proximity
        recent_high = max(prices[-20:])
        recent_low = min(prices[-20:])
        range_pct = (current_price - recent_low) / (recent_high - recent_low)

        # Score higher when near support in uptrend, or near resistance in downtrend
        if trend_score > 60:  # Uptrend
            sr_score = 100 - (range_pct * 50)  # Prefer near support
        elif trend_score < 40:  # Downtrend
            sr_score = range_pct * 50 + 50  # Prefer near resistance for shorts
        else:
            sr_score = 50

        scores.append(('support_resistance', sr_score))
        details['position_in_range'] = round(range_pct, 2)

        # 3. Volume pattern
        avg_volume = sum(volumes[-20:]) / 20 if len(volumes) >= 20 else sum(volumes) / len(volumes)
        recent_volume = sum(volumes[-3:]) / 3
        volume_ratio = recent_volume / avg_volume if avg_volume > 0 else 1

        # Score higher on increasing volume in direction of trend
        vol_score = min(100, volume_ratio * 50)
        if trend_score > 50 and prices[-1] > prices[-2]:
            vol_score = min(100, vol_score * 1.2)  # Bonus for volume on up days in uptrend

        scores.append(('volume_pattern', vol_score))
        details['volume_ratio'] = round(volume_ratio, 2)

        # 4. Mean reversion potential (Bollinger Bands)
        std_20 = self._calculate_std(prices[-20:])
        bb_upper = sma_20 + (2 * std_20)
        bb_lower = sma_20 - (2 * std_20)
        bb_position = (current_price - bb_lower) / (bb_upper - bb_lower)

        # Score lower when extended (favor reversions)
        if bb_position > 0.9:
            mr_score = 20  # Overbought
        elif bb_position < 0.1:
            mr_score = 20  # Oversold
        else:
            mr_score = 80  # In middle = good for continuation

        scores.append(('mean_reversion', mr_score))
        details['bb_position'] = round(bb_position, 2)

        # 5. Price structure (higher highs/lows or lower highs/lows)
        hh_ll_score = self._analyze_price_structure(prices[-20:])
        scores.append(('price_structure', hh_ll_score))
        details['structure'] = 'higher_highs' if hh_ll_score > 60 else 'lower_lows' if hh_ll_score < 40 else 'choppy'

        # Calculate weighted score
        weighted_sum = sum(score * self.FACTOR_WEIGHTS.get(name, 0.1)
                          for name, score in scores)
        total_weight = sum(self.FACTOR_WEIGHTS.get(name, 0.1) for name, _ in scores)
        final_score = weighted_sum / total_weight if total_weight > 0 else 50

        return FactorScore(
            name='technical',
            weight=0.25,
            raw_score=final_score,
            normalized_score=(final_score - 50) / 50,  # Convert to -1 to 1
            details=details
        )

    @staticmethod
    def _calculate_std(prices: List[float]) -> float:
        """Calculate standard deviation."""
        if len(prices) < 2:
            return 0
        mean = sum(prices) / len(prices)
        variance = sum((p - mean) ** 2 for p in prices) / len(prices)
        return math.sqrt(variance)

    @staticmethod
    def _analyze_price_structure(prices: List[float]) -> float:
        """Analyze if price is making higher highs/lows or lower highs/lows."""
        if len(prices) < 10:
            return 50

        highs = []
        lows = []

        for i in range(1, len(prices) - 1):
            if prices[i] > prices[i-1] and prices[i] > prices[i+1]:
                highs.append((i, prices[i]))
            elif prices[i] < prices[i-1] and prices[i] < prices[i+1]:
                lows.append((i, prices[i]))

        if len(highs) < 2 or len(lows) < 2:
            return 50

        # Check trend of highs and lows
        high_trend = 1 if highs[-1][1] > highs[-2][1] else -1
        low_trend = 1 if lows[-1][1] > lows[-2][1] else -1

        if high_trend > 0 and low_trend > 0:
            return 75  # Higher highs and lows
        elif high_trend < 0 and low_trend < 0:
            return 25  # Lower highs and lows
        return 50


class MomentumFactorCalculator:
    """Calculate momentum factor scores."""

    def calculate(self, price_data: Dict) -> FactorScore:
        """Calculate momentum factor score."""
        prices = price_data.get('prices', [])

        if len(prices) < 50:
            return FactorScore('momentum', 0.20, 50.0, 0.0, {'error': 'insufficient_data'})

        details = {}

        # Returns over different periods
        returns_1d = (prices[-1] / prices[-2] - 1) * 100 if len(prices) >= 2 else 0
        returns_1w = (prices[-1] / prices[-5] - 1) * 100 if len(prices) >= 5 else 0
        returns_1m = (prices[-1] / prices[-20] - 1) * 100 if len(prices) >= 20 else 0
        returns_3m = (prices[-1] / prices[-60] - 1) * 100 if len(prices) >= 60 else returns_1m

        # Momentum score (higher is better for longs)
        momentum_raw = returns_1m + returns_3m * 0.5 + returns_1w * 0.3
        momentum_score = 50 + (momentum_raw * 2)  # Center at 50
        momentum_score = max(0, min(100, momentum_score))

        # Rate of change acceleration
        roc_short = returns_1w
        roc_long = returns_1m / 4 if returns_1m else 0
        acceleration = roc_short - roc_long

        details['returns_1d'] = round(returns_1d, 2)
        details['returns_1w'] = round(returns_1w, 2)
        details['returns_1m'] = round(returns_1m, 2)
        details['returns_3m'] = round(returns_3m, 2)
        details['acceleration'] = round(acceleration, 2)

        return FactorScore(
            name='momentum',
            weight=0.20,
            raw_score=momentum_score,
            normalized_score=(momentum_score - 50) / 50,
            details=details
        )


class VolatilityFactorCalculator:
    """Calculate volatility factor scores."""

    def calculate(self, price_data: Dict, options_data: Optional[Dict] = None) -> FactorScore:
        """Calculate volatility factor score."""
        prices = price_data.get('prices', [])
        highs = price_data.get('highs', [])
        lows = price_data.get('lows', [])

        if len(prices) < 20:
            return FactorScore('volatility', 0.15, 50.0, 0.0, {'error': 'insufficient_data'})

        details = {}

        # Historical volatility (annualized)
        returns = [(prices[i] / prices[i-1] - 1) for i in range(1, len(prices))]
        if len(returns) >= 20:
            hist_vol = self._calculate_std(returns[-20:]) * math.sqrt(252) * 100
        else:
            hist_vol = 30  # Default

        # ATR calculation
        atr = self._calculate_atr(highs, lows, prices)
        atr_pct = (atr / prices[-1]) * 100 if prices[-1] > 0 else 0

        # Volatility regime
        vol_20 = self._calculate_std(returns[-20:]) if len(returns) >= 20 else hist_vol / 100
        vol_10 = self._calculate_std(returns[-10:]) if len(returns) >= 10 else vol_20
        vol_50 = self._calculate_std(returns[-50:]) if len(returns) >= 50 else vol_20

        vol_expanding = vol_10 > vol_20 > vol_50
        vol_contracting = vol_10 < vol_20 < vol_50

        # Score: favor contracting volatility for entries, expanding for exits
        if vol_contracting:
            vol_score = 70  # Good for entries
            regime = 'contracting'
        elif vol_expanding:
            vol_score = 30  # Be cautious
            regime = 'expanding'
        else:
            vol_score = 50
            regime = 'mixed'

        # Implied vol premium (if options data available)
        iv_premium = 0
        if options_data and 'implied_vol' in options_data:
            iv = options_data['implied_vol']
            iv_premium = iv - hist_vol
            details['implied_vol'] = round(iv, 2)
            details['iv_premium'] = round(iv_premium, 2)

        details['hist_vol_20d'] = round(hist_vol, 2)
        details['atr_pct'] = round(atr_pct, 2)
        details['regime'] = regime

        return FactorScore(
            name='volatility',
            weight=0.15,
            raw_score=vol_score,
            normalized_score=(vol_score - 50) / 50,
            details=details
        )

    @staticmethod
    def _calculate_std(values: List[float]) -> float:
        """Calculate standard deviation."""
        if len(values) < 2:
            return 0
        mean = sum(values) / len(values)
        variance = sum((v - mean) ** 2 for v in values) / len(values)
        return math.sqrt(variance)

    @staticmethod
    def _calculate_atr(highs: List[float], lows: List[float], closes: List[float], period: int = 14) -> float:
        """Calculate Average True Range."""
        if len(highs) < period or len(lows) < period or len(closes) < period:
            return 0

        tr_values = []
        for i in range(1, min(len(highs), len(lows), len(closes))):
            tr1 = highs[i] - lows[i]
            tr2 = abs(highs[i] - closes[i-1])
            tr3 = abs(lows[i] - closes[i-1])
            tr_values.append(max(tr1, tr2, tr3))

        if len(tr_values) >= period:
            return sum(tr_values[-period:]) / period
        return sum(tr_values) / len(tr_values) if tr_values else 0


class SentimentFactorCalculator:
    """Calculate sentiment factor scores from multiple sources."""

    def calculate(self, sentiment_data: Optional[Dict] = None) -> FactorScore:
        """Calculate sentiment factor score."""
        if not sentiment_data:
            return FactorScore('sentiment', 0.20, 50.0, 0.0, {'error': 'no_data'})

        details = {}
        scores = []

        # Social media sentiment
        if 'social_sentiment' in sentiment_data:
            social = sentiment_data['social_sentiment']
            social_score = social.get('score', 50)
            scores.append(('social', social_score))
            details['social_mentions'] = social.get('mentions', 0)
            details['social_sentiment'] = social.get('sentiment', 'neutral')

        # News sentiment
        if 'news_sentiment' in sentiment_data:
            news = sentiment_data['news_sentiment']
            news_score = news.get('score', 50)
            scores.append(('news', news_score))
            details['news_articles'] = news.get('articles', 0)
            details['news_sentiment'] = news.get('sentiment', 'neutral')

        # Analyst ratings
        if 'analyst_ratings' in sentiment_data:
            ratings = sentiment_data['analyst_ratings']
            buy_pct = ratings.get('buy', 0)
            sell_pct = ratings.get('sell', 0)
            analyst_score = buy_pct + (50 - sell_pct) / 2
            scores.append(('analyst', analyst_score))
            details['buy_pct'] = buy_pct
            details['sell_pct'] = sell_pct

        # Insider activity
        if 'insider_activity' in sentiment_data:
            insider = sentiment_data['insider_activity']
            buy_vol = insider.get('buy_volume', 0)
            sell_vol = insider.get('sell_volume', 0)
            if buy_vol + sell_vol > 0:
                insider_score = (buy_vol / (buy_vol + sell_vol)) * 100
            else:
                insider_score = 50
            scores.append(('insider', insider_score))
            details['insider_buy'] = buy_vol
            details['insider_sell'] = sell_vol

        # Calculate weighted average
        if scores:
            final_score = sum(score for _, score in scores) / len(scores)
        else:
            final_score = 50

        return FactorScore(
            name='sentiment',
            weight=0.20,
            raw_score=final_score,
            normalized_score=(final_score - 50) / 50,
            details=details
        )


class OptionsFlowCalculator:
    """Calculate options flow factor scores."""

    def calculate(self, options_data: Optional[Dict] = None) -> FactorScore:
        """Calculate options flow factor score."""
        if not options_data:
            return FactorScore('options_flow', 0.20, 50.0, 0.0, {'error': 'no_data'})

        details = {}

        # Volume vs average
        vol_ratio = options_data.get('volume_ratio', 1.0)

        # Put/Call ratio
        pc_ratio = options_data.get('put_call_ratio', 1.0)

        # IV skew
        iv_skew = options_data.get('iv_skew', 0)

        # Premium weighted delta
        premium_delta = options_data.get('premium_delta', 0)

        # Calculate flow score
        # Higher volume + bullish skew = higher score
        flow_score = 50

        # Volume factor
        if vol_ratio > 2:
            flow_score += 20
        elif vol_ratio > 1.5:
            flow_score += 10
        elif vol_ratio < 0.5:
            flow_score -= 10

        # Put/call ratio factor
        if pc_ratio < 0.7:
            flow_score += 15  # Very bullish
        elif pc_ratio < 1.0:
            flow_score += 5  # Moderately bullish
        elif pc_ratio > 1.5:
            flow_score -= 15  # Very bearish

        # IV skew factor
        if iv_skew < -5:
            flow_score += 10  # Call skew
        elif iv_skew > 5:
            flow_score -= 10  # Put skew

        flow_score = max(0, min(100, flow_score))

        details['volume_ratio'] = round(vol_ratio, 2)
        details['put_call_ratio'] = round(pc_ratio, 2)
        details['iv_skew'] = round(iv_skew, 2)
        details['premium_delta'] = round(premium_delta, 2)

        return FactorScore(
            name='options_flow',
            weight=0.20,
            raw_score=flow_score,
            normalized_score=(flow_score - 50) / 50,
            details=details
        )


class MarketScanner:
    """Main market scanner with multi-factor scoring."""

    # Factor weights for composite score
    COMPOSITE_WEIGHTS = {
        'technical': 0.25,
        'momentum': 0.20,
        'volatility': 0.15,
        'sentiment': 0.20,
        'options_flow': 0.20
    }

    def __init__(self):
        self.technical_calc = TechnicalFactorCalculator()
        self.momentum_calc = MomentumFactorCalculator()
        self.volatility_calc = VolatilityFactorCalculator()
        self.sentiment_calc = SentimentFactorCalculator()
        self.options_flow_calc = OptionsFlowCalculator()

    def scan_stock(self, symbol: str, sector: str, price_data: Dict,
                   sentiment_data: Optional[Dict] = None,
                   options_data: Optional[Dict] = None) -> MultiFactorResult:
        """
        Perform multi-factor analysis on a single stock.

        Args:
            symbol: Stock symbol
            sector: Sector classification
            price_data: Dict with price/volume history
            sentiment_data: Optional sentiment data
            options_data: Optional options data

        Returns:
            MultiFactorResult with all scores
        """
        # Calculate individual factors
        technical = self.technical_calc.calculate(price_data)
        momentum = self.momentum_calc.calculate(price_data)
        volatility = self.volatility_calc.calculate(price_data, options_data)
        sentiment = self.sentiment_calc.calculate(sentiment_data)
        options_flow = self.options_flow_calc.calculate(options_data)

        # Calculate composite score
        composite = (
            technical.normalized_score * self.COMPOSITE_WEIGHTS['technical'] +
            momentum.normalized_score * self.COMPOSITE_WEIGHTS['momentum'] +
            volatility.normalized_score * self.COMPOSITE_WEIGHTS['volatility'] +
            sentiment.normalized_score * self.COMPOSITE_WEIGHTS['sentiment'] +
            options_flow.normalized_score * self.COMPOSITE_WEIGHTS['options_flow']
        )

        prices = price_data.get('prices', [])
        current_price = prices[-1] if prices else 0
        market_cap = price_data.get('market_cap', 0)

        return MultiFactorResult(
            symbol=symbol,
            sector=sector,
            price=current_price,
            market_cap=market_cap,
            composite_score=composite,
            technical_score=technical,
            momentum_score=momentum,
            volatility_score=volatility,
            sentiment_score=sentiment,
            options_flow_score=options_flow,
            timestamp=get_est_now()
        )

    def scan_universe(self, universe: List[Dict]) -> List[MultiFactorResult]:
        """
        Scan a universe of stocks.

        Args:
            universe: List of stock data dicts

        Returns:
            List of MultiFactorResult, ranked by composite score
        """
        results = []

        for stock in universe:
            result = self.scan_stock(
                symbol=stock['symbol'],
                sector=stock.get('sector', 'Unknown'),
                price_data=stock.get('price_data', {}),
                sentiment_data=stock.get('sentiment_data'),
                options_data=stock.get('options_data')
            )
            results.append(result)

        # Sort by composite score descending
        results.sort(key=lambda x: x.composite_score, reverse=True)

        # Assign ranks and percentiles
        for i, result in enumerate(results):
            result.rank = i + 1
            result.percentile = (len(results) - i) / len(results) * 100

        return results

    def get_top_longs(self, results: List[MultiFactorResult],
                      min_score: float = 0.3, top_n: int = 20) -> List[MultiFactorResult]:
        """Get top candidates for long positions."""
        longs = [r for r in results if r.composite_score >= min_score]
        return longs[:top_n]

    def get_top_shorts(self, results: List[MultiFactorResult],
                       max_score: float = -0.3, top_n: int = 20) -> List[MultiFactorResult]:
        """Get top candidates for short positions."""
        shorts = [r for r in results if r.composite_score <= max_score]
        shorts.sort(key=lambda x: x.composite_score)  # Lowest first
        return shorts[:top_n]

    def get_sector_breakdown(self, results: List[MultiFactorResult]) -> Dict[str, Dict]:
        """Get average scores by sector."""
        sectors = defaultdict(list)
        for r in results:
            sectors[r.sector].append(r)

        breakdown = {}
        for sector, stocks in sectors.items():
            breakdown[sector] = {
                'count': len(stocks),
                'avg_composite': round(sum(s.composite_score for s in stocks) / len(stocks), 3),
                'avg_technical': round(sum(s.technical_score.normalized_score for s in stocks) / len(stocks), 3),
                'avg_momentum': round(sum(s.momentum_score.normalized_score for s in stocks) / len(stocks), 3),
                'top_stock': max(stocks, key=lambda x: x.composite_score).symbol
            }

        return breakdown


class CorrelationAnalyzer:
    """Analyze correlations between stocks/sectors."""

    def calculate_correlation_matrix(self, price_data: Dict[str, List[float]]) -> Dict[str, Dict[str, float]]:
        """
        Calculate correlation matrix for a set of price series.

        Args:
            price_data: Dict of symbol -> price list

        Returns:
            Correlation matrix as nested dict
        """
        symbols = list(price_data.keys())
        matrix = {}

        for sym1 in symbols:
            matrix[sym1] = {}
            for sym2 in symbols:
                if sym1 == sym2:
                    matrix[sym1][sym2] = 1.0
                else:
                    corr = self._calculate_correlation(
                        price_data[sym1],
                        price_data[sym2]
                    )
                    matrix[sym1][sym2] = round(corr, 3)

        return matrix

    def get_correlation_heatmap_data(self, price_data: Dict[str, List[float]]) -> List[Dict]:
        """Get correlation data formatted for heatmap visualization."""
        matrix = self.calculate_correlation_matrix(price_data)
        heatmap_data = []

        for sym1, correlations in matrix.items():
            for sym2, corr in correlations.items():
                heatmap_data.append({
                    'symbol1': sym1,
                    'symbol2': sym2,
                    'correlation': corr
                })

        return heatmap_data

    def find_high_correlation_pairs(self, price_data: Dict[str, List[float]],
                                     threshold: float = 0.85) -> List[Tuple[str, str, float]]:
        """Find highly correlated stock pairs (for pairs trading)."""
        matrix = self.calculate_correlation_matrix(price_data)
        pairs = []

        symbols = list(price_data.keys())
        for i, sym1 in enumerate(symbols):
            for sym2 in symbols[i+1:]:
                corr = matrix[sym1][sym2]
                if abs(corr) >= threshold:
                    pairs.append((sym1, sym2, corr))

        pairs.sort(key=lambda x: abs(x[2]), reverse=True)
        return pairs

    @staticmethod
    def _calculate_correlation(x: List[float], y: List[float]) -> float:
        """Calculate Pearson correlation coefficient."""
        min_len = min(len(x), len(y))
        x = x[-min_len:]
        y = y[-min_len:]

        if len(x) < 2:
            return 0

        n = len(x)
        sum_x = sum(x)
        sum_y = sum(y)
        sum_xy = sum(a * b for a, b in zip(x, y))
        sum_x2 = sum(a * a for a in x)
        sum_y2 = sum(b * b for b in y)

        numerator = n * sum_xy - sum_x * sum_y
        denominator = math.sqrt((n * sum_x2 - sum_x ** 2) * (n * sum_y2 - sum_y ** 2))

        if denominator == 0:
            return 0

        return numerator / denominator


class SectorRotationDetector:
    """Detect sector rotation patterns."""

    SECTORS = [
        'Technology', 'Healthcare', 'Financials', 'Consumer Discretionary',
        'Consumer Staples', 'Industrials', 'Energy', 'Materials',
        'Utilities', 'Communication Services', 'Real Estate'
    ]

    def __init__(self):
        self.spy_baseline = None

    def analyze_sectors(self, sector_data: Dict[str, Dict]) -> List[SectorRotation]:
        """
        Analyze sector performance for rotation signals.

        Args:
            sector_data: Dict of sector -> performance metrics

        Returns:
            List of SectorRotation results
        """
        results = []

        for sector, data in sector_data.items():
            rotation = self._analyze_single_sector(sector, data)
            results.append(rotation)

        # Sort by leadership score
        results.sort(key=lambda x: x.leadership_score, reverse=True)
        return results

    def _analyze_single_sector(self, sector: str, data: Dict) -> SectorRotation:
        """Analyze a single sector."""
        # Calculate relative strength vs SPY
        rs = data.get('relative_strength', 1.0)

        # Calculate momentum at different timeframes
        mom_1m = data.get('momentum_1m', 0)
        mom_3m = data.get('momentum_3m', 0)
        mom_6m = data.get('momentum_6m', 0)

        # Money flow
        flow = data.get('money_flow', 0)

        # Determine rotation signal
        if rs > 1.05 and flow > 0:
            signal = 'accumulating'
        elif rs < 0.95 and flow < 0:
            signal = 'distributing'
        else:
            signal = 'neutral'

        # Leadership score (0-100)
        leadership = (
            (rs - 1) * 200 +  # Relative strength
            mom_1m * 2 +
            mom_3m +
            mom_6m * 0.5 +
            flow * 10
        ) / 5 + 50
        leadership = max(0, min(100, leadership))

        return SectorRotation(
            sector=sector,
            relative_strength=rs,
            momentum_1m=mom_1m,
            momentum_3m=mom_3m,
            momentum_6m=mom_6m,
            money_flow=flow,
            rotation_signal=signal,
            leadership_score=leadership
        )

    def get_rotation_summary(self, rotations: List[SectorRotation]) -> Dict:
        """Get summary of current rotation state."""
        accumulating = [r for r in rotations if r.rotation_signal == 'accumulating']
        distributing = [r for r in rotations if r.rotation_signal == 'distributing']

        return {
            'accumulating_sectors': [r.sector for r in accumulating[:3]],
            'distributing_sectors': [r.sector for r in distributing[:3]],
            'leading_sector': rotations[0].sector if rotations else None,
            'laggard_sector': rotations[-1].sector if rotations else None,
            'rotation_breadth': len(accumulating) - len(distributing)
        }


class UnusualOptionsFlowDetector:
    """Detect unusual options flow activity."""

    def __init__(self):
        self.volume_history = defaultdict(list)  # symbol -> list of daily volumes
        self.suspicious_threshold = 2.5  # Multiplier of average

    def detect_flow(self, symbol: str, options_data: Dict) -> UnusualOptionsFlow:
        """
        Detect unusual options flow for a symbol.

        Args:
            symbol: Stock symbol
            options_data: Dict with options flow data

        Returns:
            UnusualOptionsFlow if detected, else None
        """
        total_vol = options_data.get('total_volume', 0)
        call_vol = options_data.get('call_volume', 0)
        put_vol = options_data.get('put_volume', 0)

        # Update history
        self.volume_history[symbol].append(total_vol)
        if len(self.volume_history[symbol]) > 20:
            self.volume_history[symbol].pop(0)

        # Calculate volume ratio
        avg_vol = sum(self.volume_history[symbol][:-1]) / max(1, len(self.volume_history[symbol]) - 1)
        vol_ratio = total_vol / avg_vol if avg_vol > 0 else 1

        # Put/call ratio
        pc_ratio = put_vol / call_vol if call_vol > 0 else 999

        # Identify large blocks
        large_blocks = options_data.get('large_blocks', [])
        premium_total = sum(b.get('premium', 0) for b in large_blocks)

        # Determine sentiment
        if pc_ratio < 0.7 and vol_ratio > 2:
            sentiment = 'bullish'
        elif pc_ratio > 1.3 and vol_ratio > 2:
            sentiment = 'bearish'
        else:
            sentiment = 'neutral'

        # Calculate urgency score
        urgency = min(100, vol_ratio * 20 + abs(1 - pc_ratio) * 30 + len(large_blocks) * 5)

        return UnusualOptionsFlow(
            symbol=symbol,
            total_volume=total_vol,
            call_volume=call_vol,
            put_volume=put_vol,
            put_call_ratio=pc_ratio,
            volume_vs_avg=vol_ratio,
            premium_total=premium_total,
            large_block_trades=large_blocks,
            sentiment=sentiment,
            urgency_score=urgency
        )

    def scan_for_unusual_flow(self, universe: List[Dict],
                               min_urgency: float = 50) -> List[UnusualOptionsFlow]:
        """Scan universe for unusual options flow."""
        unusual_flows = []

        for stock in universe:
            if 'options_data' in stock:
                flow = self.detect_flow(stock['symbol'], stock['options_data'])
                if flow.urgency_score >= min_urgency:
                    unusual_flows.append(flow)

        unusual_flows.sort(key=lambda x: x.urgency_score, reverse=True)
        return unusual_flows


class MarketBreadthAnalyzer:
    """Analyze overall market breadth indicators."""

    def analyze_breadth(self, scan_results: List[MultiFactorResult]) -> Dict:
        """
        Analyze market breadth from scan results.

        Args:
            scan_results: List of MultiFactorResult

        Returns:
            Breadth analysis dict
        """
        if not scan_results:
            return {}

        total = len(scan_results)

        # Advance/Decline by score
        advancing = len([r for r in scan_results if r.composite_score > 0.1])
        declining = len([r for r in scan_results if r.composite_score < -0.1])
        neutral = total - advancing - declining

        # Strong composites
        strong = len([r for r in scan_results if r.composite_score > 0.5])
        weak = len([r for r in scan_results if r.composite_score < -0.5])

        # Technical condition
        bullish_tech = len([r for r in scan_results if r.technical_score.normalized_score > 0.3])
        bearish_tech = len([r for r in scan_results if r.technical_score.normalized_score < -0.3])

        # Average scores
        avg_composite = sum(r.composite_score for r in scan_results) / total
        avg_momentum = sum(r.momentum_score.normalized_score for r in scan_results) / total

        return {
            'total_stocks': total,
            'advancing': advancing,
            'declining': declining,
            'neutral': neutral,
            'advance_decline_line': advancing - declining,
            'strong_count': strong,
            'weak_count': weak,
            'bullish_technical': bullish_tech,
            'bearish_technical': bearish_tech,
            'avg_composite_score': round(avg_composite, 3),
            'avg_momentum_score': round(avg_momentum, 3),
            'breadth_reading': 'bullish' if advancing > declining * 1.5 else
                              'bearish' if declining > advancing * 1.5 else 'mixed'
        }


def main():
    """Demo/test the market scanner."""
    print("=" * 70)
    print("MARKET SCANNER - MULTI-FACTOR ANALYSIS DEMO")
    print(f"Time: {get_est_now().strftime('%Y-%m-%d %H:%M:%S %Z')}")
    print("=" * 70)

    # Create mock universe data
    mock_universe = [
        {
            'symbol': 'AAPL',
            'sector': 'Technology',
            'price_data': {
                'prices': [175 + i * 0.5 + (i % 5) * 0.3 for i in range(60)],
                'volumes': [50000000] * 60,
                'highs': [175 + i * 0.5 + (i % 5) * 0.5 for i in range(60)],
                'lows': [175 + i * 0.5 for i in range(60)],
                'market_cap': 2800000000000
            },
            'sentiment_data': {
                'social_sentiment': {'score': 65, 'mentions': 15000, 'sentiment': 'bullish'},
                'analyst_ratings': {'buy': 70, 'sell': 10}
            },
            'options_data': {
                'volume_ratio': 2.5,
                'put_call_ratio': 0.65,
                'implied_vol': 0.28,
                'large_blocks': [{'premium': 500000}, {'premium': 300000}]
            }
        },
        {
            'symbol': 'MSFT',
            'sector': 'Technology',
            'price_data': {
                'prices': [380 + i * 0.8 + (i % 3) * 0.2 for i in range(60)],
                'volumes': [25000000] * 60,
                'highs': [380 + i * 0.8 + (i % 3) * 0.4 for i in range(60)],
                'lows': [380 + i * 0.8 for i in range(60)],
                'market_cap': 2900000000000
            },
            'sentiment_data': {
                'social_sentiment': {'score': 70, 'mentions': 12000, 'sentiment': 'bullish'},
                'analyst_ratings': {'buy': 75, 'sell': 5}
            },
            'options_data': {
                'volume_ratio': 1.8,
                'put_call_ratio': 0.55,
                'implied_vol': 0.25,
                'large_blocks': [{'premium': 400000}]
            }
        },
        {
            'symbol': 'NVDA',
            'sector': 'Technology',
            'price_data': {
                'prices': [140 + i * 1.5 + (i % 7) * 2 for i in range(60)],
                'volumes': [45000000] * 60,
                'highs': [140 + i * 1.5 + (i % 7) * 3 for i in range(60)],
                'lows': [140 + i * 1.5 for i in range(60)],
                'market_cap': 2200000000000
            },
            'sentiment_data': {
                'social_sentiment': {'score': 85, 'mentions': 25000, 'sentiment': 'very_bullish'},
                'analyst_ratings': {'buy': 85, 'sell': 5}
            },
            'options_data': {
                'volume_ratio': 3.2,
                'put_call_ratio': 0.45,
                'implied_vol': 0.45,
                'large_blocks': [{'premium': 800000}, {'premium': 600000}]
            }
        },
        {
            'symbol': 'JPM',
            'sector': 'Financials',
            'price_data': {
                'prices': [200 - i * 0.3 for i in range(60)],
                'volumes': [12000000] * 60,
                'highs': [200 - i * 0.3 + 1 for i in range(60)],
                'lows': [200 - i * 0.3 - 1 for i in range(60)],
                'market_cap': 580000000000
            },
            'sentiment_data': {
                'social_sentiment': {'score': 40, 'mentions': 5000, 'sentiment': 'bearish'},
                'analyst_ratings': {'buy': 55, 'sell': 25}
            },
            'options_data': {
                'volume_ratio': 1.2,
                'put_call_ratio': 1.1,
                'implied_vol': 0.22,
                'large_blocks': []
            }
        },
        {
            'symbol': 'XOM',
            'sector': 'Energy',
            'price_data': {
                'prices': [110 + (i % 20) * 0.5 - (i // 20) * 2 for i in range(60)],
                'volumes': [15000000] * 60,
                'highs': [110 + (i % 20) * 0.5 - (i // 20) * 2 + 0.5 for i in range(60)],
                'lows': [110 + (i % 20) * 0.5 - (i // 20) * 2 - 0.5 for i in range(60)],
                'market_cap': 440000000000
            },
            'sentiment_data': {
                'social_sentiment': {'score': 45, 'mentions': 3000, 'sentiment': 'neutral'},
                'analyst_ratings': {'buy': 50, 'sell': 30}
            },
            'options_data': {
                'volume_ratio': 0.9,
                'put_call_ratio': 1.2,
                'implied_vol': 0.28,
                'large_blocks': []
            }
        },
        {
            'symbol': 'TLT',
            'sector': 'Fixed Income',
            'price_data': {
                'prices': [95 - i * 0.1 for i in range(60)],
                'volumes': [8000000] * 60,
                'highs': [95 - i * 0.1 + 0.3 for i in range(60)],
                'lows': [95 - i * 0.1 - 0.3 for i in range(60)],
                'market_cap': 50000000000
            },
            'sentiment_data': {
                'social_sentiment': {'score': 35, 'mentions': 2000, 'sentiment': 'bearish'},
                'analyst_ratings': {'buy': 40, 'sell': 45}
            },
            'options_data': {
                'volume_ratio': 1.5,
                'put_call_ratio': 1.3,
                'implied_vol': 0.15,
                'large_blocks': []
            }
        }
    ]

    # 1. Multi-Factor Scan
    print("\n" + "-" * 70)
    print("1. MULTI-FACTOR STOCK SCAN")
    print("-" * 70)

    scanner = MarketScanner()
    results = scanner.scan_universe(mock_universe)

    print("\nTop Ranked Stocks:")
    for r in results[:5]:
        print(f"\n  #{r.rank} {r.symbol} ({r.sector})")
        print(f"    Price: ${r.price:.2f}")
        print(f"    Composite Score: {r.composite_score:+.3f}")
        print(f"    Technical: {r.technical_score.normalized_score:+.3f} | "
              f"Momentum: {r.momentum_score.normalized_score:+.3f}")
        print(f"    Sentiment: {r.sentiment_score.normalized_score:+.3f} | "
              f"Options Flow: {r.options_flow_score.normalized_score:+.3f}")

    # 2. Top Longs and Shorts
    print("\n" + "-" * 70)
    print("2. TRADING CANDIDATES")
    print("-" * 70)

    longs = scanner.get_top_longs(results)
    shorts = scanner.get_top_shorts(results)

    print("\nTop Long Candidates:")
    for r in longs[:3]:
        print(f"  {r.symbol}: Score {r.composite_score:+.3f} - {r.technical_score.details.get('trend', 'unknown')}")

    print("\nTop Short Candidates:")
    for r in shorts[:3]:
        print(f"  {r.symbol}: Score {r.composite_score:+.3f} - {r.technical_score.details.get('trend', 'unknown')}")

    # 3. Sector Breakdown
    print("\n" + "-" * 70)
    print("3. SECTOR BREAKDOWN")
    print("-" * 70)

    sector_breakdown = scanner.get_sector_breakdown(results)
    for sector, data in sorted(sector_breakdown.items(), key=lambda x: x[1]['avg_composite'], reverse=True):
        print(f"\n  {sector}:")
        print(f"    Avg Score: {data['avg_composite']:+.3f}")
        print(f"    Stocks: {data['count']}")
        print(f"    Top Pick: {data['top_stock']}")

    # 4. Correlation Analysis
    print("\n" + "-" * 70)
    print("4. CORRELATION ANALYSIS")
    print("-" * 70)

    price_series = {stock['symbol']: stock['price_data']['prices'] for stock in mock_universe}
    corr_analyzer = CorrelationAnalyzer()
    matrix = corr_analyzer.calculate_correlation_matrix(price_series)

    print("\nCorrelation Matrix (selected pairs):")
    symbols = list(price_series.keys())
    for i, sym1 in enumerate(symbols[:4]):
        for sym2 in symbols[i+1:5]:
            corr = matrix[sym1][sym2]
            print(f"  {sym1}-{sym2}: {corr:+.3f}")

    high_corr = corr_analyzer.find_high_correlation_pairs(price_series, threshold=0.80)
    print(f"\nHigh Correlation Pairs (>=0.80):")
    for sym1, sym2, corr in high_corr[:5]:
        print(f"  {sym1}-{sym2}: {corr:+.3f}")

    # 5. Unusual Options Flow
    print("\n" + "-" * 70)
    print("5. UNUSUAL OPTIONS FLOW")
    print("-" * 70)

    flow_detector = UnusualOptionsFlowDetector()
    unusual_flows = flow_detector.scan_for_unusual_flow(mock_universe, min_urgency=40)

    print("\nUnusual Options Activity:")
    for flow in unusual_flows:
        print(f"\n  {flow.symbol}:")
        print(f"    Volume: {flow.total_volume:,} ({flow.volume_vs_avg:.1f}x avg)")
        print(f"    Put/Call Ratio: {flow.put_call_ratio:.2f}")
        print(f"    Sentiment: {flow.sentiment}")
        print(f"    Urgency Score: {flow.urgency_score:.1f}")

    # 6. Market Breadth
    print("\n" + "-" * 70)
    print("6. MARKET BREADTH ANALYSIS")
    print("-" * 70)

    breadth_analyzer = MarketBreadthAnalyzer()
    breadth = breadth_analyzer.analyze_breadth(results)

    print(f"\n  Total Stocks Analyzed: {breadth['total_stocks']}")
    print(f"  Advancing: {breadth['advancing']} | Declining: {breadth['declining']} | Neutral: {breadth['neutral']}")
    print(f"  A/D Line: {breadth['advance_decline_line']:+d}")
    print(f"  Strong (Score > 0.5): {breadth['strong_count']}")
    print(f"  Weak (Score < -0.5): {breadth['weak_count']}")
    print(f"  Avg Composite: {breadth['avg_composite_score']:+.3f}")
    print(f"  Breadth Reading: {breadth['breadth_reading'].upper()}")

    # 7. Sector Rotation
    print("\n" + "-" * 70)
    print("7. SECTOR ROTATION DETECTION")
    print("-" * 70)

    # Mock sector data
    sector_data = {
        'Technology': {'relative_strength': 1.12, 'momentum_1m': 5.2, 'momentum_3m': 8.5, 'momentum_6m': 15.3, 'money_flow': 2.5},
        'Healthcare': {'relative_strength': 0.98, 'momentum_1m': -0.5, 'momentum_3m': 2.1, 'momentum_6m': 4.2, 'money_flow': 0.3},
        'Financials': {'relative_strength': 0.92, 'momentum_1m': -2.1, 'momentum_3m': -1.5, 'momentum_6m': 0.8, 'money_flow': -1.2},
        'Energy': {'relative_strength': 1.05, 'momentum_1m': 3.2, 'momentum_3m': -0.5, 'momentum_6m': 2.1, 'money_flow': 1.5},
        'Consumer Discretionary': {'relative_strength': 1.08, 'momentum_1m': 4.5, 'momentum_3m': 6.2, 'momentum_6m': 12.1, 'money_flow': 1.8},
    }

    rotation_detector = SectorRotationDetector()
    rotations = rotation_detector.analyze_sectors(sector_data)

    print("\nSector Rotation Analysis:")
    for r in rotations[:5]:
        status = "📈" if r.rotation_signal == 'accumulating' else "📉" if r.rotation_signal == 'distributing' else "➡️"
        print(f"  {status} {r.sector}:")
        print(f"      RS: {r.relative_strength:.3f} | Momentum 1M: {r.momentum_1m:+.1f}% | Flow: {r.money_flow:+.1f}")
        print(f"      Signal: {r.rotation_signal.upper()} | Leadership: {r.leadership_score:.1f}")

    summary = rotation_detector.get_rotation_summary(rotations)
    print(f"\n  Accumulating: {', '.join(summary['accumulating_sectors'])}")
    print(f"  Distributing: {', '.join(summary['distributing_sectors'])}")
    print(f"  Current Leader: {summary['leading_sector']}")
    print(f"  Current Laggard: {summary['laggard_sector']}")

    print("\n" + "=" * 70)
    print("Demo complete. Market scanner operational.")
    print("=" * 70)


if __name__ == '__main__':
    main()
