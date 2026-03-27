#!/usr/bin/env python3
"""
DayTrader Researcher - Finnhub API Client

Integrates with Finnhub API for news and sentiment analysis.
"""

import requests
import json
import os
from datetime import datetime, timedelta
from typing import List, Dict, Any, Optional

class FinnhubClient:
    """Client for Finnhub API - provides news and sentiment data."""
    
    def __init__(self, api_key: str = None):
        """Initialize the Finnhub client."""
        self.api_key = api_key or os.getenv('FINNHUB_API_KEY')
        if not self.api_key:
            raise ValueError("Finnhub API key required. Set FINNHUB_API_KEY environment variable.")
        
        self.base_url = "https://finnhub.io/api/v1"
        self.session = requests.Session()
        
    def _make_request(self, endpoint: str, params: Dict = None) -> Optional[Dict]:
        """Make API request to Finnhub."""
        try:
            url = f"{self.base_url}/{endpoint}"
            headers = {'X-Finnhub-Token': self.api_key}
            
            response = self.session.get(url, headers=headers, params=params or {})
            response.raise_for_status()
            
            return response.json()
        except requests.RequestException as e:
            print(f"Finnhub API error: {e}")
            return None
        except json.JSONDecodeError as e:
            print(f"JSON decode error: {e}")
            return None
    
    def get_company_news(self, symbol: str, from_date: str = None, to_date: str = None) -> List[Dict[str, Any]]:
        """
        Get company news for a specific symbol.
        
        Args:
            symbol: Stock symbol (e.g., 'AAPL')
            from_date: Start date (YYYY-MM-DD), defaults to 7 days ago
            to_date: End date (YYYY-MM-DD), defaults to today
            
        Returns:
            List of news articles
        """
        if not from_date:
            from_date = (datetime.now() - timedelta(days=7)).strftime('%Y-%m-%d')
        if not to_date:
            to_date = datetime.now().strftime('%Y-%m-%d')
        
        params = {
            'symbol': symbol.upper(),
            'from': from_date,
            'to': to_date
        }
        
        data = self._make_request('company-news', params)
        
        if data and isinstance(data, list):
            # Add source and clean up data
            for article in data:
                article['source'] = 'Finnhub'
                if 'datetime' in article:
                    # Convert timestamp to readable date
                    try:
                        dt = datetime.fromtimestamp(article['datetime'])
                        article['published_date'] = dt.strftime('%Y-%m-%d %H:%M:%S')
                    except:
                        pass
            return data
        
        return []
    
    def get_market_news(self, category: str = "general", min_id: int = 0) -> List[Dict[str, Any]]:
        """
        Get general market news.
        
        Args:
            category: News category (general, forex, crypto, merger)
            min_id: Minimum news ID to fetch (for pagination)
            
        Returns:
            List of news articles
        """
        params = {
            'category': category
        }
        if min_id > 0:
            params['minId'] = min_id
        
        data = self._make_request('news', params)
        
        if data and isinstance(data, list):
            for article in data:
                article['source'] = 'Finnhub'
                if 'datetime' in article:
                    try:
                        dt = datetime.fromtimestamp(article['datetime'])
                        article['published_date'] = dt.strftime('%Y-%m-%d %H:%M:%S')
                    except:
                        pass
            return data
        
        return []
    
    def get_news_sentiment(self, symbol: str) -> Optional[Dict[str, Any]]:
        """
        Get news sentiment for a specific symbol.
        
        Args:
            symbol: Stock symbol (e.g., 'AAPL')
            
        Returns:
            Sentiment data including buzz, sentiment score, etc.
        """
        params = {'symbol': symbol.upper()}
        
        data = self._make_request('news-sentiment', params)
        
        if data and isinstance(data, dict):
            # Calculate overall sentiment
            if 'sentiment' in data and 'buzz' in data:
                # Add interpretation
                sentiment_score = data['sentiment'].get('bullishPercent', 50) - data['sentiment'].get('bearishPercent', 50)
                data['overall_sentiment'] = {
                    'score': sentiment_score,
                    'interpretation': 'bullish' if sentiment_score > 10 else 'bearish' if sentiment_score < -10 else 'neutral'
                }
            return data
        
        return None
    
    def get_press_releases(self, symbol: str, from_date: str = None, to_date: str = None) -> List[Dict[str, Any]]:
        """
        Get press releases for a company.
        
        Args:
            symbol: Stock symbol
            from_date: Start date (YYYY-MM-DD)
            to_date: End date (YYYY-MM-DD)
            
        Returns:
            List of press releases
        """
        if not from_date:
            from_date = (datetime.now() - timedelta(days=30)).strftime('%Y-%m-%d')
        if not to_date:
            to_date = datetime.now().strftime('%Y-%m-%d')
        
        params = {
            'symbol': symbol.upper(),
            'from': from_date,
            'to': to_date
        }
        
        data = self._make_request('press-releases', params)
        
        if data and isinstance(data, list):
            for release in data:
                release['source'] = 'Finnhub'
                if 'datetime' in release:
                    try:
                        dt = datetime.fromtimestamp(release['datetime'])
                        release['published_date'] = dt.strftime('%Y-%m-%d %H:%M:%S')
                    except:
                        pass
            return data
        
        return []
    
    def get_earnings_calendar(self, from_date: str = None, to_date: str = None, symbol: str = None) -> List[Dict[str, Any]]:
        """
        Get earnings calendar.
        
        Args:
            from_date: Start date (YYYY-MM-DD)
            to_date: End date (YYYY-MM-DD)
            symbol: Specific symbol to query
            
        Returns:
            List of earnings events
        """
        if not from_date:
            from_date = datetime.now().strftime('%Y-%m-%d')
        if not to_date:
            to_date = (datetime.now() + timedelta(days=7)).strftime('%Y-%m-%d')
        
        params = {
            'from': from_date,
            'to': to_date
        }
        if symbol:
            params['symbol'] = symbol.upper()
        
        data = self._make_request('calendar/earnings', params)
        
        if data and isinstance(data, list):
            for event in data:
                event['source'] = 'Finnhub'
                if 'date' in event:
                    event['earnings_date'] = event['date']
            return data
        
        return []
    
    def get_economic_calendar(self, from_date: str = None, to_date: str = None) -> List[Dict[str, Any]]:
        """
        Get economic calendar events.
        
        Args:
            from_date: Start date (YYYY-MM-DD)
            to_date: End date (YYYY-MM-DD)
            
        Returns:
            List of economic events
        """
        if not from_date:
            from_date = datetime.now().strftime('%Y-%m-%d')
        if not to_date:
            to_date = (datetime.now() + timedelta(days=7)).strftime('%Y-%m-%d')
        
        params = {
            'from': from_date,
            'to': to_date
        }
        
        data = self._make_request('calendar/economic', params)
        
        if data and isinstance(data, list):
            for event in data:
                event['source'] = 'Finnhub'
            return data
        
        return []
    
    def aggregate_sentiment(self, symbol: str, days: int = 7) -> Dict[str, Any]:
        """
        Aggregate sentiment from multiple sources for a symbol.
        
        Args:
            symbol: Stock symbol
            days: Number of days to look back
            
        Returns:
            Aggregated sentiment data
        """
        from_date = (datetime.now() - timedelta(days=days)).strftime('%Y-%m-%d')
        to_date = datetime.now().strftime('%Y-%m-%d')
        
        # Get company news
        news = self.get_company_news(symbol, from_date, to_date)
        
        # Get sentiment data
        sentiment = self.get_news_sentiment(symbol)
        
        # Get press releases
        press_releases = self.get_press_releases(symbol, from_date, to_date)
        
        # Aggregate
        aggregation = {
            'symbol': symbol,
            'period_days': days,
            'total_articles': len(news),
            'total_press_releases': len(press_releases),
            'sentiment_data': sentiment,
            'recent_news': news[:5],  # Last 5 articles
            'recent_releases': press_releases[:3],  # Last 3 press releases
            'aggregated_score': 0,
            'interpretation': 'neutral'
        }
        
        # Calculate aggregated sentiment score
        if sentiment and 'overall_sentiment' in sentiment:
            aggregation['aggregated_score'] = sentiment['overall_sentiment'].get('score', 0)
            aggregation['interpretation'] = sentiment['overall_sentiment'].get('interpretation', 'neutral')
        
        return aggregation
    
    def get_top_movers_sentiment(self, limit: int = 20) -> List[Dict[str, Any]]:
        """
        Get sentiment for top market movers.
        
        Args:
            limit: Number of movers to analyze
            
        Returns:
            List of sentiment data for top movers
        """
        # This would need to be integrated with a screener
        # For now, return empty list - will be implemented with screener
        return []


