#!/usr/bin/env python3
"""
Simple Moving Average Crossover Strategy Example
This demonstrates a basic trading strategy using Alpaca API
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from alpaca_trader import AlpacaTrader
from collections import deque
import time
from datetime import datetime, timedelta

def get_moving_average(trader, symbol, period=20):
    """Calculate simple moving average for the given period"""
    try:
        from alpaca.data.requests import StockBarsRequest
        from alpaca.data.timeframe import TimeFrame
        
        # Get historical data
        end_time = datetime.now()
        start_time = end_time - timedelta(days=period + 5)  # Extra days for safety
        
        request = StockBarsRequest(
            symbol_or_symbols=symbol,
            timeframe=TimeFrame.Day,
            start=start_time,
            end=end_time
        )
        
        bars = trader.data_client.get_stock_bars(request)
        
        if symbol not in bars.data:
            return None
        
        # Calculate SMA
        closing_prices = [bar.close for bar in bars.data[symbol]][-period:]
        
        if len(closing_prices) < period:
            return None
            
        return sum(closing_prices) / len(closing_prices)
        
    except Exception as e:
        print(f"Error calculating MA: {e}")
        return None

def get_current_price(trader, symbol):
    """Get current market price"""
    try:
        from alpaca.data.requests import StockLatestQuoteRequest
        
        quote_request = StockLatestQuoteRequest(symbol_or_symbols=symbol)
        quotes = trader.data_client.get_stock_latest_quote(quote_request)
        
        if symbol in quotes:
            # Use midpoint of bid/ask
            return (quotes[symbol].bid_price + quotes[symbol].ask_price) / 2
        return None
    except Exception as e:
        print(f"Error getting current price: {e}")
        return None

def main():
    # Initialize trader (paper trading by default)
    trader = AlpacaTrader(paper=True)
    
    print("=== Moving Average Crossover Strategy ===\n")
    
    # Strategy parameters
    symbol = "AAPL"
    short_ma_period = 5
    long_ma_period = 20
    position_size = 10  # Number of shares
    
    print(f"Symbol: {symbol}")
    print(f"Short MA: {short_ma_period} days")
    print(f"Long MA: {long_ma_period} days")
    print(f"Position Size: {position_size} shares")
    print()
    
    # Check account
    account = trader.get_account_info()
    if not account:
        print("Failed to get account info")
        return
    
    print(f"Account Status: {account.status}")
    print(f"Cash: ${float(account.cash):,.2f}")
    print(f"Buying Power: ${float(account.buying_power):,.2f}")
    print()
    
    # Get current position
    current_position = 0
    positions = trader.get_positions()
    for pos in positions:
        if pos.symbol == symbol:
            current_position = int(pos.qty)
            break
    
    print(f"Current position in {symbol}: {current_position} shares")
    print()
    
    # Calculate moving averages
    print("Calculating moving averages...")
    short_ma = get_moving_average(trader, symbol, short_ma_period)
    long_ma = get_moving_average(trader, symbol, long_ma_period)
    current_price = get_current_price(trader, symbol)
    
    if not all([short_ma, long_ma, current_price]):
        print("Failed to get required data")
        return
    
    print(f"Current Price: ${current_price:.2f}")
    print(f"Short MA ({short_ma_period}): ${short_ma:.2f}")
    print(f"Long MA ({long_ma_period}): ${long_ma:.2f}")
    print()
    
    # Generate signal
    signal = None
    if short_ma > long_ma and current_position == 0:
        signal = "BUY"
        reason = f"Short MA (${short_ma:.2f}) crossed above Long MA (${long_ma:.2f})"
    elif short_ma < long_ma and current_position > 0:
        signal = "SELL"
        reason = f"Short MA (${short_ma:.2f}) crossed below Long MA (${long_ma:.2f})"
    else:
        print("No trade signal generated")
        if short_ma > long_ma:
            print("Signal: HOLD (bullish trend)")
        else:
            print("Signal: STAY FLAT (bearish trend)")
        return
    
    print(f"TRADE SIGNAL: {signal}")
    print(f"Reason: {reason}")
    print()
    
    # Execute trade (uncomment to actually trade)
    """
    if signal == "BUY":
        print(f"Placing BUY order for {position_size} shares of {symbol}...")
        order = trader.place_order(
            symbol=symbol,
            side="buy",
            qty=position_size,
            order_type="market",
            time_in_force="day"
        )
        if order:
            print(f"Order placed successfully: {order.id}")
        else:
            print("Failed to place order")
    
    elif signal == "SELL":
        print(f"Placing SELL order for {current_position} shares of {symbol}...")
        order = trader.place_order(
            symbol=symbol,
            side="sell",
            qty=current_position,
            order_type="market",
            time_in_force="day"
        )
        if order:
            print(f"Order placed successfully: {order.id}")
        else:
            print("Failed to place order")
    """
    
    print("\n=== Strategy Execution Complete ===")
    print("Note: This is a demonstration. Uncomment the trade execution section to enable live trading.")

if __name__ == "__main__":
    main()