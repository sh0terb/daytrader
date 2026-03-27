#!/usr/bin/env python3
"""
Quant Agent - Quantitative Analysis and Strategy Development
Handles statistical analysis, strategy development, and backtesting
"""

import os
import sys
import json
import time
import logging
import pandas as pd
import numpy as np
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Tuple
import pytz
import yaml

# Add parent directory to path for imports
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from config.config import Config
from core.data_feed import DataFeed
from core.strategy_engine import StrategyEngine
from core.signal_generator import SignalGenerator
from core.analytics import Analytics
from core.logger import setup_logger

class QuantAgent:
    def __init__(self, config_path: str = "config/config.yaml"):
        self.config = Config(config_path)
        self.logger = setup_logger("quant_agent", "logs/quant.log")
        
        # Initialize components
        self.data_feed = DataFeed(self.config)
        self.strategy_engine = StrategyEngine(self.config)
        self.signal_generator = SignalGenerator(self.config)
        self.analytics = Analytics(self.config)
        
        # Agent state
        self.is_running = False
        self.active_strategies = {}
        self.market_regime = "NEUTRAL"  # BULLISH, BEARISH, NEUTRAL, VOLATILE
        self.last_analysis_time = {}
        
        self.logger.info("Quant Agent initialized")
    
    def start(self):
        """Start the quant agent"""
        self.is_running = True
        self.logger.info("Starting Quant Agent...")
        
        # Load active strategies
        self.load_strategies()
        
        # Main analysis loop
        try:
            while self.is_running:
                self.analysis_loop()
                time.sleep(5)  # Run analysis every 5 seconds
        except KeyboardInterrupt:
            self.logger.info("Shutdown requested")
        except Exception as e:
            self.logger.error(f"Error in analysis loop: {e}")
        finally:
            self.stop()
    
    def analysis_loop(self):
        """Main analysis loop"""
        try:
            # Update market data
            self.update_market_data()
            
            # Detect market regime
            self.detect_market_regime()
            
            # Run strategy analysis for each symbol
            for symbol in self.config.get("trading.symbols", []):
                self.analyze_symbol(symbol)
            
            # Generate trading signals
            self.generate_signals()
            
            # Run risk analytics
            self.run_risk_analytics()
            
            # Log status periodically
            if datetime.now().second % 60 == 0:
                self.log_status()
                
        except Exception as e:
            self.logger.error(f"Error in analysis loop: {e}")
    
    def update_market_data(self):
        """Update market data for analysis"""
        try:
            for symbol in self.config.get("trading.symbols", []):
                # Get various timeframes
                timeframes = ["1m", "5m", "15m", "1h", "4h", "1d"]
                for tf in timeframes:
                    data = self.data_feed.get_historical_data(symbol, tf, limit=1000)
                    if data is not None:
                        self.data_feed.cache_data(symbol, tf, data)
            
        except Exception as e:
            self.logger.error(f"Error updating market data: {e}")
    
    def detect_market_regime(self):
        """Detect current market regime"""
        try:
            # Use SPY or index as market proxy
            market_symbol = self.config.get("analysis.market_proxy", "SPY")
            
            if market_symbol not in self.config.get("trading.symbols", []):
                return
            
            # Get market data
            market_data = self.data_feed.get_cached_data(market_symbol, "1d")
            
            if market_data is not None and len(market_data) > 50:
                # Calculate indicators
                returns = market_data['close'].pct_change().dropna()
                volatility = returns.rolling(20).std().iloc[-1]
                ma_short = market_data['close'].rolling(20).mean().iloc[-1]
                ma_long = market_data['close'].rolling(50).mean().iloc[-1]
                current_price = market_data['close'].iloc[-1]
                
                # Determine regime
                if volatility > returns.std() * 2:
                    new_regime = "VOLATILE"
                elif current_price > ma_short > ma_long:
                    new_regime = "BULLISH"
                elif current_price < ma_short < ma_long:
                    new_regime = "BEARISH"
                else:
                    new_regime = "NEUTRAL"
                
                if new_regime != self.market_regime:
                    self.logger.info(f"Market regime changed: {self.market_regime} -> {new_regime}")
                    self.market_regime = new_regime
                    
        except Exception as e:
            self.logger.error(f"Error detecting market regime: {e}")
    
    def analyze_symbol(self, symbol: str):
        """Perform comprehensive analysis on a symbol"""
        try:
            current_time = datetime.now()
            
            # Throttle analysis (don't run too frequently)
            if symbol in self.last_analysis_time:
                time_diff = (current_time - self.last_analysis_time[symbol]).seconds
                if time_diff < 30:  # Minimum 30 seconds between analysis
                    return
            
            self.last_analysis_time[symbol] = current_time
            
            # Get data for different timeframes
            data_1m = self.data_feed.get_cached_data(symbol, "1m")
            data_5m = self.data_feed.get_cached_data(symbol, "5m")
            data_1h = self.data_feed.get_cached_data(symbol, "1h")
            data_1d = self.data_feed.get_cached_data(symbol, "1d")
            
            if data_1m is None or len(data_1m) < 100:
                return
            
            # Run technical analysis
            technical_signals = self.analytics.technical_analysis(data_1m, data_5m, data_1h, data_1d)
            
            # Run statistical analysis
            statistical_signals = self.analytics.statistical_analysis(data_1m, data_5m)
            
            # Run machine learning predictions if enabled
            ml_signals = {}
            if self.config.get("analysis.ml_enabled", False):
                ml_signals = self.analytics.ml_predictions(data_1m, data_5m, data_1h)
            
            # Combine all signals
            combined_signals = {
                "symbol": symbol,
                "timestamp": current_time.isoformat(),
                "technical": technical_signals,
                "statistical": statistical_signals,
                "ml": ml_signals,
                "market_regime": self.market_regime
            }
            
            # Save analysis results
            self.save_analysis_results(symbol, combined_signals)
            
        except Exception as e:
            self.logger.error(f"Error analyzing {symbol}: {e}")
    
    def save_analysis_results(self, symbol: str, results: Dict):
        """Save analysis results to file"""
        try:
            # Save to symbol-specific file
            analysis_file = f"data/analysis_{symbol.lower()}.json"
            os.makedirs("data", exist_ok=True)
            
            # Load existing data
            if os.path.exists(analysis_file):
                with open(analysis_file, 'r') as f:
                    all_results = json.load(f)
            else:
                all_results = []
            
            # Add new results
            all_results.append(results)
            
            # Keep only last 1000 records
            if len(all_results) > 1000:
                all_results = all_results[-1000:]
            
            # Save back to file
            with open(analysis_file, 'w') as f:
                json.dump(all_results, f, indent=2)
                
        except Exception as e:
            self.logger.error(f"Error saving analysis results: {e}")
    
    def generate_signals(self):
        """Generate trading signals based on analysis"""
        try:
            signals = []
            
            for symbol in self.config.get("trading.symbols", []):
                signal = self.signal_generator.generate_signal(symbol, self.market_regime)
                if signal:
                    signals.append(signal)
            
            # Save signals to queue
            if signals:
                self.save_signals_to_queue(signals)
                
        except Exception as e:
            self.logger.error(f"Error generating signals: {e}")
    
    def save_signals_to_queue(self, signals: List[Dict]):
        """Save generated signals to trading queue"""
        try:
            queue_file = "data/trading_queue.json"
            os.makedirs("data", exist_ok=True)
            
            # Load existing queue
            if os.path.exists(queue_file):
                with open(queue_file, 'r') as f:
                    queue_data = json.load(f)
            else:
                queue_data = {"pending_orders": []}
            
            # Add new signals
            for signal in signals:
                order = {
                    "symbol": signal["symbol"],
                    "action": signal["action"],
                    "quantity": signal["quantity"],
                    "order_type": signal.get("order_type", "MARKET"),
                    "price": signal.get("price"),
                    "strategy": signal["strategy"],
                    "confidence": signal["confidence"],
                    "timestamp": signal["timestamp"]
                }
                
                # Check if similar order already exists
                exists = False
                for pending in queue_data["pending_orders"]:
                    if (pending["symbol"] == order["symbol"] and 
                        pending["action"] == order["action"]):
                        exists = True
                        break
                
                if not exists:
                    queue_data["pending_orders"].append(order)
                    self.logger.info(f"Added signal to queue: {order['action']} {order['symbol']}")
            
            # Save updated queue
            with open(queue_file, 'w') as f:
                json.dump(queue_data, f, indent=2)
                
        except Exception as e:
            self.logger.error(f"Error saving signals to queue: {e}")
    
    def run_risk_analytics(self):
        """Run risk analytics across portfolio"""
        try:
            # This would analyze correlation, concentration risk, etc.
            risk_report = self.analytics.generate_risk_report()
            
            if risk_report:
                # Save risk report
                with open("data/risk_report.json", "w") as f:
                    json.dump(risk_report, f, indent=2)
                    
        except Exception as e:
            self.logger.error(f"Error running risk analytics: {e}")
    
    def load_strategies(self):
        """Load active trading strategies"""
        try:
            strategies_file = "config/strategies.yaml"
            if os.path.exists(strategies_file):
                with open(strategies_file, 'r') as f:
                    strategies = yaml.safe_load(f)
                
                self.active_strategies = strategies.get("strategies", {})
                self.logger.info(f"Loaded {len(self.active_strategies)} strategies")
            else:
                self.logger.warning("No strategies file found")
                
        except Exception as e:
            self.logger.error(f"Error loading strategies: {e}")
    
    def log_status(self):
        """Log current status"""
        try:
            status = {
                "timestamp": datetime.now().isoformat(),
                "market_regime": self.market_regime,
                "active_strategies": len(self.active_strategies),
                "last_analysis": len(self.last_analysis_time)
            }
            
            self.logger.info(f"Status: {json.dumps(status)}")
            
            # Save to status file for dashboard
            with open("data/quant_status.json", "w") as f:
                json.dump(status, f, indent=2)
                
        except Exception as e:
            self.logger.error(f"Error logging status: {e}")
    
    def stop(self):
        """Stop the quant agent"""
        self.is_running = False
        self.logger.info("Quant Agent stopped")

def main():
    """Main entry point"""
    try:
        # Create data directory if it doesn't exist
        os.makedirs("data", exist_ok=True)
        os.makedirs("logs", exist_ok=True)
        
        # Initialize and start the quant agent
        agent = QuantAgent()
        agent.start()
        
    except Exception as e:
        print(f"Fatal error: {e}")
        sys.exit(1)

if __name__ == "__main__":
    main()