def main():
    """Example usage of Finnhub client."""
    import os
    
    # Get API key from environment
    api_key = os.getenv('FINNHUB_API_KEY')
    if not api_key:
        print("Please set FINNHUB_API_KEY environment variable")
        return
    
    client = FinnhubClient(api_key)
    
    # Example: Get AAPL company news
    print("=== AAPL Company News ===")
    news = client.get_company_news('AAPL', limit=5)
    for article in news:
        print(f"- {article.get('headline', 'No headline')}")
    
    # Example: Get market news
    print("\n=== Market News ===")
    market_news = client.get_market_news(category='general', limit=5)
    for article in market_news:
        print(f"- {article.get('headline', 'No headline')}")
    
    # Example: Get sentiment
    print("\n=== AAPL Sentiment ===")
    sentiment = client.get_news_sentiment('AAPL')
    if sentiment:
        print(f"Sentiment: {sentiment.get('overall_sentiment', {}).get('interpretation', 'N/A')}")
    
    # Example: Aggregate sentiment
    print("\n=== AAPL Aggregated Sentiment ===")
    aggregated = client.aggregate_sentiment('AAPL', days=7)
    print(f"Score: {aggregated['aggregated_score']}")
    print(f"Interpretation: {aggregated['interpretation']}")


if __name__ == "__main__":
    main()