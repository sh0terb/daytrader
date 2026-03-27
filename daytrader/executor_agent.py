#!/usr/bin/env python3
"""
Executor Agent - Day Trading Execution System
Handles trade execution, position management, and risk control
"""

import os
import sys
import json
import time
import logging
from datetime import datetime
from typing import Dict, List, Optional, Tuple
import pytz
import yaml

# Add parent directory to path for imports
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from config.config import Config
from core.broker import Broker
from core.portfolio import Portfolio
from core.risk_manager import RiskManager
from core.data_feed import DataFeed
from core.logger import setup_logger

class ExecutorAgent:
    def __init__(self, config_path: str = "config/config.yaml"):
        self.config = Config(config_path)
        self.logger = setup_logger("executor_agent", "logs/executor.log")
        
        # Initialize components
        self.broker = Broker(self.config)
        self.portfolio = Portfolio(self.config)
        self.risk_manager = RiskManager(self.config)
        self.data_feed = DataFeed(self.config)
        
        # Agent state
        self.is_running = False
        self.open_orders = {}
        self.positions = {}
        self.daily_pnl = 0.0
        self.daily_trades = 0
        
        self.logger.info("Executor Agent initialized")
    
    def start(self):
        """Start the executor agent"""
        self.is_running = True
        self.logger.info("Starting Executor Agent...")
        
        # Load existing state
        self.load_state()
        
        # Connect to broker
        if not self.broker.connect():
            self.logger.error("Failed to connect to broker")
            return False
        
        self.logger.info("Connected to broker successfully")
        
        # Main execution loop
        try:
            while self.is_running:
                self.execution_loop()
                time.sleep(1)  # Check every second
        except KeyboardInterrupt:
            self.logger.info("Shutdown requested")
        except Exception as e:
            self.logger.error(f"Error in execution loop: {e}")
        finally:
            self.stop()
    
    def execution_loop(self):
        """Main execution loop"""
        try:
            # Update portfolio and positions
            self.update_portfolio()
            
            # Check for pending orders from trading queue
            self.check_trading_queue()
            
            # Monitor and manage existing positions
            self.manage_positions()
            
            # Update risk metrics
            self.update_risk_metrics()
            
            # Log status periodically
            if datetime.now().second % 30 == 0:
                self.log_status()
                
        except Exception as e:
            self.logger.error(f"Error in execution loop: {e}")
    
    def check_trading_queue(self):
        """Check for new trading signals from the queue"""
        queue_file = "data/trading_queue.json"
        if not os.path.exists(queue_file):
            return
        
        try:
            with open(queue_file, 'r') as f:
                queue_data = json.load(f)
            
            pending_orders = queue_data.get("pending_orders", [])
            if not pending_orders:
                return
            
            self.logger.info(f"Found {len(pending_orders)} pending orders")
            
            # Process each order
            processed_orders = []
            for order in pending_orders:
                if self.process_order(order):
                    processed_orders.append(order)
                else:
                    self.logger.warning(f"Failed to process order: {order}")
            
            # Remove processed orders from queue
            if processed_orders:
                remaining_orders = [o for o in pending_orders if o not in processed_orders]
                queue_data["pending_orders"] = remaining_orders
                
                with open(queue_file, 'w') as f:
                    json.dump(queue_data, f, indent=2)
                    
        except Exception as e:
            self.logger.error(f"Error checking trading queue: {e}")
    
    def process_order(self, order: Dict) -> bool:
        """Process a trading order"""
        try:
            symbol = order.get("symbol")
            action = order.get("action")  # BUY/SELL
            quantity = order.get("quantity")
            order_type = order.get("order_type", "MARKET")
            price = order.get("price")
            
            if not all([symbol, action, quantity]):
                self.logger.error("Invalid order: missing required fields")
                return False
            
            # Validate with risk manager
            if not self.risk_manager.validate_trade(symbol, action, quantity, price):
                self.logger.warning(f"Trade failed risk check: {order}")
                return False
            
            # Execute the order
            order_id = self.broker.place_order(
                symbol=symbol,
                action=action,
                quantity=quantity,
                order_type=order_type,
                price=price
            )
            
            if order_id:
                self.logger.info(f"Order placed successfully: {order_id} - {action} {quantity} {symbol}")
                self.open_orders[order_id] = {
                    "symbol": symbol,
                    "action": action,
                    "quantity": quantity,
                    "order_type": order_type,
                    "price": price,
                    "timestamp": datetime.now(),
                    "status": "SUBMITTED"
                }
                self.daily_trades += 1
                return True
            else:
                self.logger.error(f"Failed to place order: {order}")
                return False
                
        except Exception as e:
            self.logger.error(f"Error processing order: {e}")
            return False
    
    def manage_positions(self):
        """Monitor and manage open positions"""
        try:
            positions = self.broker.get_positions()
            
            for position in positions:
                symbol = position["symbol"]
                current_price = self.data_feed.get_current_price(symbol)
                
                if not current_price:
                    continue
                
                # Check for stop loss / take profit
                action = self.risk_manager.check_exit_rules(position, current_price)
                
                if action:
                    self.logger.info(f"Exit signal for {symbol}: {action}")
                    self.execute_exit(position, action)
            
            self.positions = {pos["symbol"]: pos for pos in positions}
            
        except Exception as e:
            self.logger.error(f"Error managing positions: {e}")
    
    def execute_exit(self, position: Dict, action: str):
        """Execute an exit order"""
        try:
            symbol = position["symbol"]
            quantity = abs(int(position["quantity"]))
            
            # Determine action (SELL for long positions, BUY for short)
            if position["quantity"] > 0:
                order_action = "SELL"
            else:
                order_action = "BUY"
            
            order_id = self.broker.place_order(
                symbol=symbol,
                action=order_action,
                quantity=quantity,
                order_type="MARKET"
            )
            
            if order_id:
                self.logger.info(f"Exit order placed: {order_id} - {order_action} {quantity} {symbol}")
            else:
                self.logger.error(f"Failed to place exit order for {symbol}")
                
        except Exception as e:
            self.logger.error(f"Error executing exit: {e}")
    
    def update_portfolio(self):
        """Update portfolio information"""
        try:
            self.portfolio.update()
            account_info = self.broker.get_account_info()
            
            if account_info:
                self.daily_pnl = account_info.get("daily_pnl", 0)
                
        except Exception as e:
            self.logger.error(f"Error updating portfolio: {e}")
    
    def update_risk_metrics(self):
        """Update risk management metrics"""
        try:
            self.risk_manager.update_metrics(self.positions, self.daily_pnl)
            
            # Check if we need to halt trading
            if self.risk_manager.should_halt_trading():
                self.logger.warning("Trading halted due to risk limits")
                # This would typically set a flag that prevents new orders
                
        except Exception as e:
            self.logger.error(f"Error updating risk metrics: {e}")
    
    def log_status(self):
        """Log current status"""
        try:
            status = {
                "timestamp": datetime.now().isoformat(),
                "daily_pnl": self.daily_pnl,
                "daily_trades": self.daily_trades,
                "open_positions": len(self.positions),
                "open_orders": len(self.open_orders)
            }
            
            self.logger.info(f"Status: {json.dumps(status)}")
            
            # Save to status file for dashboard
            with open("data/executor_status.json", "w") as f:
                json.dump(status, f, indent=2)
                
        except Exception as e:
            self.logger.error(f"Error logging status: {e}")
    
    def load_state(self):
        """Load saved state"""
        state_file = "data/executor_state.json"
        if os.path.exists(state_file):
            try:
                with open(state_file, 'r') as f:
                    state = json.load(f)
                self.daily_pnl = state.get("daily_pnl", 0)
                self.daily_trades = state.get("daily_trades", 0)
                self.logger.info("State loaded successfully")
            except Exception as e:
                self.logger.error(f"Error loading state: {e}")
    
    def save_state(self):
        """Save current state"""
        try:
            state = {
                "daily_pnl": self.daily_pnl,
                "daily_trades": self.daily_trades,
                "timestamp": datetime.now().isoformat()
            }
            
            os.makedirs("data", exist_ok=True)
            with open("data/executor_state.json", "w") as f:
                json.dump(state, f, indent=2)
                
        except Exception as e:
            self.logger.error(f"Error saving state: {e}")
    
    def stop(self):
        """Stop the executor agent"""
        self.is_running = False
        self.save_state()
        
        if hasattr(self, 'broker'):
            self.broker.disconnect()
        
        self.logger.info("Executor Agent stopped")

def main():
    """Main entry point"""
    try:
        # Create data directory if it doesn't exist
        os.makedirs("data", exist_ok=True)
        os.makedirs("logs", exist_ok=True)
        
        # Initialize and start the executor agent
        agent = ExecutorAgent()
        agent.start()
        
    except Exception as e:
        print(f"Fatal error: {e}")
        sys.exit(1)

if __name__ == "__main__":
    main()