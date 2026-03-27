#!/usr/bin/env python3
"""
Check and manage open orders
Provides an interactive way to view and cancel open orders
"""

import sys
import os
sys.path.insert(0, '/home/sh0ter/.openclaw/workspace/daytrader')

from alpaca_trader import AlpacaTrader
import json
from datetime import datetime
import pytz

def display_order(order):
    """Display a single order in a readable format"""
    order_id = order.get('id', 'N/A')
    symbol = order.get('symbol', 'N/A')
    side = order.get('side', 'N/A')
    qty = order.get('qty', '0')
    filled_qty = order.get('filled_qty', '0')
    order_type = order.get('type', 'N/A')
    status = order.get('status', 'N/A')
    
    # Get price information
    if order_type == 'limit':
        price = f"${order.get('limit_price', 'N/A')}"
    elif order_type == 'stop':
        price = f"Stop: ${order.get('stop_price', 'N/A')}"
    else:
        price = "Market"
    
    # Format time
    submitted_at = order.get('submitted_at', '')
    if submitted_at:
        try:
            # Convert to EST
            utc_time = datetime.fromisoformat(submitted_at.replace('Z', '+00:00'))
            est_time = utc_time.astimezone(pytz.timezone('US/Eastern'))
            time_str = est_time.strftime('%Y-%m-%d %I:%M:%S %p EST')
        except:
            time_str = submitted_at
    else:
        time_str = 'N/A'
    
    print(f"  Order ID: {order_id[:16]}...")
    print(f"  Symbol: {symbol} | Side: {side.upper()} | Qty: {filled_qty}/{qty}")
    print(f"  Type: {order_type} | Price: {price} | Status: {status}")
    print(f"  Submitted: {time_str}")
    print()

def main():
    print("🔍 Checking Open Orders")
    print("=" * 50)
    
    # Initialize trader (using paper trading by default)
    try:
        trader = AlpacaTrader(paper=True)
    except ValueError as e:
        print(f"❌ Error: {e}")
        return
    
    # Check open orders
    success, orders = trader.check_order_status()
    
    if not success:
        print("❌ Failed to retrieve open orders")
        return
    
    if not orders:
        print("✅ No open orders found")
        return
    
    # Display orders
    print(f"📋 Found {len(orders)} open order(s):\n")
    
    for i, order in enumerate(orders, 1):
        print(f"{i}. {'='*45}")
        display_order(order)
    
    # Ask user what to do
    print("\n" + "=" * 50)
    print("What would you like to do?")
    print("1. Cancel a specific order")
    print("2. Cancel ALL orders")
    print("3. Exit without canceling")
    
    choice = input("\nEnter your choice (1-3): ").strip()
    
    if choice == '3':
        print("\n👋 Exiting without making any changes")
        return
    
    elif choice == '2':
        confirm = input("\n⚠️  Are you sure you want to cancel ALL orders? (yes/no): ").strip().lower()
        if confirm == 'yes':
            print("\n❌ Canceling all orders...")
            if trader.cancel_all_orders():
                print("✅ All orders have been cancelled successfully")
            else:
                print("❌ Failed to cancel all orders")
        else:
            print("\n✅ Cancelation aborted")
    
    elif choice == '1':
        # Show orders with numbers for selection
        print("\n📋 Select an order to cancel:\n")
        for i, order in enumerate(orders, 1):
            print(f"{i}. {order.get('symbol', 'N/A')} - {order.get('side', 'N/A')} "
                  f"{order.get('qty', '0')} shares - Status: {order.get('status', 'N/A')}")
        
        try:
            order_num = int(input("\nEnter the order number to cancel (0 to exit): ").strip())
            if order_num == 0:
                print("\n✅ Exiting without canceling")
                return
            
            if 1 <= order_num <= len(orders):
                selected_order = orders[order_num - 1]
                order_id = selected_order.get('id')
                symbol = selected_order.get('symbol', 'N/A')
                
                confirm = input(f"\n⚠️  Cancel {selected_order.get('side', 'N/A')} order for {symbol}? (yes/no): ").strip().lower()
                
                if confirm == 'yes':
                    print(f"\n❌ Canceling order {order_id[:16]}...")
                    if trader.cancel_order(order_id):
                        print(f"✅ Order for {symbol} has been cancelled successfully")
                    else:
                        print(f"❌ Failed to cancel order for {symbol}")
                else:
                    print("\n✅ Cancelation aborted")
            else:
                print("\n❌ Invalid order number")
        except ValueError:
            print("\n❌ Invalid input. Please enter a number.")
    
    else:
        print("\n❌ Invalid choice")

if __name__ == "__main__":
    main()