#!/usr/bin/env python3
"""
Post-Mortem Trade Reflector
Monitors Alpaca for closed sell/exit orders, calculates P&L,
and writes a reflection log for the quant agent to learn from.
"""

import os
import sys
import json
from datetime import datetime, timezone, timedelta
from pathlib import Path
from dotenv import load_dotenv

load_dotenv('/home/sh0ter/.openclaw/workspace/daytrader/.env')

from alpaca.trading.client import TradingClient
from alpaca.trading.requests import GetOrdersRequest
from alpaca.trading.enums import OrderStatus, QueryOrderStatus, OrderSide

STATE_DIR = Path('/home/sh0ter/.openclaw/workspace/daytrader/state')
LOG_FILE = STATE_DIR / 'reflection_log.md'

class PostMortemReflector:
    def __init__(self):
        self.client = TradingClient(
            os.getenv('ALPACA_API_KEY'),
            os.getenv('ALPACA_SECRET_KEY'),
            paper=True
        )
        # Keep the last 50 reflections max so we don't blow up the context window
        self.max_history = 50

    def get_recently_closed_positions(self):
        """Fetch closed orders from the last 24 hours."""
        now = datetime.now(timezone.utc)
        start_time = now - timedelta(hours=24)
        
        request = GetOrdersRequest(
            status=QueryOrderStatus.CLOSED,
            side=OrderSide.SELL,
            after=start_time,
            limit=100
        )
        
        try:
            orders = self.client.get_orders(request)
            return orders
        except Exception as e:
            print(f"Error fetching orders from Alpaca: {e}")
            return []

    def get_entry_price(self, symbol, current_time):
        """Try to fetch the closest buy order to determine actual entry price."""
        start_time = current_time - timedelta(days=7) # Look back a week for the buy
        request = GetOrdersRequest(
            status=QueryOrderStatus.CLOSED,
            side=OrderSide.BUY,
            symbols=[symbol],
            after=start_time,
            limit=1
        )
        try:
            buy_orders = self.client.get_orders(request)
            if buy_orders and buy_orders[0].filled_avg_price:
                return float(buy_orders[0].filled_avg_price)
        except:
            pass
        return None

    def generate_reflection(self, order):
        """Analyze a filled sell order and generate a reflection string."""
        if order.status != OrderStatus.FILLED:
            return None
            
        symbol = order.symbol
        exit_price = float(order.filled_avg_price) if order.filled_avg_price else 0.0
        qty = float(order.filled_qty)
        filled_at = order.filled_at
        
        if exit_price == 0:
            return None
            
        entry_price = self.get_entry_price(symbol, filled_at)
        if not entry_price:
            return None
            
        pnl_pct = ((exit_price - entry_price) / entry_price) * 100
        result = "WIN" if pnl_pct > 0 else "LOSS"
        
        return f"- **{symbol}** ({result}): Closed out at **${exit_price:.4f}** (Entry: **${entry_price:.4f}**). Total Return: **{pnl_pct:+.2f}%**. Reason: Check your past assumptions on this asset. If you were highly confident internally before taking this trade, you must discount that confidence layer going forward if it was a LOSS, or reinforce it if it was a WIN."

    def run(self):
        orders = self.get_recently_closed_positions()
        
        if not orders:
            print("No new closed sell orders found in the last 24hrs.")
            return

        # Load existing reflections to avoid duplicates
        existing_reflections = []
        if LOG_FILE.exists():
            with open(LOG_FILE, 'r') as f:
                content = f.read()
                if "### Trade History" in content:
                    existing_reflections = [line.strip() for line in content.split("### Trade History\n")[1].split('\n') if line.strip().startswith('- **')]

        new_reflections = []
        # Sort oldest first so recent is at top of log
        orders.sort(key=lambda x: x.filled_at)
        
        for order in orders:
            reflection = self.generate_reflection(order)
            if reflection and reflection not in existing_reflections:
                new_reflections.append(reflection)
                print(f"Generated new reflection: {reflection}")

        if not new_reflections:
            print("No new unique reflections generated.")
            return

        # Prepend new reflections
        all_reflections = new_reflections + existing_reflections
        
        # Trim to max history
        all_reflections = all_reflections[:self.max_history]

        output = "# Post-Trade Reflection Log\n\n"
        output += "> **SYSTEM PROMPT TO QUANT AGENT:** Here is the unvarnished truth of your past trade performance. You MUST review these recent closures before executing any new signals for these specific assets. If an asset is consistently showing LOSSes despite your high confidence, your technical or momentum analysis is flawed for its current market regime. Adjust your sizing or skip the trade.\n\n"
        output += "### Trade History\n"
        output += "\n".join(all_reflections)
        output += "\n"

        LOG_FILE.write_text(output)
        print(f"Updated {LOG_FILE} with {len(new_reflections)} new insights.")

if __name__ == '__main__':
    reflector = PostMortemReflector()
    reflector.run()
