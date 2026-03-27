#!/home/sh0ter/.openclaw/workspace/daytrader/venv/bin/python3
"""
Manual Partial Exit Executor
Executes a partial exit on QQQ (50% of position)
"""

import sys
import os
sys.path.insert(0, '/home/sh0ter/.openclaw/workspace/daytrader')

from config.config import Config
from providers.alpaca import AlpacaProvider

def execute_partial_exit():
    """Execute 50% partial exit on QQQ"""
    print("🎯 Manual Partial Exit: QQQ")
    print("=" * 50)
    
    try:
        # Initialize Alpaca provider
        alpaca = AlpacaProvider()
        
        # Get current position
        positions = alpaca.get_positions()
        qqq_position = None
        
        for pos in positions:
            if pos['symbol'] == 'QQQ':
                qqq_position = pos
                break
        
        if not qqq_position:
            print("❌ No QQQ position found")
            return False
        
        current_qty = float(qqq_position['qty'])
        current_price = float(qqq_position['current_price'])
        market_value = float(qqq_position['market_value'])
        unrealized_pnl = float(qqq_position['unrealized_pl'])
        unrealized_pnl_pct = float(qqq_position['unrealized_plpc']) * 100
        
        print(f"📊 Current QQQ Position:")
        print(f"   Quantity: {current_qty:.6f} shares")
        print(f"   Current Price: ${current_price:.2f}")
        print(f"   Market Value: ${market_value:.2f}")
        print(f"   Unrealized P&L: ${unrealized_pnl:.2f} ({unrealized_pnl_pct:.2f}%)")
        print()
        
        # Calculate 50% to sell
        sell_qty = round(current_qty * 0.5, 6)
        estimated_value = sell_qty * current_price
        
        print(f"🎯 Partial Exit Details:")
        print(f"   Selling: {sell_qty:.6f} shares (50% of position)")
        print(f"   Estimated Value: ${estimated_value:.2f}")
        print()
        
        # Confirm execution
        print("⚠️  About to execute MARKET SELL order for QQQ")
        print("   This will sell 50% of your QQQ position immediately")
        print()
        
        # Execute market sell order
        print("🚀 Executing order...")
        result = alpaca.place_market_order(
            symbol='QQQ',
            side='sell',
            qty=sell_qty
        )
        
        if result and 'id' in result:
            order_id = result['id']
            status = result.get('status', 'unknown')
            filled_qty = result.get('filled_qty', 0)
            filled_avg_price = result.get('filled_avg_price')
            
            print(f"✅ Order Executed Successfully!")
            print(f"   Order ID: {order_id}")
            print(f"   Status: {status}")
            print(f"   Filled Quantity: {filled_qty}")
            if filled_avg_price:
                print(f"   Filled Price: ${float(filled_avg_price):.2f}")
            print()
            
            # Show updated position info
            print("📈 Updated Position (after partial exit):")
            print(f"   Remaining Quantity: {current_qty - float(filled_qty):.6f} shares")
            print(f"   Remaining Value: ${(current_qty - float(filled_qty)) * current_price:.2f}")
            print()
            
            return True
        else:
            print(f"❌ Order Failed: {result}")
            return False
            
    except Exception as e:
        print(f"❌ Exception executing partial exit: {e}")
        import traceback
        traceback.print_exc()
        return False

if __name__ == "__main__":
    success = execute_partial_exit()
    sys.exit(0 if success else 1)