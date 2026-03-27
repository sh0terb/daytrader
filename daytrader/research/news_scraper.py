#!/usr/bin/env python3
"""
DayTrader Researcher - Financial News Web Scraper

Scrapes financial news from Yahoo Finance, Bloomberg, and MarketWatch.
"""

import requests
from bs4 import BeautifulSoup
import json
import time
from datetime import datetime
from typing import List, Dict, Any, Optional
from urllib.parse import urljoin, urlparse
import re
from dataclasses import dataclass, field


@dataclass
class FinancialNewsArticle:
    """Represents a financial news article."""
    title: str
    url: str
    source: str
    published_at: Optional[datetime] = None
    summary: Optional[str] = None
    content: Optional[str] = None
    author: Optional[str] = None
    tickers: List[str] = field(default_factory=list)
    sentiment: Optional[str] = None
    relevance_score: float = 0.0
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary."""
        return {
            'title': self.title,
            'url': self.url,
            'source': self.source,
            'published_at': self.published_at.isoformat() if self.published_at else None,
            'summary': self.summary,
            'content': self.content,
            'author': self.author,
            'tickers': self.tickers,
            'sentiment': self.sentiment,
            'relevance_score': self.relevance_score
        }


class NewsScraper:
    """Scrapes financial news from major financial websites."""
    
    def __init__(self, user_agent: str = None):
        """Initialize the scraper."""
        self.user_agent = user_agent or "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36"
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': self.user_agent,
            'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8',
            'Accept-Language': 'en-US,en;q=0.5',
            'Accept-Encoding': 'gzip, deflate',
            'Connection': 'keep-alive',
            'Upgrade-Insecure-Requests': '1',
        })
        
        # Rate limiting (requests per second)
        self.rate_limit = 1.0  # 1 request per second
        self.last_request_time = 0
    
    def _rate_limit_wait(self):
        """Wait to respect rate limits."""
        current_time = time.time()
        time_since_last = current_time - self.last_request_time
        if time_since_last < self.rate_limit:
            time.sleep(self.rate_limit - time_since_last)
        self.last_request_time = time.time()
    
    def _make_request(self, url: str, timeout: int = 10) -> Optional[requests.Response]:
        """Make HTTP request with error handling."""
        try:
            self._rate_limit_wait()
            response = self.session.get(url, timeout=timeout)
            response.raise_for_status()
            return response
        except requests.RequestException as e:
            print(f"Error fetching {url}: {e}")
            return None
    
    def _clean_text(self, text: str) -> str:
        """Clean and normalize text."""
        if not text:
            return ""
        # Remove extra whitespace
        text = re.sub(r'\s+', ' ', text.strip())
        # Remove special characters but keep basic punctuation
        text = re.sub(r'[^\w\s\-.,!?;:()"\'&$%]', '', text)
        return text.strip()
    
    def _extract_article_content(self, soup: BeautifulSoup, selectors: Dict[str, str]) -> Dict[str, str]:
        """Extract article content using CSS selectors."""
        content = {
            'title': '',
            'content': '',
            'author': '',
            'timestamp': '',
            'url': ''
        }
        
        try:
            # Extract title
            if 'title' in selectors:
                title_elem = soup.select_one(selectors['title'])
                if title_elem:
                    content['title'] = self._clean_text(title_elem.get_text())
            
            # Extract content
            if 'content' in selectors:
                content_elem = soup.select_one(selectors['content'])
                if content_elem:
                    # Remove script and style tags
                    for script in content_elem(["script", "style"]):
                        script.decompose()
                    content['content'] = self._clean_text(content_elem.get_text())
            
            # Extract author
            if 'author' in selectors:
                author_elem = soup.select_one(selectors['author'])
                if author_elem:
                    content['author'] = self._clean_text(author_elem.get_text())
            
            # Extract timestamp
            if 'timestamp' in selectors:
                time_elem = soup.select_one(selectors['timestamp'])
                if time_elem:
                    content['timestamp'] = self._clean_text(time_elem.get_text())
        
        except Exception as e:
            print(f"Error extracting article content: {e}")
        
        return content
    
    def scrape_yahoo_finance(self, ticker: str = None, max_articles: int = 10) -> List[Dict[str, Any]]:
        """
        Scrape news from Yahoo Finance.
        
        Args:
            ticker: Specific ticker to search for, or None for general market news
            max_articles: Maximum number of articles to return
            
        Returns:
            List of news articles
        """
        articles = []
        
        try:
            if ticker:
                # Ticker-specific news
                url = f"https://finance.yahoo.com/quote/{ticker}/news"
            else:
                # General market news
                url = "https://finance.yahoo.com/news"
            
            response = self._make_request(url)
            if not response:
                return articles
            
            soup = BeautifulSoup(response.content, 'html.parser')
            
            # Find news articles
            # Yahoo Finance uses different structures, try multiple selectors
            article_selectors = [
                'li.js-stream-content',
                'div.js-stream-content',
                'div.news-item',
                'article'
            ]
            
            news_items = []
            for selector in article_selectors:
                items = soup.select(selector)
                if items:
                    news_items = items
                    break
            
            for item in news_items[:max_articles]:
                try:
                    article = {}
                    
                    # Extract title
                    title_elem = item.select_one('h3, h2, a')
                    if title_elem:
                        article['title'] = self._clean_text(title_elem.get_text())
                        
                        # Get URL if it's a link
                        if title_elem.name == 'a':
                            article['url'] = urljoin(url, title_elem.get('href', ''))
                        else:
                            link_elem = item.select_one('a')
                            if link_elem:
                                article['url'] = urljoin(url, link_elem.get('href', ''))
                    
                    # Extract summary
                    summary_elem = item.select_one('p', class_=lambda x: x and 'summary' in x.lower())
                    if summary_elem:
                        article['summary'] = self._clean_text(summary_elem.get_text())
                    
                    # Extract timestamp
                    time_elem = item.select_one('time, span[class*="time"], div[class*="time"]')
                    if time_elem:
                        article['timestamp'] = self._clean_text(time_elem.get_text())
                    
                    # Extract source if available
                    source_elem = item.select_one('span[class*="source"], div[class*="source"]')
                    if source_elem:
                        article['source'] = self._clean_text(source_elem.get_text())
                    else:
                        article['source'] = 'Yahoo Finance'
                    
                    # Add ticker context if provided
                    if ticker:
                        article['tickers'] = [ticker.upper()]
                    
                    if article.get('title'):
                        articles.append(article)
                
                except Exception as e:
                    print(f"Error parsing Yahoo article: {e}")
                    continue
        
        except Exception as e:
            print(f"Error scraping Yahoo Finance: {e}")
        
        return articles
    
    def scrape_bloomberg(self, max_articles: int = 10) -> List[Dict[str, Any]]:
        """
        Scrape news from Bloomberg Markets.
        
        Args:
            max_articles: Maximum number of articles to return
            
        Returns:
            List of news articles
        """
        articles = []
        
        try:
            url = "https://www.bloomberg.com/markets"
            response = self._make_request(url)
            if not response:
                return articles
            
            soup = BeautifulSoup(response.content, 'html.parser')
            
            # Bloomberg uses article tags or specific classes
            article_selectors = [
                'article',
                'div.story-item',
                'div.article-item',
                'a.headline'
            ]
            
            news_items = []
            for selector in article_selectors:
                items = soup.select(selector)
                if items:
                    news_items = items
                    break
            
            for item in news_items[:max_articles]:
                try:
                    article = {}
                    
                    # Extract title
                    title_elem = item.select_one('h3, h2, .headline')
                    if not title_elem:
                        title_elem = item if item.name == 'a' else None
                    
                    if title_elem:
                        article['title'] = self._clean_text(title_elem.get_text())
                        
                        # Get URL
                        if item.name == 'a':
                            article['url'] = urljoin(url, item.get('href', ''))
                        else:
                            link_elem = item.select_one('a')
                            if link_elem:
                                article['url'] = urljoin(url, link_elem.get('href', ''))
                    
                    # Extract summary
                    summary_elem = item.select_one('p, .summary')
                    if summary_elem:
                        article['summary'] = self._clean_text(summary_elem.get_text())
                    
                    # Extract timestamp
                    time_elem = item.select_one('time, .timestamp, .published-at')
                    if time_elem:
                        article['timestamp'] = self._clean_text(time_elem.get_text())
                    
                    article['source'] = 'Bloomberg'
                    
                    if article.get('title'):
                        articles.append(article)
                
                except Exception as e:
                    print(f"Error parsing Bloomberg article: {e}")
                    continue
        
        except Exception as e:
            print(f"Error scraping Bloomberg: {e}")
        
        return articles
    
    def scrape_marketwatch(self, ticker: str = None, max_articles: int = 10) -> List[Dict[str, Any]]:
        """
        Scrape news from MarketWatch.
        
        Args:
            ticker: Specific ticker to search for, or None for general market news
            max_articles: Maximum number of articles to return
            
        Returns:
            List of news articles
        """
        articles = []
        
        try:
            if ticker:
                # Ticker-specific news
                url = f"https://www.marketwatch.com/investing/stock/{ticker.lower()}"
            else:
                # General market news
                url = "https://www.marketwatch.com/latest-news"
            
            response = self._make_request(url)
            if not response:
                return articles
            
            soup = BeautifulSoup(response.content, 'html.parser')
            
            # MarketWatch uses article tags with specific classes
            article_selectors = [
                'article.article',
                'div.article__content',
                'li.article',
                'div.element--article'
            ]
            
            news_items = []
            for selector in article_selectors:
                items = soup.select(selector)
                if items:
                    news_items = items
                    break
            
            for item in news_items[:max_articles]:
                try:
                    article = {}
                    
                    # Extract title
                    title_elem = item.select_one('h3, h2, a.link--external')
                    if title_elem:
                        article['title'] = self._clean_text(title_elem.get_text())
                        
                        # Get URL
                        if title_elem.name == 'a':
                            article['url'] = urljoin(url, title_elem.get('href', ''))
                        else:
                            link_elem = item.select_one('a')
                            if link_elem:
                                article['url'] = urljoin(url, link_elem.get('href', ''))
                    
                    # Extract summary
                    summary_elem = item.select_one('p')
                    if summary_elem:
                        article['summary'] = self._clean_text(summary_elem.get_text())
                    
                    # Extract timestamp
                    time_elem = item.select_one('time, span.timestamp')
                    if time_elem:
                        article['timestamp'] = self._clean_text(time_elem.get_text())
                    
                    article['source'] = 'MarketWatch'
                    
                    # Add ticker context if provided
                    if ticker:
                        article['tickers'] = [ticker.upper()]
                    
                    if article.get('title'):
                        articles.append(article)
                
                except Exception as e:
                    print(f"Error parsing MarketWatch article: {e}")
                    continue
        
        except Exception as e:
            print(f"Error scraping MarketWatch: {e}")
        
        return articles
    
    def scrape_all_sources(self, ticker: str = None, max_per_source: int = 10) -> Dict[str, List[Dict[str, Any]]]:
        """
        Scrape news from all sources.
        
        Args:
            ticker: Specific ticker to search for
            max_per_source: Maximum articles per source
            
        Returns:
            Dictionary with source names as keys and article lists as values
        """
        results = {}
        
        print(f"Scraping Yahoo Finance for {ticker or 'general news'}...")
        results['yahoo'] = self.scrape_yahoo_finance(ticker, max_per_source)
        
        print(f"Scraping Bloomberg for general news...")
        results['bloomberg'] = self.scrape_bloomberg(max_per_source)
        
        print(f"Scraping MarketWatch for {ticker or 'general news'}...")
        results['marketwatch'] = self.scrape_marketwatch(ticker, max_per_source)
        
        # Total articles found
        total = sum(len(articles) for articles in results.values())
        print(f"Found {total} articles across all sources")
        
        return results
    
    def deduplicate_articles(self, articles: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Remove duplicate articles based on title similarity."""
        seen_titles = set()
        unique_articles = []
        
        for article in articles:
            title = article.get('title', '').lower().strip()
            if title and title not in seen_titles:
                seen_titles.add(title)
                unique_articles.append(article)
        
        return unique_articles
    
    def filter_by_ticker(self, articles: List[Dict[str, Any]], ticker: str) -> List[Dict[str, Any]]:
        """Filter articles that mention a specific ticker."""
        filtered = []
        ticker_upper = ticker.upper()
        
        for article in articles:
            # Check if ticker is in the title
            title = article.get('title', '').upper()
            if ticker_upper in title:
                filtered.append(article)
                continue
            
            # Check if ticker is in tickers list
            tickers = article.get('tickers', [])
            if ticker_upper in [t.upper() for t in tickers]:
                filtered.append(article)
        
        return filtered


def main():
    """Example usage of the news scraper."""
    scraper = NewsScraper()
    
    # Scrape general market news
    print("\n=== Scraping General Market News ===")
    all_news = scraper.scrape_all_sources(max_per_source=5)
    
    for source, articles in all_news.items():
        print(f"\n{source.upper()} - {len(articles)} articles:")
        for article in articles[:3]:  # Show first 3
            print(f"  - {article.get('title', 'No title')}")
    
    # Scrape ticker-specific news
    print("\n=== Scraping AAPL News ===")
    aapl_news = scraper.scrape_all_sources(ticker="AAPL", max_per_source=3)
    
    for source, articles in aapl_news.items():
        print(f"\n{source.upper()} - {len(articles)} articles:")
        for article in articles:
            print(f"  - {article.get('title', 'No title')}")


if __name__ == "__main__":
    main()