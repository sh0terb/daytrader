#!/usr/bin/env python3
"""
Basic Trading Example
Demonstrates how to use the Alpaca trading functions programmatically
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from alpaca_trader import AlpacaTrader

def main():
    # Initialize trader (paper trading by default)
    trader = AlpacaTrader(paper=True)
    
    print("=== Basic Trading Example ===\n")
    
    # 1. Get account information
    print("1. Account Information:")
    account = trader.get_account_info()
    if account:
        print(f"   Status: {account.status}")
        print(f"   Cash: ${account.cash:,.2f}")
        print(f"   Buying Power: ${account.buying_power:,.2f}")
        print(f"   Portfolio Value: ${account.portfolio_value:,.2f}")
    print()
    
    # 2. Get current positions
    print("2. Current Positions:")
    positions = trader.get_positions()
    if positions:
        for position in positions:
            print(f"   {position.symbol}: {position.qty} shares @ ${float(position.avg_entry_price):.2f}")
            print(f"     Current: ${float(position.current_price):.2f} | P&L: ${float(position.unrealized_pl):.2f}")
    else:
        print("   No positions found")
    print()
    
    # 3. Get market data
    print("3. Market Data (AAPL):")
    try:
        from alpaca.data.requests import StockLatestQuoteRequest
        from alpaca.data.timeframe import TimeFrame
        
        # Get latest quote
        quote_request = StockLatestQuoteRequest(symbol_or_symbols="AAPL")
        quotes = trader.data_client.get_stock_latest_quote(quote_request)
        
        if "AAPL" in quotes:
            aapl_quote = quotes["AAPL"]
            print(f"   Bid: ${aapl_quote.bid_price:.2f}")
            print(f"   Ask: ${aapl_quote.ask_price:.2f}")
    except Exception as e:
        print(f"   Error getting market data: {e}")
    print()
    
    # 4. Place a test order (uncomment to actually place orders)
    """
    print("4. Placing Test Order:")
    try:
        order = trader.place_order(
            symbol="AAPL",
            side="buy",
            qty=1,
            order_type="market",
            time_in_force="day"
        )
        if order:
            print(f"   Order placed: {order.id}")
            print(f"   Status: {order.status}")
            print(f"   Symbol: {order.symbol}")
            print(f"   Side: {order.side}")
            print(f"   Qty: {order.qty}")
    except Exception as e:
        print(f"   Error placing order: {e}")
    print()
    """
    
    # 5. Get recent orders
    print("4. Recent Orders:")
    orders = trader.get_orders(status="all", limit=5)
    if orders:
        for order in orders[:5]:  # Show last 5 orders
            print(f"   {order.symbol} {order.side} {order.qty}")
            print(f"     Status: {order.status} | Type: {order.order_type}")
            if order.filled_qty and float(order.filled_qty) > 0:
                print(f"     Filled: {order.filled_qty} @ ${float(order.filled_avg_price):.2f}")
    else:
        print("   No recent orders")
    print()
    
    print("=== Example Complete ===")

if __name__ == "__main__":
    main()