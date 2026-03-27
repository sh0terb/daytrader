#!/usr/bin/env python3
"""
Research Agent - Market Research and News Analysis
Handles market news analysis, sentiment analysis, and market intelligence
"""

import os
import sys
import json
import time
import logging
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Tuple
import pytz
import yaml
import requests
from urllib.parse import urlencode

# Add parent directory to path for imports
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from config.config import Config
from core.news_feed import NewsFeed
from core.sentiment_analyzer import SentimentAnalyzer
from core.market_intelligence import MarketIntelligence
from core.logger import setup_logger

class ResearchAgent:
    def __init__(self, config_path: str = "config/config.yaml"):
        self.config = Config(config_path)
        self.logger = setup_logger("research_agent", "logs/research.log")
        
        # Initialize components
        self.news_feed = NewsFeed(self.config)
        self.sentiment_analyzer = SentimentAnalyzer(self.config)
        self.market_intelligence = MarketIntelligence(self.config)
        
        # Agent state
        self.is_running = False
        self.news_cache = {}
        self.sentiment_cache = {}
        self.earnings_calendar = {}
        self.economic_events = {}
        
        self.logger.info("Research Agent initialized")
    
    def start(self):
        """Start the research agent"""
        self.is_running = True
        self.logger.info("Starting Research Agent...")
        
        # Load cached data
        self.load_cache()
        
        # Main research loop
        try:
            while self.is_running:
                self.research_loop()
                time.sleep(10)  # Run research every 10 seconds
        except KeyboardInterrupt:
            self.logger.info("Shutdown requested")
        except Exception as e:
            self.logger.error(f"Error in research loop: {e}")
        finally:
            self.stop()
    
    def research_loop(self):
        """Main research loop"""
        try:
            # Fetch latest news
            self.fetch_news()
            
            # Analyze sentiment
            self.analyze_sentiment()
            
            # Gather market intelligence
            self.gather_market_intelligence()
            
            # Check for market moving events
            self.check_market_events()
            
            # Generate research reports
            self.generate_research_reports()
            
            # Log status periodically
            if datetime.now().second % 60 == 0:
                self.log_status()
                
        except Exception as e:
            self.logger.error(f"Error in research loop: {e}")
    
    def fetch_news(self):
        """Fetch latest market news"""
        try:
            current_time = datetime.now()
            
            # Fetch news for each tracked symbol
            for symbol in self.config.get("research.news_symbols", ["SPY", "QQQ", "AAPL", "TSLA", "NVDA"]):
                news = self.news_feed.get_news(symbol, limit=20)
                
                if news:
                    # Cache the news
                    if symbol not in self.news_cache:
                        self.news_cache[symbol] = []
                    
                    # Add new news items
                    for item in news:
                        # Check if already cached
                        exists = any(n.get("id") == item.get("id") for n in self.news_cache[symbol])
                        if not exists:
                            self.news_cache[symbol].append({
                                "id": item.get("id"),
                                "title": item.get("title"),
                                "summary": item.get("summary"),
                                "source": item.get("source"),
                                "published_at": item.get("published_at"),
                                "url": item.get("url"),
                                "cached_at": current_time.isoformat()
                            })
                    
                    # Keep only recent news (last 24 hours)
                    cutoff_time = current_time - timedelta(hours=24)
                    self.news_cache[symbol] = [
                        n for n in self.news_cache[symbol]
                        if datetime.fromisoformat(n["cached_at"]) > cutoff_time
                    ]
            
            # Save news cache
            self.save_news_cache()
            
        except Exception as e:
            self.logger.error(f"Error fetching news: {e}")
    
    def save_news_cache(self):
        """Save news cache to file"""
        try:
            with open("data/news_cache.json", "w") as f:
                json.dump(self.news_cache, f, indent=2)
        except Exception as e:
            self.logger.error(f"Error saving news cache: {e}")
    
    def analyze_sentiment(self):
        """Analyze sentiment of news and social media"""
        try:
            current_time = datetime.now()
            
            for symbol, news_items in self.news_cache.items():
                if not news_items:
                    continue
                
                # Analyze sentiment for each news item
                sentiments = []
                for item in news_items[:10]:  # Analyze last 10 items
                    text = f"{item['title']} {item.get('summary', '')}"
                    sentiment = self.sentiment_analyzer.analyze(text)
                    
                    if sentiment:
                        sentiments.append(sentiment)
                
                if sentiments:
                    # Calculate aggregate sentiment
                    avg_sentiment = sum(s['compound'] for s in sentiments) / len(sentiments)
                    sentiment_strength = sum(s['pos'] + s['neg'] for s in sentiments) / len(sentiments)
                    
                    # Cache sentiment
                    if symbol not in self.sentiment_cache:
                        self.sentiment_cache[symbol] = []
                    
                    self.sentiment_cache[symbol].append({
                        "timestamp": current_time.isoformat(),
                        "sentiment": avg_sentiment,
                        "strength": sentiment_strength,
                        "sample_size": len(sentiments)
                    })
                    
                    # Keep only last 100 sentiment readings
                    if len(self.sentiment_cache[symbol]) > 100:
                        self.sentiment_cache[symbol] = self.sentiment_cache[symbol][-100:]
            
            # Save sentiment cache
            self.save_sentiment_cache()
            
        except Exception as e:
            self.logger.error(f"Error analyzing sentiment: {e}")
    
    def save_sentiment_cache(self):
        """Save sentiment cache to file"""
        try:
            with open("data/sentiment_cache.json", "w") as f:
                json.dump(self.sentiment_cache, f, indent=2)
        except Exception as e:
            self.logger.error(f"Error saving sentiment cache: {e}")
    
    def gather_market_intelligence(self):
        """Gather market intelligence data"""
        try:
            intelligence = {}
            
            # Get options flow data
            options_flow = self.market_intelligence.get_options_flow()
            if options_flow:
                intelligence["options_flow"] = options_flow
            
            # Get institutional activity
            institutional_activity = self.market_intelligence.get_institutional_activity()
            if institutional_activity:
                intelligence["institutional_activity"] = institutional_activity
            
            # Get dark pool data
            dark_pool_data = self.market_intelligence.get_dark_pool_data()
            if dark_pool_data:
                intelligence["dark_pool_data"] = dark_pool_data
            
            # Get short interest data
            short_interest = self.market_intelligence.get_short_interest()
            if short_interest:
                intelligence["short_interest"] = short_interest
            
            # Save intelligence report
            if intelligence:
                with open("data/market_intelligence.json", "w") as f:
                    json.dump(intelligence, f, indent=2)
            
        except Exception as e:
            self.logger.error(f"Error gathering market intelligence: {e}")
    
    def check_market_events(self):
        """Check for upcoming market moving events"""
        try:
            current_time = datetime.now()
            
            # Check earnings calendar (update daily)
            if current_time.hour == 9 and current_time.minute < 10:
                earnings = self.market_intelligence.get_earnings_calendar()
                if earnings:
                    self.earnings_calendar = earnings
                    with open("data/earnings_calendar.json", "w") as f:
                        json.dump(earnings, f, indent=2)
            
            # Check economic events (update hourly)
            if current_time.minute < 10:
                economic_events = self.market_intelligence.get_economic_events()
                if economic_events:
                    self.economic_events = economic_events
                    with open("data/economic_events.json", "w") as f:
                        json.dump(economic_events, f, indent=2)
            
        except Exception as e:
            self.logger.error(f"Error checking market events: {e}")
    
    def generate_research_reports(self):
        """Generate research reports"""
        try:
            current_time = datetime.now()
            
            # Generate hourly sentiment report
            if current_time.minute == 0:
                self.generate_sentiment_report()
            
            # Generate daily intelligence report
            if current_time.hour == 16 and current_time.minute == 0:  # 4 PM
                self.generate_daily_intelligence_report()
            
        except Exception as e:
            self.logger.error(f"Error generating research reports: {e}")
    
    def generate_sentiment_report(self):
        """Generate sentiment report"""
        try:
            report = {
                "timestamp": datetime.now().isoformat(),
                "market_sentiment": {},
                "top_headlines": []
            }
            
            # Aggregate sentiment by symbol
            for symbol, sentiments in self.sentiment_cache.items():
                if sentiments:
                    recent_sentiments = sentiments[-10:]  # Last 10 readings
                    avg_sentiment = sum(s['sentiment'] for s in recent_sentiments) / len(recent_sentiments)
                    
                    report["market_sentiment"][symbol] = {
                        "sentiment": avg_sentiment,
                        "trend": "IMPROVING" if len(recent_sentiments) > 1 and recent_sentiments[-1]['sentiment'] > recent_sentiments[-2]['sentiment'] else "DECLINING"
                    }
            
            # Get top headlines
            all_news = []
            for symbol, news_items in self.news_cache.items():
                for item in news_items[:3]:  # Top 3 per symbol
                    all_news.append({
                        "symbol": symbol,
                        "title": item['title'],
                        "source": item['source'],
                        "published_at": item['published_at']
                    })
            
            # Sort by time and take top 10
            all_news.sort(key=lambda x: x['published_at'], reverse=True)
            report["top_headlines"] = all_news[:10]
            
            # Save report
            with open("data/sentiment_report.json", "w") as f:
                json.dump(report, f, indent=2)
            
            self.logger.info("Generated sentiment report")
            
        except Exception as e:
            self.logger.error(f"Error generating sentiment report: {e}")
    
    def generate_daily_intelligence_report(self):
        """Generate daily intelligence report"""
        try:
            report = {
                "timestamp": datetime.now().isoformat(),
                "options_flow_summary": {},
                "institutional_activity": {},
                "dark_pool_summary": {},
                "market_moving_events": []
            }
            
            # Load intelligence data
            intelligence_file = "data/market_intelligence.json"
            if os.path.exists(intelligence_file):
                with open(intelligence_file, 'r') as f:
                    intelligence = json.load(f)
                
                # Summarize options flow
                if "options_flow" in intelligence:
                    flow = intelligence["options_flow"]
                    report["options_flow_summary"] = {
                        "total_volume": sum(f.get("volume", 0) for f in flow),
                        "call_put_ratio": sum(f.get("call_volume", 0) for f in flow) / max(1, sum(f.get("put_volume", 0) for f in flow)),
                        "unusual_activity": [f for f in flow if f.get("unusual", False)][:10]
                    }
            
            # Add earnings and economic events
            if self.earnings_calendar:
                report["market_moving_events"].extend(self.earnings_calendar[:5])
            
            if self.economic_events:
                report["market_moving_events"].extend(self.economic_events[:5])
            
            # Save report
            with open("data/daily_intelligence_report.json", "w") as f:
                json.dump(report, f, indent=2)
            
            self.logger.info("Generated daily intelligence report")
            
        except Exception as e:
            self.logger.error(f"Error generating daily intelligence report: {e}")
    
    def load_cache(self):
        """Load cached data"""
        try:
            # Load news cache
            if os.path.exists("data/news_cache.json"):
                with open("data/news_cache.json", 'r') as f:
                    self.news_cache = json.load(f)
            
            # Load sentiment cache
            if os.path.exists("data/sentiment_cache.json"):
                with open("data/sentiment_cache.json", 'r') as f:
                    self.sentiment_cache = json.load(f)
            
            # Load earnings calendar
            if os.path.exists("data/earnings_calendar.json"):
                with open("data/earnings_calendar.json", 'r') as f:
                    self.earnings_calendar = json.load(f)
            
            # Load economic events
            if os.path.exists("data/economic_events.json"):
                with open("data/economic_events.json", 'r') as f:
                    self.economic_events = json.load(f)
            
            self.logger.info("Cache loaded successfully")
            
        except Exception as e:
            self.logger.error(f"Error loading cache: {e}")")
    
    def log_status(self):
        """Log current status"""
        try:
            status = {
                "timestamp": datetime.now().isoformat(),
                "news_items": sum(len(items) for items in self.news_cache.values()),
                "sentiment_tracked": len(self.sentiment_cache),
                "market_events": len(self.earnings_calendar) + len(self.economic_events)
            }
            
            self.logger.info(f"Status: {json.dumps(status)}")
            
            # Save to status file for dashboard
            with open("data/research_status.json", "w") as f:
                json.dump(status, f, indent=2)
                
        except Exception as e:
            self.logger.error(f"Error logging status: {e}")
    
    def stop(self):
        """Stop the research agent"""
        self.is_running = False
        self.logger.info("Research Agent stopped")

def main():
    """Main entry point"""
    try:
        # Create data directory if it doesn't exist
        os.makedirs("data", exist_ok=True)
        os.makedirs("logs", exist_ok=True)
        
        # Initialize and start the research agent
        agent = ResearchAgent()
        agent.start()
        
    except Exception as e:
        print(f"Fatal error: {e}")
        sys.exit(1)

if __name__ == "__main__":
    main()