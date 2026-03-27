#!/usr/bin/env python3
"""
DayTrader Researcher - Morning Briefing Generator

Generates comprehensive morning briefing with 3-5 high-potential trading opportunities.
"""

import os
import sys
import json
import sqlite3
from datetime import datetime, timedelta
from typing import Dict, List, Any, Optional, Tuple
from pathlib import Path

# Add parent directory to path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from research.news_scraper import NewsScraper
from research.finnhub_client import FinnhubClient
from research.screener import PreMarketScreener
from research.sentiment import SentimentAnalyzer
from utils.db import TradeDatabase

class MorningBriefingGenerator:
    """Generates daily morning briefing with trading opportunities."""
    
    def __init__(self, db_path: str = None, output_dir: str = None):
        """Initialize the briefing generator."""
        if db_path is None:
            db_path = os.path.join(os.path.dirname(__file__), '..', 'data', 'daytrader.db')
        
        if output_dir is None:
            output_dir = os.path.join(os.path.dirname(__file__), '..', 'memory')
        
        self.db_path = db_path
        self.output_dir = output_dir
        self.db = TradeDatabase(db_path)
        
        # Initialize research components
        self.news_scraper = NewsScraper()
        self.finnhub_client = FinnhubClient(os.getenv('FINNHUB_API_KEY'))
        self.screener = PreMarketScreener()
        self.sentiment = SentimentAnalyzer()
        
        # Ensure output directory exists
        os.makedirs(self.output_dir, exist_ok=True)
    
    def generate_briefing(self, date: datetime = None) -> Dict[str, Any]:
        """
        Generate morning briefing for specified date.
        
        Args:
            date: Date for briefing (defaults to today)
            
        Returns:
            Complete briefing data structure
        """
        if date is None:
            date = datetime.now()
        
        print(f"Generating morning briefing for {date.strftime('%Y-%m-%d')}...")
        
        briefing = {
            'date': date.strftime('%Y-%m-%d'),
            'timestamp': datetime.now().isoformat(),
            'market_context': self._get_market_context(),
            'watchlist': self._generate_watchlist(),
            'sector_rotation': self._analyze_sector_rotation(),
            'crypto_opportunities': self._get_crypto_opportunities(),
            'risk_factors': self._identify_risk_factors(),
            'key_levels': self._get_key_levels(),
            'news_timeline': self._get_news_timeline()
        }
        
        # Save briefing to file
        self._save_briefing(briefing)
        
        print(f"Briefing complete: {len(briefing['watchlist'])} tickers identified")
        return briefing
    
    def _get_market_context(self) -> Dict[str, Any]:
        """Gather overall market context."""
        try:
            # Get futures data (mock implementation)
            context = {
                'overall_sentiment': self._calculate_market_sentiment(),
                'key_events': self._get_key_events(),
                'vix_level': self._get_vix_level(),
                'futures': {
                    'spy': self._get_spy_futures(),
                    'qqq': self._get_qqq_futures(),
                    'iwm': self._get_iwm_futures()
                }
            }
            return context
        except Exception as e:
            print(f"Error getting market context: {e}")
            return {
                'overall_sentiment': 'neutral',
                'key_events': [],
                'vix_level': 20,
                'futures': {'spy': 0, 'qqq': 0, 'iwm': 0}
            }
    
    def _calculate_market_sentiment(self) -> str:
        """Calculate overall market sentiment."""
        try:
            # Aggregate sentiment from multiple sources
            sentiment_scores = []
            
            # Get news sentiment
            market_news = self.finnhub_client.get_market_news(category='general', limit=20)
            if market_news:
                # Simple sentiment calculation (in production, use NLP)
                positive_words = ['gain', 'rise', 'bullish', 'up', 'strong']
                negative_words = ['fall', 'drop', 'bearish', 'down', 'weak']
                
                for article in market_news[:10]:
                    headline = article.get('headline', '').lower()
                    pos_count = sum(1 for word in positive_words if word in headline)
                    neg_count = sum(1 for word in negative_words if word in headline)
                    
                    if pos_count > neg_count:
                        sentiment_scores.append(1)
                    elif neg_count > pos_count:
                        sentiment_scores.append(-1)
                    else:
                        sentiment_scores.append(0)
            
            # Calculate average
            if sentiment_scores:
                avg_sentiment = sum(sentiment_scores) / len(sentiment_scores)
                if avg_sentiment > 0.2:
                    return 'bullish'
                elif avg_sentiment < -0.2:
                    return 'bearish'
            
            return 'neutral'
        except Exception as e:
            print(f"Error calculating market sentiment: {e}")
            return 'neutral'
    
    def _get_key_events(self) -> List[str]:
        """Get key market events for the day."""
        try:
            events = []
            
            # Get economic calendar
            economic_events = self.finnhub_client.get_economic_calendar(
                from_date=datetime.now().strftime('%Y-%m-%d'),
                to_date=(datetime.now() + timedelta(days=1)).strftime('%Y-%m-%d')
            )
            
            for event in economic_events:
                events.append(f"{event.get('event', '')} at {event.get('time', '')}")
            
            # Add Fed events if any
            # Add earnings events
            earnings = self.finnhub_client.get_earnings_calendar(
                from_date=datetime.now().strftime('%Y-%m-%d'),
                to_date=(datetime.now() + timedelta(days=1)).strftime('%Y-%m-%d')
            )
            
            for earning in earnings[:5]:  # Top 5 earnings
                events.append(f"{earning.get('symbol', '')} earnings")
            
            return events
        except Exception as e:
            print(f"Error getting key events: {e}")
            return []
    
    def _get_vix_level(self) -> float:
        """Get current VIX level."""
        try:
            # Mock VIX level - in production, fetch from API
            return 18.5
        except Exception as e:
            print(f"Error getting VIX level: {e}")
            return 20.0
    
    def _get_spy_futures(self) -> float:
        """Get SPY futures pre-market change."""
        try:
            # Mock data - in production, fetch from futures API
            return 0.25  # +0.25%
        except Exception as e:
            print(f"Error getting SPY futures: {e}")
            return 0.0
    
    def _get_qqq_futures(self) -> float:
        """Get QQQ futures pre-market change."""
        try:
            # Mock data - in production, fetch from futures API
            return 0.35  # +0.35%
        except Exception as e:
            print(f"Error getting QQQ futures: {e}")
            return 0.0
    
    def _get_iwm_futures(self) -> float:
        """Get IWM futures pre-market change."""
        try:
            # Mock data - in production, fetch from futures API
            return -0.15  # -0.15%
        except Exception as e:
            print(f"Error getting IWM futures: {e}")
            return 0.0
    
    def _generate_watchlist(self) -> List[Dict[str, Any]]:
        """Generate watchlist of 3-5 high-potential tickers."""
        try:
            watchlist = []
            
            # Get pre-market movers
            screen_results = self.screener.get_comprehensive_screener(limit=20)
            
            # Combine gainers and losers for potential setups
            candidates = []
            candidates.extend(screen_results['gainers'][:5])
            candidates.extend(screen_results['losers'][:5])
            candidates.extend(screen_results['gappers'][:5])
            
            # Analyze each candidate
            for candidate in candidates:
                try:
                    ticker = candidate['symbol']
                    
                    # Skip if no ticker or invalid
                    if not ticker or '.' in ticker or len(ticker) > 5:
                        continue
                    
                    # Get detailed analysis
                    analysis = self._analyze_ticker(ticker, candidate)
                    
                    if analysis and analysis['confidence'] >= 70:
                        watchlist.append(analysis)
                    
                    # Stop once we have 5 good candidates
                    if len(watchlist) >= 5:
                        break
                except Exception as e:
                    print(f"Error analyzing {candidate.get('symbol', 'unknown')}: {e}")
                    continue
            
            return watchlist
        except Exception as e:
            print(f"Error generating watchlist: {e}")
            return []
    
    def _analyze_ticker(self, ticker: str, premarket_data: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        """Analyze a single ticker for trading potential."""
        try:
            # Get company news
            news = self.finnhub_client.get_company_news(ticker, limit=5)
            
            # Get sentiment
            sentiment = self.finnhub_client.get_news_sentiment(ticker)
            
            # Get aggregated sentiment
            aggregated = self.sentiment.aggregate_sentiment(ticker, days=7)
            
            # Calculate confluence factors
            confluence_factors = []
            
            # Factor 1: Pre-market move
            change_pct = premarket_data.get('pre_market_change_percent', 0)
            if abs(change_pct) > 2:
                confluence_factors.append({
                    'factor': 'premarket_move',
                    'value': change_pct,
                    'interpretation': 'bullish' if change_pct > 0 else 'bearish',
                    'weight': 0.15
                })
            
            # Factor 2: Volume spike
            volume_ratio = premarket_data.get('volume_ratio', 0)
            if volume_ratio > 2:
                confluence_factors.append({
                    'factor': 'volume_spike',
                    'value': volume_ratio,
                    'interpretation': 'high_interest',
                    'weight': 0.20
                })
            
            # Factor 3: News sentiment
            if sentiment and 'overall_sentiment' in sentiment:
                sentiment_score = sentiment['overall_sentiment'].get('score', 0)
                confluence_factors.append({
                    'factor': 'news_sentiment',
                    'value': sentiment_score,
                    'interpretation': sentiment['overall_sentiment'].get('interpretation', 'neutral'),
                    'weight': 0.15
                })
            
            # Calculate confidence
            confidence = min(70 + (len(confluence_factors) * 5), 95)
            
            # Determine risk level
            risk_level = 'low'
            if abs(change_pct) > 5 or volume_ratio > 5:
                risk_level = 'high'
            elif abs(change_pct) > 3 or volume_ratio > 3:
                risk_level = 'medium'
            
            # Build analysis
            analysis = {
                'ticker': ticker,
                'name': premarket_data.get('name', ticker),
                'sentiment': sentiment.get('overall_sentiment', {}).get('interpretation', 'neutral') if sentiment else 'neutral',
                'confidence': confidence,
                'risk_level': risk_level,
                'pre_market': {
                    'price': premarket_data.get('pre_market_price', 0),
                    'change_percent': change_pct,
                    'volume_ratio': volume_ratio
                },
                'confluence_factors': confluence_factors,
                'catalyst': self._identify_catalyst(ticker, news),
                'technical_setup': self._identify_technical_setup(ticker),
                'options_flow': sentiment.get('options_flow', {}) if sentiment else {},
                'risk_factors': self._identify_risk_factors(ticker, news)
            }
            
            return analysis
        except Exception as e:
            print(f"Error analyzing ticker {ticker}: {e}")
            return None
    
    def _identify_catalyst(self, ticker: str, news: List[Dict[str, Any]]) -> str:
        """Identify primary catalyst from news."""
        try:
            if not news:
                return "Pre-market technical move"
            
            # Look for key catalysts in recent news
            for article in news[:3]:  # Check top 3 articles
                headline = article.get('headline', '').lower()
                
                if any(word in headline for word in ['earnings', 'beat', 'miss']):
                    return "Earnings reaction"
                elif any(word in headline for word in ['fda', 'approval', 'rejection']):
                    return "FDA decision"
                elif any(word in headline for word in ['merger', 'acquisition']):
                    return "M&A activity"
                elif any(word in headline for word in ['upgrade', 'downgrade']):
                    return "Analyst rating change"
                elif any(word in headline for word in ['product', 'launch']):
                    return "Product launch"
            
            return "Pre-market technical move"
        except Exception as e:
            print(f"Error identifying catalyst for {ticker}: {e}")
            return "Technical setup"
    
    def _identify_technical_setup(self, ticker: str) -> str:
        """Identify technical setup pattern."""
        try:
            # Mock implementation - in production, analyze price action
            return "Breakout from consolidation"
        except Exception as e:
            print(f"Error identifying technical setup for {ticker}: {e}")
            return "Support/resistance test"
    
    def _identify_risk_factors(self, ticker: str, news: List[Dict[str, Any]]) -> List[str]:
        """Identify risk factors for the trade."""
        try:
            risks = []
            
            # Check for earnings soon
            if self._has_earnings_soon(ticker):
                risks.append("Earnings risk")
            
            # Check for high volatility
            risks.append("High volatility regime")
            
            # Add general market risks
            risks.append("Market-wide correlation risk")
            
            return risks
        except Exception as e:
            print(f"Error identifying risk factors for {ticker}: {e}")
            return ["General market risk"]
    
    def _has_earnings_soon(self, ticker: str, days: int = 7) -> bool:
        """Check if earnings within specified days."""
        try:
            # Mock implementation - in production, check earnings calendar
            return False
        except Exception as e:
            print(f"Error checking earnings for {ticker}: {e}")
            return False
    
    def _analyze_sector_rotation(self) -> Dict[str, Any]:
        """Analyze sector rotation patterns."""
        try:
            # Mock implementation - in production, analyze sector ETFs
            return {
                'hot_sectors': ['Technology', 'Healthcare'],
                'cooling_sectors': ['Energy', 'Utilities'],
                'rotation_signal': 'Risk-on rotation into tech and growth'
            }
        except Exception as e:
            print(f"Error analyzing sector rotation: {e}")
            return {
                'hot_sectors': [],
                'cooling_sectors': [],
                'rotation_signal': 'Mixed signals'
            }
    
    def _get_crypto_opportunities(self) -> List[Dict[str, Any]]:
        """Get crypto market opportunities."""
        try:
            # Mock implementation - in production, fetch crypto data
            return [
                {
                    'symbol': 'BTC/USD',
                    'price': 45000,
                    'overnight_change': 2.5,
                    'key_levels': {'support': 44000, 'resistance': 46000},
                    'correlation_note': 'Positive correlation with tech stocks'
                },
                {
                    'symbol': 'ETH/USD',
                    'price': 3000,
                    'overnight_change': 3.2,
                    'key_levels': {'support': 2900, 'resistance': 3100},
                    'correlation_note': 'Following BTC trend'
                }
            ]
        except Exception as e:
            print(f"Error getting crypto opportunities: {e}")
            return []
    
    def _identify_risk_factors(self) -> List[str]:
        """Identify market-wide risk factors."""
        try:
            return [
                'Fed policy uncertainty',
                'Geopolitical tensions',
                'Economic data releases this week',
                'VIX elevated at 18+ levels'
            ]
        except Exception as e:
            print(f"Error identifying risk factors: {e}")
            return ['General market risk']
    
    def _get_key_levels(self) -> Dict[str, Any]:
        """Get key technical levels to watch."""
        try:
            return {
                'spy': {'support': 420, 'resistance': 430},
                'qqq': {'support': 350, 'resistance': 360},
                'vix': {'fear_threshold': 20, 'greed_threshold': 15}
            }
        except Exception as e:
            print(f"Error getting key levels: {e}")
            return {
                'spy': {'support': 0, 'resistance': 0},
                'qqq': {'support': 0, 'resistance': 0},
                'vix': {'fear_threshold': 20, 'greed_threshold': 15}
            }
    
    def _get_news_timeline(self) -> List[Dict[str, str]]:
        """Get news timeline for last 24 hours."""
        try:
            timeline = []
            
            # Add after-hours news (4:00 PM - 6:30 AM)
            timeline.append({
                'time': '4:00 PM',
                'event': 'Market close and after-hours earnings'
            })
            
            # Add pre-market news (6:30 AM - 8:30 AM)
            timeline.append({
                'time': '6:30 AM',
                'event': 'Pre-market news and futures movement'
            })
            
            # Add economic data (8:30 AM)
            timeline.append({
                'time': '8:30 AM',
                'event': 'Economic data releases'
            })
            
            return timeline
        except Exception as e:
            print(f"Error getting news timeline: {e}")
            return []
    
    def _save_briefing(self, briefing: Dict[str, Any]):
        """Save briefing to file."""
        try:
            filename = f"morning-briefing-{briefing['date']}.md"
            filepath = os.path.join(self.output_dir, filename)
            
            with open(filepath, 'w') as f:
                f.write(self._format_briefing_markdown(briefing))
            
            print(f"Briefing saved to {filepath}")
        except Exception as e:
            print(f"Error saving briefing: {e}")
    
    def _format_briefing_markdown(self, briefing: Dict[str, Any]) -> str:
        """Format briefing as markdown."""
        try:
            lines = []
            
            # Header
            lines.append(f"# Morning Briefing - {briefing['date']}")
            lines.append("")
            
            # Market Context
            lines.append("## Market Context")
            lines.append(f"- **Overall Sentiment:** {briefing['market_context']['overall_sentiment']}")
            lines.append(f"- **VIX Level:** {briefing['market_context']['vix_level']}")
            lines.append(f"- **SPY Futures:** {briefing['market_context']['futures']['spy']:.2f}%")
            lines.append(f"- **QQQ Futures:** {briefing['market_context']['futures']['qqq']:.2f}%")
            lines.append(f"- **IWM Futures:** {briefing['market_context']['futures']['iwm']:.2f}%")
            lines.append("")
            
            # Key Events
            if briefing['market_context']['key_events']:
                lines.append("### Key Events")
                for event in briefing['market_context']['key_events']:
                    lines.append(f"- {event}")
                lines.append("")
            
            # Watchlist
            lines.append("## Watchlist")
            for i, ticker in enumerate(briefing['watchlist'], 1):
                lines.append(f"### {i}. {ticker['ticker']} | Sentiment: {ticker['sentiment']} | Risk: {ticker['risk_level']}")
                lines.append(f"- **Catalyst:** {ticker['catalyst']}")
                lines.append(f"- **Pre-market:** {ticker['pre_market']['change_percent']:.2f}% change")
                lines.append(f"- **Confidence:** {ticker['confidence']}%")
                lines.append(f"- **Confluence Factors:** {len(ticker['confluence_factors'])}")
                lines.append(f"- **Risk Factors:** {', '.join(ticker['risk_factors'])}")
                lines.append("")
            
            # Sector Rotation
            lines.append("## Sector Rotation")
            lines.append(f"- **Hot Sectors:** {', '.join(briefing['sector_rotation']['hot_sectors'])}")
            lines.append(f"- **Cooling Sectors:** {', '.join(briefing['sector_rotation']['cooling_sectors'])}")
            lines.append(f"- **Rotation Signal:** {briefing['sector_rotation']['rotation_signal']}")
            lines.append("")
            
            # Crypto Opportunities
            if briefing['crypto_opportunities']:
                lines.append("## Crypto Opportunities (24/7 Markets)")
                for crypto in briefing['crypto_opportunities']:
                    lines.append(f"### {crypto['symbol']}")
                    lines.append(f"- **Price:** ${crypto['price']:,}")
                    lines.append(f"- **Overnight Change:** {crypto['overnight_change']:.2f}%")
                    lines.append(f"- **Key Levels:** Support ${crypto['key_levels']['support']:,}, Resistance ${crypto['key_levels']['resistance']:,}")
                    lines.append(f"- **Note:** {crypto['correlation_note']}")
                    lines.append("")
            
            # Risk Factors
            lines.append("## Risk Factors")
            for risk in briefing['risk_factors']:
                lines.append(f"- {risk}")
            lines.append("")
            
            # Key Levels
            lines.append("## Key Levels to Watch")
            lines.append(f"- **SPY:** Support ${briefing['key_levels']['spy']['support']}, Resistance ${briefing['key_levels']['spy']['resistance']}")
            lines.append(f"- **QQQ:** Support ${briefing['key_levels']['qqq']['support']}, Resistance ${briefing['key_levels']['qqq']['resistance']}")
            lines.append(f"- **VIX:** Fear threshold {briefing['key_levels']['vix']['fear_threshold']}, Greed threshold {briefing['key_levels']['vix']['greed_threshold']}")
            lines.append("")
            
            # News Timeline
            if briefing['news_timeline']:
                lines.append("## News Timeline (Last 24 Hours)")
                for item in briefing['news_timeline']:
                    lines.append(f"- **{item['time']}:** {item['event']}")
                lines.append("")
            
            # Footer
            lines.append("---")
            lines.append(f"*Generated by DayTrader Researcher Agent at {briefing['timestamp']}*")
            lines.append("*Data sources: Finnhub, Yahoo Finance, MarketWatch, Bloomberg*")
            
            return "\n".join(lines)
        except Exception as e:
            print(f"Error formatting briefing: {e}")
            return str(briefing)


# Alias for backwards compatibility
MorningBriefing = MorningBriefingGenerator


def main():
    """Example usage of morning briefing generator."""
    print("Generating morning briefing...")
    
    generator = MorningBriefingGenerator()
    briefing = generator.generate_briefing()
    
    print(f"\nBriefing generated with {len(briefing['watchlist'])} tickers")
    print(f"Market sentiment: {briefing['market_context']['overall_sentiment']}")


if __name__ == "__main__":
    main()