#!/usr/bin/env python3
"""
OpenClaw Daytrading Bot
A comprehensive daytrading bot for stocks and cryptocurrencies
"""

import json
import time
import logging
import argparse
import os
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Tuple
import threading
import queue

# Trading libraries - these may need to be installed
# pip install ccxt pandas ta-lib numpy
import ccxt
import pandas as pd
import numpy as np

try:
    import talib
except ImportError:
    print("WARNING: TA-Lib not installed. Install with: pip install TA-Lib")
    # Fallback to manual indicator calculations
    talib = None

class OpenClawTrader:
    def __init__(self, config_path: str = "/home/sh0ter/.openclaw/workspace/daytrader"):
        self.config_path = config_path
        self.running = False
        self.signals = {"stocks": {}, "cryptos": {}}
        self.positions = {"stocks": {}, "cryptos": {}}
        self.watchlists = {"stocks": [], "cryptos": []}
        
        # Trading parameters
        self.max_position_size = 0.1  # Max 10% of portfolio per position
        self.max_daily_loss = 0.02    # Max 2% daily loss
        self.profit_target = 0.015    # 1.5% profit target
        self.stop_loss = 0.02         # 2% stop loss
        self.max_day_trades = 3       # Pattern day trader limit
        
        # Initialize exchanges (these would need real API keys)
        self.exchanges = {
            "binance": None,  # ccxt.binance()
            "alpaca": None    # For stocks
        }
        
        # Setup logging
        self.setup_logging()
        
        # Load configuration
        self.load_config()
        
    def setup_logging(self):
        """Setup logging configuration"""
        log_path = os.path.join(self.config_path, "logs")
        os.makedirs(log_path, exist_ok=True)
        
        logging.basicConfig(
            level=logging.INFO,
            format='%(asctime)s - %(levelname)s - %(message)s',
            handlers=[
                logging.FileHandler(os.path.join(log_path, "trading_bot.log")),
                logging.StreamHandler()
            ]
        )
        self.logger = logging.getLogger(__name__)
        
    def load_config(self):
        """Load configuration files"""
        try:
            # Load watchlists
            for asset_type in ["stocks", "cryptos"]:
                watchlist_file = os.path.join(self.config_path, "watchlist", f"{asset_type}.json")
                if os.path.exists(watchlist_file):
                    with open(watchlist_file, 'r') as f:
                        data = json.load(f)
                        self.watchlists[asset_type] = data.get("watchlist", [])
                        
            # Load positions
            for asset_type in ["stocks", "cryptos"]:
                positions_file = os.path.join(self.config_path, "positions", f"{asset_type}.json")
                if os.path.exists(positions_file):
                    with open(positions_file, 'r') as f:
                        data = json.load(f)
                        self.positions[asset_type] = data
                        
            # Load signals
            for asset_type in ["stocks", "cryptos"]:
                signals_file = os.path.join(self.config_path, "signals", f"{asset_type}.json")
                if os.path.exists(signals_file):
                    with open(signals_file, 'r') as f:
                        data = json.load(f)
                        self.signals[asset_type] = data
                        
            self.logger.info("Configuration loaded successfully")
            
        except Exception as e:
            self.logger.error(f"Error loading configuration: {e}")
            
    def save_positions(self, asset_type: str):
        """Save positions to file"""
        try:
            positions_file = os.path.join(self.config_path, "positions", f"{asset_type}.json")
            with open(positions_file, 'w') as f:
                json.dump(self.positions[asset_type], f, indent=2)
        except Exception as e:
            self.logger.error(f"Error saving positions for {asset_type}: {e}")
            
    def save_signals(self, asset_type: str):
        """Save signals to file"""
        try:
            signals_file = os.path.join(self.config_path, "signals", f"{asset_type}.json")
            with open(signals_file, 'w') as f:
                json.dump(self.signals[asset_type], f, indent=2)
        except Exception as e:
            self.logger.error(f"Error saving signals for {asset_type}: {e}")
            
    def fetch_crypto_data(self, symbol: str, timeframe: str = '5m', limit: int = 100) -> Optional[pd.DataFrame]:
        """Fetch cryptocurrency OHLCV data"""
        try:
            if not self.exchanges["binance"]:
                self.logger.warning("Binance exchange not initialized")
                return None
                
            # Fetch data from Binance
            ohlcv = self.exchanges["binance"].fetch_ohlcv(symbol, timeframe, limit=limit)
            df = pd.DataFrame(ohlcv, columns=['timestamp', 'open', 'high', 'low', 'close', 'volume'])
            df['timestamp'] = pd.to_datetime(df['timestamp'], unit='ms')
            df.set_index('timestamp', inplace=True)
            
            return df
            
        except Exception as e:
            self.logger.error(f"Error fetching crypto data for {symbol}: {e}")
            return None
            
    def fetch_stock_data(self, symbol: str, timeframe: str = '5m') -> Optional[pd.DataFrame]:
        """Fetch stock OHLCV data"""
        try:
            # This would integrate with Alpaca or another stock API
            self.logger.warning("Stock data fetching not implemented")
            return None
            
        except Exception as e:
            self.logger.error(f"Error fetching stock data for {symbol}: {e}")
            return None
            
    def calculate_indicators(self, df: pd.DataFrame) -> pd.DataFrame:
        """Calculate technical indicators"""
        try:
            # Moving Averages
            df['SMA_20'] = df['close'].rolling(window=20).mean()
            df['EMA_12'] = df['close'].ewm(span=12).mean()
            df['EMA_26'] = df['close'].ewm(span=26).mean()
            
            # MACD
            df['MACD'] = df['EMA_12'] - df['EMA_26']
            df['MACD_Signal'] = df['MACD'].ewm(span=9).mean()
            df['MACD_Histogram'] = df['MACD'] - df['MACD_Signal']
            
            # RSI
            delta = df['close'].diff()
            gain = (delta.where(delta > 0, 0)).rolling(window=14).mean()
            loss = (-delta.where(delta < 0, 0)).rolling(window=14).mean()
            rs = gain / loss
            df['RSI'] = 100 - (100 / (1 + rs))
            
            # Bollinger Bands
            df['BB_Middle'] = df['close'].rolling(window=20).mean()
            bb_std = df['close'].rolling(window=20).std()
            df['BB_Upper'] = df['BB_Middle'] + (bb_std * 2)
            df['BB_Lower'] = df['BB_Middle'] - (bb_std * 2)
            
            # Volume indicators
            df['Volume_SMA'] = df['volume'].rolling(window=20).mean()
            df['Volume_Ratio'] = df['volume'] / df['Volume_SMA']
            
            return df
            
        except Exception as e:
            self.logger.error(f"Error calculating indicators: {e}")
            return df
            
    def generate_signals(self, df: pd.DataFrame, symbol: str) -> Dict:
        """Generate trading signals based on indicators"""
        signals = {
            "symbol": symbol,
            "timestamp": datetime.now().isoformat(),
            "signals": {},
            "strength": 0,
            "overall_signal": "NEUTRAL"
        }
        
        try:
            if len(df) < 50:  # Need sufficient data
                return signals
                
            latest = df.iloc[-1]
            previous = df.iloc[-2]
            
            # Buy signals
            buy_signals = []
            
            # MACD crossover
            if previous['MACD'] < previous['MACD_Signal'] and latest['MACD'] > latest['MACD_Signal']:
                buy_signals.append("MACD_BULLISH_CROSS")
                signals["strength"] += 1
                
            # RSI oversold bounce
            if previous['RSI'] < 30 and latest['RSI'] > 30:
                buy_signals.append("RSI_OVERSOLD_BOUNCE")
                signals["strength"] += 1
                
            # Price above BB Lower band after being below
            if previous['close'] < previous['BB_Lower'] and latest['close'] > latest['BB_Lower']:
                buy_signals.append("BB_LOWER_BOUNCE")
                signals["strength"] += 1
                
            # Volume confirmation
            if latest['Volume_Ratio'] > 1.5:
                signals["strength"] += 0.5
                
            # Sell signals
            sell_signals = []
            
            # MACD bearish crossover
            if previous['MACD'] > previous['MACD_Signal'] and latest['MACD'] < latest['MACD_Signal']:
                sell_signals.append("MACD_BEARISH_CROSS")
                signals["strength"] -= 1
                
            # RSI overbought
            if previous['RSI'] > 70 and latest['RSI'] < 70:
                sell_signals.append("RSI_OVERBOUGHT")
                signals["strength"] -= 1
                
            # Price below BB Upper band after being above
            if previous['close'] > previous['BB_Upper'] and latest['close'] < latest['BB_Upper']:
                sell_signals.append("BB_UPPER_REJECTION")
                signals["strength"] -= 1
                
            signals["signals"] = {
                "buy_signals": buy_signals,
                "sell_signals": sell_signals
            }
            
            # Overall signal
            if signals["strength"] >= 2:
                signals["overall_signal"] = "STRONG_BUY"
            elif signals["strength"] >= 1:
                signals["overall_signal"] = "BUY"
            elif signals["strength"] <= -2:
                signals["overall_signal"] = "STRONG_SELL"
            elif signals["strength"] <= -1:
                signals["overall_signal"] = "SELL"
                
            return signals
            
        except Exception as e:
            self.logger.error(f"Error generating signals for {symbol}: {e}")
            return signals
            
    def check_risk_management(self, symbol: str, asset_type: str, action: str) -> bool:
        """Check if trade meets risk management criteria"""
        try:
            positions = self.positions[asset_type]
            
            # Check max daily loss
            daily_pnl = positions.get("daily_pnl", 0)
            if daily_pnl < -self.max_daily_loss * positions.get("equity", 100000):
                self.logger.warning(f"Daily loss limit reached. Blocking {action} for {symbol}")
                return False
                
            # Check max position size
            if action == "BUY":
                current_position = positions["positions"].get(symbol, {}).get("size", 0)
                if current_position >= self.max_position_size * positions.get("equity", 100000):
                    self.logger.warning(f"Max position size reached for {symbol}")
                    return False
                    
            # Check day trade limit
            if action in ["BUY", "SELL"]:
                day_trades_used = positions.get("day_trades_used", 0)
                if day_trades_used >= self.max_day_trades:
                    self.logger.warning(f"Day trade limit reached. Blocking {action} for {symbol}")
                    return False
                    
            return True
            
        except Exception as e:
            self.logger.error(f"Error in risk management check: {e}")
            return False
            
    def execute_trade(self, symbol: str, action: str, quantity: float, asset_type: str) -> bool:
        """Execute a trade"""
        try:
            if not self.check_risk_management(symbol, asset_type, action):
                return False
                
            self.logger.info(f"Executing {action} for {symbol}, quantity: {quantity}")
            
            # This would integrate with actual exchange APIs
            # For now, we'll simulate the trade
            
            positions = self.positions[asset_type]["positions"]
            
            if action == "BUY":
                positions[symbol] = {
                    "symbol": symbol,
                    "size": quantity,
                    "entry_price": 0,  # Would be actual fill price
                    "entry_time": datetime.now().isoformat(),
                    "stop_loss": 0,    # Would calculate based on entry
                    "take_profit": 0   # Would calculate based on entry
                }
                
            elif action == "SELL":
                if symbol in positions:
                    del positions[symbol]
                    
            # Update day trades used
            if asset_type == "stocks":
                self.positions[asset_type]["day_trades_used"] += 1
                
            self.save_positions(asset_type)
            
            self.logger.info(f"Trade executed successfully: {action} {symbol}")
            return True
            
        except Exception as e:
            self.logger.error(f"Error executing trade for {symbol}: {e}")
            return False
            
    def analyze_asset(self, asset: Dict, asset_type: str):
        """Analyze a single asset for trading signals"""
        try:
            symbol = asset["symbol"]
            self.logger.info(f"Analyzing {symbol} ({asset_type})")
            
            # Fetch data based on asset type
            if asset_type == "cryptos":
                df = self.fetch_crypto_data(symbol)
            else:
                df = self.fetch_stock_data(symbol)
                
            if df is None or len(df) < 50:
                self.logger.warning(f"Insufficient data for {symbol}")
                return
                
            # Calculate indicators
            df = self.calculate_indicators(df)
            
            # Generate signals
            signals = self.generate_signals(df, symbol)
            
            # Store signals
            self.signals[asset_type]["signals"][symbol] = signals
            self.signals[asset_type]["last_update"] = datetime.now().isoformat()
            
            # Log signals
            self.logger.info(f"Signals for {symbol}: {signals['overall_signal']} (Strength: {signals['strength']})")
            
            # Check for trade opportunities
            if signals["overall_signal"] in ["BUY", "STRONG_BUY"]:
                # Would execute buy order here
                pass
            elif signals["overall_signal"] in ["SELL", "STRONG_SELL"]:
                # Check if we have a position to sell
                if symbol in self.positions[asset_type]["positions"]:
                    # Would execute sell order here
                    pass
                    
        except Exception as e:
            self.logger.error(f"Error analyzing {symbol}: {e}")
            
    def run_analysis_cycle(self):
        """Run a complete analysis cycle"""
        try:
            self.logger.info("Starting analysis cycle")
            
            # Analyze crypto assets
            for asset in self.watchlists["cryptos"]:
                self.analyze_asset(asset, "cryptos")
                time.sleep(1)  # Rate limiting
                
            # Analyze stock assets
            for asset in self.watchlists["stocks"]:
                self.analyze_asset(asset, "stocks")
                time.sleep(1)  # Rate limiting
                
            # Save signals
            self.save_signals("cryptos")
            self.save_signals("stocks")
            
            self.logger.info("Analysis cycle completed")
            
        except Exception as e:
            self.logger.error(f"Error in analysis cycle: {e}")
            
    def start(self):
        """Start the trading bot"""
        try:
            self.running = True
            self.logger.info("OpenClaw Daytrading Bot started")
            
            while self.running:
                # Run analysis cycle
                self.run_analysis_cycle()
                
                # Wait for next cycle (5 minutes)
                self.logger.info("Waiting for next cycle...")
                time.sleep(300)  # 5 minutes
                
        except KeyboardInterrupt:
            self.logger.info("Bot stopped by user")
        except Exception as e:
            self.logger.error(f"Error in main loop: {e}")
        finally:
            self.stop()
            
    def stop(self):
        """Stop the trading bot"""
        self.running = False
        self.logger.info("OpenClaw Daytrading Bot stopped")
        
    def get_status(self) -> Dict:
        """Get current bot status"""
        return {
            "running": self.running,
            "crypto_positions": len(self.positions["cryptos"]["positions"]),
            "stock_positions": len(self.positions["stocks"]["positions"]),
            "crypto_signals": len(self.signals["cryptos"]["signals"]),
            "stock_signals": len(self.signals["stocks"]["signals"]),
            "last_update": datetime.now().isoformat()
        }

def main():
    """Main function"""
    parser = argparse.ArgumentParser(description='OpenClaw Daytrading Bot')
    parser.add_argument('--config', default='/home/sh0ter/.openclaw/workspace/daytrader',
                       help='Configuration directory path')
    parser.add_argument('--test', action='store_true',
                       help='Run in test mode (no actual trades)')
    parser.add_argument('--interval', type=int, default=300,
                       help='Analysis interval in seconds (default: 300)')
    
    args = parser.parse_args()
    
    # Create bot instance
    bot = OpenClawTrader(args.config)
    
    if args.test:
        bot.logger.info("Running in TEST mode - no actual trades will be executed")
        
    try:
        bot.start()
    except KeyboardInterrupt:
        bot.stop()

if __name__ == "__main__":
    main()