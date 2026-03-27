#!/usr/bin/env python3
"""
Trading Execution Script
Handles crypto and stock trades based on generated signals
"""

import json
import sys
import os
from datetime import datetime

# Add parent directory to path for imports
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from config import TRADING_CONFIG
from risk_manager import RiskManager

class TradingExecutor:
    def __init__(self):
        self.risk_manager = RiskManager()
        self.state_dir = "state"
        
    def log_trade(self, symbol, action, amount, reason, status="EXECUTED"):
        """Log trade execution to file"""
        log_entry = {
            "timestamp": datetime.utcnow().isoformat(),
            "symbol": symbol,
            "action": action,
            "amount": amount,
            "reason": reason,
            "status": status
        }
        
        log_file = f"{self.state_dir}/trade_log.json"
        
        # Read existing logs
        try:
            with open(log_file, 'r') as f:
                logs = json.load(f)
        except (FileNotFoundError, json.JSONDecodeError):
            logs = {"trades": []}
        
        # Add new log entry
        logs["trades"].append(log_entry)
        
        # Write back to file
        with open(log_file, 'w') as f:
            json.dump(logs, f, indent=2)
        
        print(f"✓ Trade logged: {action} {amount}% {symbol} - {reason}")
        
    def execute_partial_exit(self, symbol, percentage, reason):
        """Execute a partial exit on a position"""
        print(f"Executing PARTIAL_EXIT: {symbol} - {percentage}%")
        
        # Load current state
        state_file = f"{self.state_dir}/current_state.json"
        try:
            with open(state_file, 'r') as f:
                state = json.load(f)
        except FileNotFoundError:
            print(f"❌ Error: current_state.json not found")
            return False
        
        # Find the position
        position = None
        for pos in state.get("positions", []):
            if pos.get("symbol") == symbol:
                position = pos
                break
        
        if not position:
            print(f"❌ Error: Position {symbol} not found")
            return False
        
        # Calculate exit amount
        current_size = float(position.get("position_size_usd", 0))
        exit_amount = current_size * (percentage / 100)
        
        print(f"  Current position: ${current_size:.2f}")
        print(f"  Exiting: ${exit_amount:.2f} ({percentage}%)")
        
        # Update position size
        new_size = current_size - exit_amount
        position["position_size_usd"] = new_size
        
        # Update buying power
        state["buying_power"] = state.get("buying_power", 0) + exit_amount
        
        print(f"  New position size: ${new_size:.2f}")
        print(f"  New buying power: ${state['buying_power']:.2f}")
        
        # Save updated state
        with open(state_file, 'w') as f:
            json.dump(state, f, indent=2)
        
        # Log the trade
        self.log_trade(symbol, "PARTIAL_EXIT", percentage, reason)
        
        return True
    
    def execute_exit(self, symbol, reason):
        """Execute a full exit on a position"""
        print(f"Executing EXIT: {symbol} (full position)")
        
        # Load current state
        state_file = f"{self.state_dir}/current_state.json"
        try:
            with open(state_file, 'r') as f:
                state = json.load(f)
        except FileNotFoundError:
            print(f"❌ Error: current_state.json not found")
            return False
        
        # Find the position
        position = None
        for pos in state.get("positions", []):
            if pos.get("symbol") == symbol:
                position = pos
                break
        
        if not position:
            print(f"❌ Error: Position {symbol} not found")
            return False
        
        # Get position details
        current_size = float(position.get("position_size_usd", 0))
        current_pnl = float(position.get("unrealized_pnl_percent", 0))
        
        print(f"  Current position: ${current_size:.2f}")
        print(f"  Current P&L: {current_pnl:.2f}%")
        
        # Update buying power
        exit_value = current_size  # Simplified - in reality would be market value
        state["buying_power"] = state.get("buying_power", 0) + exit_value
        
        # Remove position from state
        state["positions"] = [p for p in state["positions"] if p["symbol"] != symbol]
        
        print(f"  Position closed, buying power: ${state['buying_power']:.2f}")
        
        # Save updated state
        with open(state_file, 'w') as f:
            json.dump(state, f, indent=2)
        
        # Log the trade
        self.log_trade(symbol, "EXIT", 100, reason)
        
        return True
    
    def execute_long(self, symbol, percentage, reason):
        """Execute a new long position"""
        print(f"Executing LONG: {symbol} - {percentage}% of equity")
        
        # Load current state
        state_file = f"{self.state_dir}/current_state.json"
        try:
            with open(state_file, 'r') as f:
                state = json.load(f)
        except FileNotFoundError:
            print(f"❌ Error: current_state.json not found")
            return False
        
        # Get available equity
        equity = float(state.get("equity", 0))
        buying_power = float(state.get("buying_power", 0))
        
        # Calculate position size
        position_size = equity * (percentage / 100)
        
        # Check if enough buying power
        if position_size > buying_power:
            print(f"⚠️  Warning: Not enough buying power (${buying_power:.2f}) for ${position_size:.2f} position")
            print(f"   Adjusting to maximum available: ${buying_power:.2f}")
            position_size = buying_power
        
        print(f"  Equity: ${equity:.2f}")
        print(f"  Buying power: ${buying_power:.2f}")
        print(f"  Position size: ${position_size:.2f} ({percentage}%)")
        
        # Check risk limits
        if not self.risk_manager.can_open_position(symbol, position_size):
            print(f"❌ Risk manager blocked position {symbol}")
            return False
        
        # Create new position
        new_position = {
            "symbol": symbol,
            "position_size_usd": position_size,
            "unrealized_pnl_percent": 0.0,
            "momentum_15m": 0.0,  # Would be fetched in real trading
            "momentum_1h": 0.0,
            "asset_type": "crypto" if "USD" in symbol else "stock"
        }
        
        # Add to positions
        if "positions" not in state:
            state["positions"] = []
        state["positions"].append(new_position)
        
        # Update buying power
        state["buying_power"] = buying_power - position_size
        
        print(f"  New position added. Remaining buying power: ${state['buying_power']:.2f}")
        
        # Save updated state
        with open(state_file, 'w') as f:
            json.dump(state, f, indent=2)
        
        # Log the trade
        self.log_trade(symbol, "LONG", percentage, reason)
        
        return True
    
    def execute_call(self, symbol, percentage, reason):
        """Execute a call option purchase"""
        print(f"Executing CALL: {symbol} - {percentage}% of equity")
        
        # For simulation, treat options similarly to equity but mark as option
        success = self.execute_long(f"{symbol}_CALL", percentage, reason)
        
        if success:
            self.log_trade(symbol, "CALL", percentage, reason)
        
        return success
    
    def execute_put(self, symbol, percentage, reason):
        """Execute a put option purchase"""
        print(f"Executing PUT: {symbol} - {percentage}% of equity")
        
        # For simulation, treat options similarly to equity but mark as option
        success = self.execute_long(f"{symbol}_PUT", percentage, reason)
        
        if success:
            self.log_trade(symbol, "PUT", percentage, reason)
        
        return success


