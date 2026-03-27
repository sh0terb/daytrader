#!/usr/bin/env python3
"""
Real-Time Stock Monitor for QQQ, NVDA, TSLA
Fetches live data using yfinance library
"""

import yfinance as yf
import pandas as pd
from datetime import datetime, timedelta
import json
import time

class StockMonitor:
    def __init__(self, tickers):
        self.tickers = tickers
        self.data = {}
    
    def fetch_data(self):
        """Fetch current stock data for all tickers"""
        results = {}
        
        for ticker in self.tickers:
            try:
                stock = yf.Ticker(ticker)
                info = stock.info
                hist = stock.history(period="1d", interval="1m")
                
                if not hist.empty:
                    current_price = hist['Close'].iloc[-1]
                    previous_close = info.get('previousClose', hist['Close'].iloc[0])
                    day_high = hist['High'].max()
                    day_low = hist['Low'].min()
                    volume = hist['Volume'].sum()
                else:
                    current_price = info.get('currentPrice', 0)
                    previous_close = info.get('previousClose', 0)
                    day_high = info.get('dayHigh', 0)
                    day_low = info.get('dayLow', 0)
                    volume = info.get('volume', 0)
                
                change = current_price - previous_close
                change_percent = (change / previous_close * 100) if previous_close else 0
                
                results[ticker] = {
                    'symbol': ticker,
                    'name': info.get('longName', ticker),
                    'current_price': round(current_price, 2),
                    'previous_close': round(previous_close, 2),
                    'change': round(change, 2),
                    'change_percent': round(change_percent, 2),
                    'day_high': round(day_high, 2),
                    'day_low': round(day_low, 2),
                    'volume': f"{volume:,}",
                    'market_cap': f"{info.get('marketCap', 0):,}",
                    'timestamp': datetime.now().strftime('%Y-%m-%d %H:%M:%S')
                }
                
            except Exception as e:
                print(f"Error fetching {ticker}: {e}")
                results[ticker] = {'error': str(e)}
        
        self.data = results
        return results
    
    def display_summary(self):
        """Display formatted stock summary"""
        print("=" * 80)
        print("REAL-TIME STOCK MONITOR")
        print(f"Updated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        print("=" * 80)
        
        for ticker, stock in self.data.items():
            if 'error' in stock:
                print(f"\n{ticker}: Error - {stock['error']}")
                continue
            
            color = "\033[92m" if stock['change'] >= 0 else "\033[91m"  # Green/Red
            reset = "\033[0m"
            
            print(f"\n{ticker} - {stock['name']}")
            print(f"  Price: ${stock['current_price']:.2f}")
            print(f"  Change: {color}{stock['change']:+.2f} ({stock['change_percent']:+.2f}%){reset}")
            print(f"  Day Range: ${stock['day_low']:.2f} - ${stock['day_high']:.2f}")
            print(f"  Volume: {stock['volume']}")
            print(f"  Market Cap: ${stock['market_cap']}")
        
        print("\n" + "=" * 80)
    
    def save_to_json(self, filename='stock_data.json'):
        """Save data to JSON file"""
        with open(filename, 'w') as f:
            json.dump(self.data, f, indent=2)
        print(f"\nData saved to {filename}")
    
    def get_technical_indicators(self, ticker):
        """Get technical indicators for a stock"""
        try:
            stock = yf.Ticker(ticker)
            hist = stock.history(period="1mo", interval="1d")
            
            if hist.empty:
                return None
            
            # Simple moving averages
            hist['SMA_20'] = hist['Close'].rolling(window=20).mean()
            hist['SMA_50'] = hist['Close'].rolling(window=50).mean()
            
            current_price = hist['Close'].iloc[-1]
            sma_20 = hist['SMA_20'].iloc[-1]
            sma_50 = hist['SMA_50'].iloc[-1]
            
            return {
                'current_price': round(current_price, 2),
                'sma_20': round(sma_20, 2),
                'sma_50': round(sma_50, 2),
                'above_sma_20': current_price > sma_20,
                'above_sma_50': current_price > sma_50
            }
        except:
            return None


def main():
    # Define the stocks to monitor
    tickers = ['QQQ', 'NVDA', 'TSLA']
    
    # Initialize monitor
    monitor = StockMonitor(tickers)
    
    print("Fetching stock data...")
    monitor.fetch_data()
    monitor.display_summary()
    monitor.save_to_json()
    
    # Get technical indicators
    print("\n" + "=" * 80)
    print("TECHNICAL INDICATORS (20 & 50-day SMA)")
    print("=" * 80)
    
    for ticker in tickers:
        indicators = monitor.get_technical_indicators(ticker)
        if indicators:
            print(f"\n{ticker}:")
            print(f"  Current: ${indicators['current_price']}")
            print(f"  SMA 20: ${indicators['sma_20']}")
            print(f"  SMA 50: ${indicators['sma_50']}")
            print(f"  Above SMA 20: {'✓' if indicators['above_sma_20'] else '✗'}")
            print(f"  Above SMA 50: {'✓' if indicators['above_sma_50'] else '✗'}")
    
    # Optional: Set up continuous monitoring
    print("\n" + "=" * 80)
    print("Press Ctrl+C to stop continuous monitoring")
    print("=" * 80)
    
    try:
        while True:
            time.sleep(60)  # Wait 60 seconds
            print(f"\n\n[{datetime.now().strftime('%H:%M:%S')}] Refreshing data...")
            monitor.fetch_data()
            monitor.display_summary()
    except KeyboardInterrupt:
        print("\n\nMonitoring stopped.")


if __name__ == "__main__":
    # First, install required library
    import subprocess
    import sys
    
    try:
        import yfinance
    except ImportError:
        print("Installing yfinance library...")
        subprocess.check_call([sys.executable, "-m", "pip", "install", "yfinance"])
        import yfinance
    
    main()