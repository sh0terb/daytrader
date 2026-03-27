#!/usr/bin/env python3
"""
Real-time stock data fetcher using yfinance.
Fetches current quotes and intraday data for configured symbols.
"""

import json
import yfinance as yf
from datetime import datetime, timedelta
from pathlib import Path


def fetch_symbol_data(symbol: str) -> dict:
    """Fetch comprehensive data for a single symbol."""
    try:
        ticker = yf.Ticker(symbol)
        info = ticker.info
        hist = ticker.history(period="5d", interval="1h")
        intraday = ticker.history(period="1d", interval="5m")
        
        # Get basic info from ticker.info
        data = {
            "symbol": symbol,
            "timestamp": datetime.now().isoformat(),
            "current_price": float(info.get('currentPrice', 0) or 0),
            "previous_close": float(info.get('previousClose', 0) or 0),
            "day_high": float(info.get('dayHigh', 0) or 0),
            "day_low": float(info.get('dayLow', 0) or 0),
            "volume": int(info.get('volume', 0) or 0),
            "market_cap": int(info.get('marketCap', 0) or 0),
            "fifty_two_week_high": float(info.get('fiftyTwoWeekHigh', 0) or 0),
            "fifty_two_week_low": float(info.get('fiftyTwoWeekLow', 0) or 0),
            "day_change_pct": 0.0,
            "recent_history": [],
            "today_intraday": []
        }
        
        # Calculate day change %
        if data["previous_close"] > 0:
            data["day_change_pct"] = ((data["current_price"] - data["previous_close"]) 
                                       / data["previous_close"]) * 100
        
        # Convert history to list format
        if not hist.empty:
            for idx, row in hist.iterrows():
                data["recent_history"].append({
                    "Datetime": str(idx),
                    "Open": float(row["Open"]),
                    "High": float(row["High"]),
                    "Low": float(row["Low"]),
                    "Close": float(row["Close"]),
                    "Volume": int(row["Volume"]),
                    "Dividends": float(row.get("Dividends", 0)),
                    "Stock Splits": float(row.get("Stock Splits", 0))
                })
        
        # Convert intraday to list format
        if not intraday.empty:
            for idx, row in intraday.iterrows():
                data["today_intraday"].append({
                    "Datetime": str(idx),
                    "Open": float(row["Open"]),
                    "High": float(row["High"]),
                    "Low": float(row["Low"]),
                    "Close": float(row["Close"]),
                    "Volume": int(row["Volume"]),
                    "Dividends": float(row.get("Dividends", 0)),
                    "Stock Splits": float(row.get("Stock Splits", 0))
                })
        
        return data
        
    except Exception as e:
        print(f"Error fetching {symbol}: {e}")
        import traceback
        traceback.print_exc()
        return None


def fetch_all_symbols(symbols: list = None) -> dict:
    """Fetch data for all configured symbols."""
    if symbols is None:
        symbols = ["TSLA", "NVDA", "MSFT"]
    
    result = {}
    for symbol in symbols:
        print(f"Fetching {symbol}...")
        data = fetch_symbol_data(symbol)
        if data:
            result[symbol] = data
            print(f"  {symbol}: ${data['current_price']:.2f} ({data['day_change_pct']:.2f}%)")
        else:
            print(f"  Failed to fetch {symbol}")
    
    return result


def save_to_file(data: dict, filepath: str = None):
    """Save fetched data to JSON file."""
    if filepath is None:
        filepath = Path(__file__).parent / "current_stock_data.json"
    
    with open(filepath, 'w') as f:
        json.dump(data, f, indent=2)
    
    print(f"\nData saved to {filepath}")


def main():
    """Main entry point."""
    print("=" * 50)
    print("Real-Time Stock Data Fetcher")
    print("=" * 50)
    
    # Fetch data
    data = fetch_all_symbols()
    
    if data:
        # Save to file
        save_to_file(data)
        
        # Print summary
        print("\n" + "=" * 50)
        print("Summary:")
        for symbol, d in data.items():
            print(f"  {symbol}: ${d['current_price']:.2f} | "
                  f"Change: {d['day_change_pct']:.2f}% | "
                  f"Volume: {d['volume']:,}")
    else:
        print("Failed to fetch any data!")
        return 1
    
    return 0


if __name__ == "__main__":
    exit(main())