def main():
    """Main execution function"""
    import argparse
    
    parser = argparse.ArgumentParser(description='Execute trading signals')
    parser.add_argument('--action', required=True, 
                       choices=['PARTIAL_EXIT', 'EXIT', 'LONG', 'CALL', 'PUT'],
                       help='Action to execute')
    parser.add_argument('--symbol', required=True, help='Trading symbol')
    parser.add_argument('--amount', type=float, help='Amount/percentage')
    parser.add_argument('--reason', required=True, help='Reason for trade')
    
    args = parser.parse_args()
    
    executor = TradingExecutor()
    
    try:
        if args.action == 'PARTIAL_EXIT':
            if args.amount is None:
                print("❌ Error: --amount required for PARTIAL_EXIT")
                sys.exit(1)
            success = executor.execute_partial_exit(args.symbol, args.amount, args.reason)
        
        elif args.action == 'EXIT':
            success = executor.execute_exit(args.symbol, args.reason)
        
        elif args.action in ['LONG', 'CALL', 'PUT']:
            if args.amount is None:
                print("❌ Error: --amount required for LONG/CALL/PUT")
                sys.exit(1)
            
            if args.action == 'LONG':
                success = executor.execute_long(args.symbol, args.amount, args.reason)
            elif args.action == 'CALL':
                success = executor.execute_call(args.symbol, args.amount, args.reason)
            elif args.action == 'PUT':
                success = executor.execute_put(args.symbol, args.amount, args.reason)
        
        if success:
            print(f"✅ Trade executed successfully: {args.action} {args.symbol}")
            sys.exit(0)
        else:
            print(f"❌ Trade execution failed: {args.action} {args.symbol}")
            sys.exit(1)
            
    except Exception as e:
        print(f"❌ Exception during trade execution: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)


if __name__ == "__main__":
    main()