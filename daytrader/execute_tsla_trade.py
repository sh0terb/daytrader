#!/usr/bin/env python3
"""
Execute TSLA Trade
BUY 100 shares at $259.50
Stop Loss: $257.50
Target: $262.50
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from alpaca_trader import AlpacaTrader

def main():
    print("=" * 60)
    print("📊 TSLA TRADE EXECUTION")
    print("=" * 60)
    
    # Trade parameters
    SYMBOL = "TSLA"
    QUANTITY = 100
    ENTRY_PRICE = 259.50
    STOP_PRICE = 257.50
    TARGET_PRICE = 262.50
    
    # Risk calculations
    risk_per_share = ENTRY_PRICE - STOP_PRICE
    total_risk = risk_per_share * QUANTITY
    reward_per_share = TARGET_PRICE - ENTRY_PRICE
    total_reward = reward_per_share * QUANTITY
    rrr = reward_per_share / risk_per_share if risk_per_share > 0 else 0
    
    print(f"\n📋 TRADE SETUP:")
    print(f"  Symbol: {SYMBOL}")
    print(f"  Side: BUY")
    print(f"  Quantity: {QUANTITY} shares")
    print(f"  Entry Price: ${ENTRY_PRICE:.2f}")
    print(f"  Stop Loss: ${STOP_PRICE:.2f}")
    print(f"  Target: ${TARGET_PRICE:.2f}")
    print(f"\n💰 RISK METRICS:")
    print(f"  Risk per share: ${risk_per_share:.2f}")
    print(f"  Total Risk: ${total_risk:.2f}")
    print(f"  Reward per share: ${reward_per_share:.2f}")
    print(f"  Total Reward: ${total_reward:.2f}")
    print(f"  Risk/Reward Ratio: {rrr:.2f}")
    print("=" * 60)
    
    # Initialize trader (paper trading by default)
    print("\n🔌 Connecting to Alpaca (Paper Trading)...")
    trader = AlpacaTrader(paper=True)
    
    # Place the BUY order (limit order at entry price)
    print(f"\n📤 Placing LIMIT BUY order for {QUANTITY} {SYMBOL} at ${ENTRY_PRICE:.2f}...")
    
    success, order_id, order_data = trader.place_order(
        symbol=SYMBOL,
        side="buy",
        quantity=QUANTITY,
        order_type="limit",
        limit_price=ENTRY_PRICE,
        time_in_force="day",
        extended_hours=False
    )
    
    if success and order_id:
        print(f"✅ Order submitted successfully!")
        print(f"   Order ID: {order_id}")
        print(f"   Status: {order_data.get('status', 'unknown')}")
        
        # Note about stop loss and target
        print(f"\n⚠️  STOP LOSS & TARGET:")
        print(f"   Alpaca doesn't support OCO (One-Cancels-Other) orders directly.")
        print(f"   You'll need to manually place:")
        print(f"   - Stop Loss: SELL STOP at ${STOP_PRICE:.2f}")
        print(f"   - Target: SELL LIMIT at ${TARGET_PRICE:.2f}")
        print(f"\n   Or use the trading_engine.py for automated stop/target management.")
        
        # Save trade info to state file
        import json
        from datetime import datetime
        trade_info = {
            "symbol": SYMBOL,
            "side": "buy",
            "quantity": QUANTITY,
            "entry_price": ENTRY_PRICE,
            "stop_loss": STOP_PRICE,
            "target": TARGET_PRICE,
            "order_id": order_id,
            "timestamp": datetime.now().isoformat(),
            "status": "pending"
        }
        
        state_file = '/home/sh0ter/.openclaw/workspace/daytrader/state/active_trades.json'
        os.makedirs(os.path.dirname(state_file), exist_ok=True)
        
        # Load existing trades or create new list
        trades = []
        if os.path.exists(state_file):
            try:
                with open(state_file, 'r') as f:
                    trades = json.load(f)
            except:
                pass
        
        trades.append(trade_info)
        with open(state_file, 'w') as f:
            json.dump(trades, f, indent=2)
        
        print(f"\n💾 Trade info saved to {state_file}")
        
    else:
        print(f"❌ Order failed!")
        print(f"   Error: {order_data}")
        return 1
    
    print("\n" + "=" * 60)
    print("Trade execution complete!")
    print("=" * 60)
    return 0

if __name__ == "__main__":
    sys.exit(main())
