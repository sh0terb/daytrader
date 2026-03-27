#!/usr/bin/env python3
"""
Risk Management Module
Handles risk limits, circuit breakers, and position sizing
"""

import json
import os
from datetime import datetime


class RiskManager:
    def __init__(self):
        self.config_file = "config/risk_config.json"
        self.state_dir = "state"
        self.load_config()
    
    def load_config(self):
        """Load risk configuration"""
        try:
            with open(self.config_file, 'r') as f:
                self.config = json.load(f)
        except (FileNotFoundError, json.JSONDecodeError):
            # Default risk configuration
            self.config = {
                "daily_loss_limit_percent": 5.0,
                "position_size_limit_percent": 10.0,
                "max_positions": 8,
                "circuit_breakers": {
                    "GREEN": {"max_position_size": 10.0, "max_positions": 8},
                    "YELLOW": {"max_position_size": 5.0, "max_positions": 5},
                    "RED": {"max_position_size": 2.0, "max_positions": 2}
                }
            }
            
            # Ensure config directory exists
            os.makedirs(os.path.dirname(self.config_file), exist_ok=True)
            
            with open(self.config_file, 'w') as f:
                json.dump(self.config, f, indent=2)
    
    def get_circuit_breaker(self):
        """Get current circuit breaker status"""
        # Load current state
        state_file = f"{self.state_dir}/current_state.json"
        try:
            with open(state_file, 'r') as f:
                state = json.load(f)
        except (FileNotFoundError, json.JSONDecodeError):
            return "GREEN"  # Default if no state
        
        # Calculate daily P&L
        daily_pnl = float(state.get("daily_pnl_percent", 0))
        
        # Determine circuit breaker based on daily P&L
        if daily_pnl <= -5.0:
            return "RED"
        elif daily_pnl <= -2.0:
            return "YELLOW"
        else:
            return "GREEN"
    
    def can_open_position(self, symbol, position_size):
        """Check if a new position can be opened"""
        # Load current state
        state_file = f"{self.state_dir}/current_state.json"
        try:
            with open(state_file, 'r') as f:
                state = json.load(f)
        except (FileNotFoundError, json.JSONDecodeError):
            print("❌ Error: current_state.json not found")
            return False
        
        # Get circuit breaker limits
        cb_status = self.get_circuit_breaker()
        cb_limits = self.config["circuit_breakers"][cb_status]
        
        # Check position size limit
        equity = float(state.get("equity", 0))
        max_position_size = equity * (cb_limits["max_position_size"] / 100)
        
        if position_size > max_position_size:
            print(f"⚠️  Circuit breaker {cb_status}: Position size ${position_size:.2f} exceeds limit ${max_position_size:.2f}")
            return False
        
        # Check number of positions
        positions = state.get("positions", [])
        if len(positions) >= cb_limits["max_positions"]:
            print(f"⚠️  Circuit breaker {cb_status}: Already at max positions ({cb_limits['max_positions']})")
            return False
        
        # Check if already have position in this symbol
        for pos in positions:
            if pos.get("symbol") == symbol:
                print(f"⚠️  Already have position in {symbol}")
                return False
        
        # Check daily loss limit
        daily_pnl = float(state.get("daily_pnl_percent", 0))
        if daily_pnl <= -self.config["daily_loss_limit_percent"]:
            print(f"❌ Daily loss limit reached: {daily_pnl:.2f}%")
            return False
        
        print(f"✅ Risk check passed (Circuit breaker: {cb_status})")
        return True
    
    def update_daily_pnl(self):
        """Update daily P&L calculation"""
        # Load current state
        state_file = f"{self.state_dir}/current_state.json"
        try:
            with open(state_file, 'r') as f:
                state = json.load(f)
        except (FileNotFoundError, json.JSONDecodeError):
            return
        
        # Calculate total unrealized P&L
        positions = state.get("positions", [])
        total_pnl = 0
        
        for pos in positions:
            total_pnl += float(pos.get("unrealized_pnl_percent", 0))
        
        # Update daily P&L (simplified - in reality would track daily changes)
        state["daily_pnl_percent"] = total_pnl
        
        # Save updated state
        with open(state_file, 'w') as f:
            json.dump(state, f, indent=2)
        
        # Check if circuit breaker triggered
        cb_status = self.get_circuit_breaker()
        print(f"📊 Daily P&L: {total_pnl:.2f}% | Circuit breaker: {cb_status}")
    
    def get_position_suggestion(self):
        """Get position size suggestion based on current conditions"""
        cb_status = self.get_circuit_breaker()
        cb_limits = self.config["circuit_breakers"][cb_status]
        
        return {
            "circuit_breaker": cb_status,
            "max_position_size_percent": cb_limits["max_position_size"],
            "max_positions": cb_limits["max_positions"]
        }