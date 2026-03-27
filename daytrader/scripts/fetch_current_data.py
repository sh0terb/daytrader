#!/usr/bin/env python3
"""
Fetch current market data for TSLA, NVDA, and MSFT
"""
import yfinance as yf
import json
from datetime import datetime

def fetch_stock_data(symbol):
    """Fetch current data for a stock symbol"""
    try:
        ticker = yf.Ticker(symbol)
        
        # Get current price and basic info
        info = ticker.info
        
        # Get recent history for technical analysis
        hist = ticker.history(period="5d", interval="1h")
        
        # Get today's data
        today_hist = ticker.history(period="1d", interval="5m")
        
        return {
            'symbol': symbol,
            'timestamp': datetime.now().isoformat(),
            'current_price': info.get('currentPrice', info.get('regularMarketPrice', 0)),
            'previous_close': info.get('previousClose', 0),
            'day_high': info.get('dayHigh', 0),
            'day_low': info.get('dayLow', 0),
            'volume': info.get('volume', 0),
            'market_cap': info.get('marketCap', 0),
            'fifty_two_week_high': info.get('fiftyTwoWeekHigh', 0),
            'fifty_two_week_low': info.get('fiftyTwoWeekLow', 0),
            'day_change_pct': ((info.get('currentPrice', 0) - info.get('previousClose', 0)) / info.get('previousClose', 1)) * 100 if info.get('previousClose') else 0,
            'recent_history': hist.reset_index().to_dict('records') if not hist.empty else [],
            'today_intraday': today_hist.reset_index().to_dict('records') if not today_hist.empty else []
        }
    except Exception as e:
        print(f"Error fetching data for {symbol}: {e}")
        return None

def main():
    symbols = ['TSLA', 'NVDA', 'MSFT']
    results = {}
    
    for symbol in symbols:
        print(f"Fetching data for {symbol}...")
        data = fetch_stock_data(symbol)
        if data:
            results[symbol] = data
            print(f"✓ {symbol}: ${data['current_price']:.2f} ({data['day_change_pct']:.2f}%)")
        else:
            print(f"✗ Failed to fetch {symbol}")
    
    # Save to file
    with open('/home/sh0ter/.openclaw/workspace/daytrader/data/current_stock_data.json', 'w') as f:
        json.dump(results, f, indent=2, default=str)
    
    print(f"\nData saved for {len(results)} symbols")
    return results

if __name__ == "__main__":
    main()