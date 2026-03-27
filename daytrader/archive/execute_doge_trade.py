#!/usr/bin/env python3
"""Execute a buy order for DOGEUSD based on momentum signal."""

from dotenv import load_dotenv
load_dotenv()  # Load .env file

import os
import asyncio
from broker import AlpacaBroker

async def main():
    # Initialize broker
    print("=== Initializing Alpaca Broker ===")
    broker = AlpacaBroker(paper=True)
    
    # Check account
    print("\n=== Checking Account ===")
    try:
        account = await broker.get_account()
        print(f"Buying Power: ${account['buying_power']:,.2f}")
        print(f"Cash: ${account['cash']:,.2f}")
        print(f"Portfolio Value: ${account['portfolio_value']:,.2f}")
    except Exception as e:
        print(f"Error getting account: {e}")
        return
    
    # Get current positions
    print("\n=== Current Positions ===")
    try:
        positions = await broker.get_positions()
        if positions:
            for pos in positions:
                print(f"{pos['symbol']}: {pos['qty']} @ ${pos['avg_price']:.2f}")
                print(f"  Current Price: ${pos['current_price']:.2f}")
                print(f"  Unrealized P/L: ${pos['unrealized_pl']:.2f} ({pos['unrealized_plpc']*100:.2f}%)")
        else:
            print("No positions")
    except Exception as e:
        print(f"Error getting positions: {e}")
    
    # Check if DOGEUSD is a crypto symbol (should be)
    print(f"\n=== Symbol Check ===")
    print(f"DOGEUSD is crypto: {broker._is_crypto('DOGEUSD')}")
    
    # Get current price for DOGEUSD
    print("\n=== Getting DOGEUSD Price ===")
    try:
        price = await broker.get_current_price('DOGEUSD')
        if price:
            print(f"Current DOGEUSD Price: ${price:,.4f}")
        else:
            print("Could not get DOGEUSD price")
            price = 0.236  # Fallback to my signal price
            print(f"Using fallback price: ${price}")
    except Exception as e:
        print(f"Error getting price: {e}")
        price = 0.236
        print(f"Using fallback price: ${price}")
    
    # Calculate position size
    # Use 10% of buying power for this momentum trade
    position_value = min(account['buying_power'] * 0.10, 1000)  # Max $1000 for safety
    qty = position_value / price
    print(f"\n=== Position Sizing ===")
    print(f"Position Value: ${position_value:,.2f}")
    print(f"Quantity: {qty:,.0f} DOGE")
    
    # Execute buy order
    print("\n=== Placing Buy Order ===")
    try:
        order = await broker.place_market_order('DOGEUSD', 'buy', int(qty))
        print(f"Order ID: {order['id']}")
        print(f"Symbol: {order['symbol']}")
        print(f"Side: {order['side']}")
        print(f"Quantity: {order['qty']}")
        print(f"Status: {order['status']}")
        
        # Wait a moment for order to fill
        await asyncio.sleep(2)
        
        # Check if filled
        orders = await broker.get_orders()
        filled_order = [o for o in orders if o['id'] == order['id']]
        if filled_order:
            print(f"\nOrder filled: {filled_order[0]['filled_qty']} shares")
        
        print("\n=== Trade Plan ===")
        print(f"Entry: ${price:.4f}")
        print(f"Stop Loss: ${price * 0.99:.4f} (1% below entry)")
        print(f"Target 1: ${price * 1.015:.4f} (1.5% profit)")
        print(f"Target 2: ${price * 1.025:.4f} (2.5% profit)")
        print("\nMomentum Signal: Strong buying pressure, RSI 74, above VWAP")
        
    except Exception as e:
        print(f"Error placing order: {e}")
        return
    
    print("\n=== Trade Execution Complete ===")

if __name__ == '__main__':
    asyncio.run(main())