#!/usr/bin/env python3
"""
Trading Bot for March 20, 2025
Pre-Market Momentum Strategy

This bot monitors positions, executes trades, and manages risk
according to the trading plan.
"""

import json
import time
import logging
from datetime import datetime, timedelta
from typing import Dict, List, Optional
import sys

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('trading_bot.log'),
        logging.StreamHandler(sys.stdout)
    ]
)
logger = logging.getLogger(__name__)

class TradingBot:
    def __init__(self, signals_file: str, capital: float = 80000):
        self.signals = self.load_signals(signals_file)
        self.capital = capital
        self.positions = {}
        self.orders = []
        self.is_trading = False
        self.start_time = datetime.now()
        
        # Trading hours (EST)
        self.market_open = datetime.now().replace(hour=9, minute=30, second=0)
        self.market_close = datetime.now().replace(hour=16, minute=0, second=0)
        
        logger.info(f"Trading bot initialized with ${capital:,.2f}")
        logger.info(f"Loaded {len(self.signals['signals'])} trading signals")
    
    def load_signals(self, file_path: str) -> Dict:
        """Load trading signals from JSON file"""
        try:
            with open(file_path, 'r') as f:
                signals = json.load(f)
            logger.info(f"Successfully loaded signals from {file_path}")
            return signals
        except Exception as e:
            logger.error(f"Failed to load signals: {e}")
            sys.exit(1)
    
    def get_current_price(self, symbol: str) -> Optional[float]:
        """Simulate getting current price (in real implementation, use API)"""
        # Mock prices for demonstration - in real bot, connect to broker API
        mock_prices = {
            'MARA': 4.12,
            'NVDA': 127.60,
            'COIN': 265.50,
            'AAPL': 232.10,
            'TSLA': 302.50,
            'SPY': 570.60,
            'QQQ': 496.80
        }
        return mock_prices.get(symbol, None)
    
    def calculate_position_size(self, signal: Dict) -> int:
        """Calculate number of shares based on position size"""
        position_size = signal['position_size']
        entry_price = signal['entry_price']
        
        if entry_price <= 0:
            logger.error(f"Invalid entry price for {signal['symbol']}")
            return 0
        
        shares = int(position_size / entry_price)
        logger.info(f"Position size for {signal['symbol']}: {shares} shares (${position_size:,.2f})")
        return shares
    
    def check_entry_conditions(self, signal: Dict) -> bool:
        """Check if entry conditions are met"""
        symbol = signal['symbol']
        current_price = self.get_current_price(symbol)
        entry_price = signal['entry_price']
        
        if not current_price:
            logger.warning(f"Could not get current price for {symbol}")
            return False
        
        # Allow entry within 1% of target price
        price_diff = abs(current_price - entry_price) / entry_price
        
        if price_diff <= 0.01:
            logger.info(f"Entry condition met for {symbol}: ${current_price:.2f} (target: ${entry_price:.2f})")
            return True
        else:
            logger.debug(f"Entry condition not met for {symbol}: ${current_price:.2f} (target: ${entry_price:.2f}, diff: {price_diff:.2%})")
            return False
    
    def check_stop_loss(self, symbol: str, current_price: float) -> bool:
        """Check if stop loss is triggered"""
        if symbol not in self.positions:
            return False
        
        position = self.positions[symbol]
        stop_loss = position['stop_loss']
        
        if current_price <= stop_loss:
            logger.warning(f"STOP LOSS TRIGGERED for {symbol}: ${current_price:.2f} <= ${stop_loss:.2f}")
            self.close_position(symbol, current_price, 'stop_loss')
            return True
        
        return False
    
    def check_take_profit(self, symbol: str, current_price: float) -> bool:
        """Check if take profit is triggered"""
        if symbol not in self.positions:
            return False
        
        position = self.positions[symbol]
        take_profit = position['take_profit']
        
        if current_price >= take_profit:
            logger.info(f"TAKE PROFIT HIT for {symbol}: ${current_price:.2f} >= ${take_profit:.2f}")
            self.close_position(symbol, current_price, 'take_profit')
            return True
        
        return False
    
    def enter_position(self, signal: Dict):
        """Enter a new position"""
        symbol = signal['symbol']
        current_price = self.get_current_price(symbol)
        
        if not current_price:
            logger.error(f"Cannot enter position for {symbol}: no price data")
            return
        
        shares = self.calculate_position_size(signal)
        if shares == 0:
            return
        
        position = {
            'symbol': symbol,
            'entry_price': current_price,
            'shares': shares,
            'stop_loss': signal['stop_loss'],
            'take_profit': signal['take_profit'],
            'entry_time': datetime.now(),
            'confidence': signal['confidence'],
            'reasoning': signal['reasoning'],
            'unrealized_pnl': 0,
            'status': 'open'
        }
        
        self.positions[symbol] = position
        
        order = {
            'symbol': symbol,
            'action': 'BUY',
            'price': current_price,
            'shares': shares,
            'timestamp': datetime.now(),
            'status': 'filled'
        }
        self.orders.append(order)
        
        logger.info(f"ENTERED POSITION: {symbol} | {shares} shares @ ${current_price:.2f} | Value: ${shares * current_price:,.2f}")
        logger.info(f"Stop Loss: ${signal['stop_loss']:.2f} | Take Profit: ${signal['take_profit']:.2f}")
    
    def close_position(self, symbol: str, current_price: float, reason: str):
        """Close an existing position"""
        if symbol not in self.positions:
            logger.error(f"Cannot close position for {symbol}: not found")
            return
        
        position = self.positions[symbol]
        entry_price = position['entry_price']
        shares = position['shares']
        
        # Calculate P&L
        pnl = (current_price - entry_price) * shares
        pnl_percent = ((current_price - entry_price) / entry_price) * 100
        
        # Create close order
        order = {
            'symbol': symbol,
            'action': 'SELL',
            'price': current_price,
            'shares': shares,
            'timestamp': datetime.now(),
            'status': 'filled',
            'pnl': pnl,
            'pnl_percent': pnl_percent,
            'reason': reason
        }
        self.orders.append(order)
        
        # Update position
        position['status'] = 'closed'
        position['exit_price'] = current_price
        position['pnl'] = pnl
        position['pnl_percent'] = pnl_percent
        position['exit_time'] = datetime.now()
        position['duration'] = (datetime.now() - position['entry_time']).total_seconds() / 60
        
        logger.info(f"CLOSED POSITION: {symbol} | {shares} shares @ ${current_price:.2f}")
        logger.info(f"P&L: ${pnl:,.2f} ({pnl_percent:+.2f}%) | Reason: {reason}")
        logger.info(f"Duration: {position['duration']:.1f} minutes")
        
        # Remove from active positions
        del self.positions[symbol]
    
    def monitor_positions(self):
        """Monitor all open positions"""
        if not self.positions:
            logger.debug("No open positions to monitor")
            return
        
        logger.info(f"Monitoring {len(self.positions)} open positions...")
        
        for symbol, position in list(self.positions.items()):
            current_price = self.get_current_price(symbol)
            
            if not current_price:
                logger.warning(f"Could not get price for {symbol}, skipping")
                continue
            
            # Update unrealized P&L
            entry_price = position['entry_price']
            shares = position['shares']
            unrealized_pnl = (current_price - entry_price) * shares
            position['unrealized_pnl'] = unrealized_pnl
            
            logger.info(f"{symbol}: ${current_price:.2f} | P&L: ${unrealized_pnl:+.2f}")
            
            # Check stop loss and take profit
            self.check_stop_loss(symbol, current_price)
            self.check_take_profit(symbol, current_price)
    
    def get_portfolio_summary(self) -> Dict:
        """Get current portfolio summary"""
        total_value = self.capital
        total_pnl = 0
        
        # Add open positions value
        for symbol, position in self.positions.items():
            current_price = self.get_current_price(symbol)
            if current_price:
                position_value = current_price * position['shares']
                total_value += position_value
                total_pnl += position['unrealized_pnl']
        
        # Add closed positions P&L
        for order in self.orders:
            if order['action'] == 'SELL' and 'pnl' in order:
                total_pnl += order['pnl']
        
        return {
            'total_value': total_value,
            'total_pnl': total_pnl,
            'pnl_percent': (total_pnl / self.capital) * 100,
            'open_positions': len(self.positions),
            'closed_positions': len([o for o in self.orders if o['action'] == 'SELL']),
            'cash': self.capital - sum(p['shares'] * p['entry_price'] for p in self.positions.values())
        }
    
    def run(self):
        """Main trading loop"""
        logger.info("Starting trading bot...")
        self.is_trading = True
        
        try:
            while self.is_trading:
                current_time = datetime.now()
                
                # Check if market is open
                if current_time < self.market_open:
                    logger.info(f"Market not open yet. Waiting until {self.market_open.strftime('%H:%M')}")
                    time.sleep(300)  # Wait 5 minutes
                    continue
                
                if current_time > self.market_close:
                    logger.info("Market closed. Ending trading session.")
                    self.end_trading_session()
                    break
                
                # Enter new positions
                for signal in self.signals['signals']:
                    symbol = signal['symbol']
                    
                    # Skip if already in position
                    if symbol in self.positions:
                        continue
                    
                    # Check if we already closed this position
                    if any(o['symbol'] == symbol and o['action'] == 'SELL' for o in self.orders):
                        continue
                    
                    # Check entry conditions
                    if self.check_entry_conditions(signal):
                        self.enter_position(signal)
                
                # Monitor existing positions
                self.monitor_positions()
                
                # Log portfolio summary every 15 minutes
                if current_time.minute % 15 == 0 and current_time.second < 10:
                    summary = self.get_portfolio_summary()
                    logger.info(f"PORTFOLIO SUMMARY: Value: ${summary['total_value']:,.2f} | P&L: ${summary['total_pnl']:+.2f} ({summary['pnl_percent']:+.2f}%) | Positions: {summary['open_positions']}")
                
                # Wait before next iteration
                time.sleep(30)  # Check every 30 seconds
                
        except KeyboardInterrupt:
            logger.info("Trading bot stopped by user")
            self.end_trading_session()
        except Exception as e:
            logger.error(f"Trading bot error: {e}")
            self.end_trading_session()
    
    def end_trading_session(self):
        """End trading session and generate report"""
        logger.info("Ending trading session...")
        self.is_trading = False
        
        # Close all open positions
        if self.positions:
            logger.info(f"Closing {len(self.positions)} open positions...")
            for symbol, position in list(self.positions.items()):
                current_price = self.get_current_price(symbol)
                if current_price:
                    self.close_position(symbol, current_price, 'end_of_day')
        
        # Generate final report
        self.generate_report()
    
    def generate_report(self):
        """Generate end-of-day trading report"""
        summary = self.get_portfolio_summary()
        
        report = f"""
{'='*60}
TRADING REPORT - {datetime.now().strftime('%Y-%m-%d')}
{'='*60}

PORTFOLIO SUMMARY:
- Starting Capital: ${self.capital:,.2f}
- Ending Value: ${summary['total_value']:,.2f}
- Total P&L: ${summary['total_pnl']:+.2f} ({summary['pnl_percent']:+.2f}%)
- Open Positions: {summary['open_positions']}
- Closed Positions: {summary['closed_positions']}
- Cash Remaining: ${summary['cash']:,.2f}

ORDERS EXECUTED:
"""
        
        for i, order in enumerate(self.orders, 1):
            pnl_str = f" | P&L: ${order.get('pnl', 0):+.2f}" if order['action'] == 'SELL' else ''
            report += f"{i}. {order['action']} {order['shares']} {order['symbol']} @ ${order['price']:.2f}{pnl_str}\n"
        
        report += f"""
TRADE STATISTICS:
- Winning Trades: {len([o for o in self.orders if o.get('pnl', 0) > 0])}
- Losing Trades: {len([o for o in self.orders if o.get('pnl', 0) < 0])}
- Win Rate: {len([o for o in self.orders if o.get('pnl', 0) > 0]) / max(len([o for o in self.orders if o.get('pnl', 0) != 0]), 1) * 100:.1f}%

{'='*60}
"""
        
        # Save report to file
        report_file = f"reports/trading-report-{datetime.now().strftime('%Y-%m-%d')}.txt"
        with open(report_file, 'w') as f:
            f.write(report)
        
        logger.info(report)
        logger.info(f"Report saved to {report_file}")

if __name__ == "__main__":
    # Initialize and run trading bot
    bot = TradingBot('signals/2025-03-20-pre-market-signals.json', capital=80000)
    
    # Print initial plan
    print("TRADING BOT INITIALIZED")
    print(f"Capital: ${bot.capital:,.2f}")
    print(f"Signals loaded: {len(bot.signals['signals'])}")
    print("\nPlanned Trades:")
    for signal in bot.signals['signals']:
        print(f"- {signal['symbol']}: {signal['action']} @ ${signal['entry_price']:.2f} "
              f"(Size: ${signal['position_size']:,}, Confidence: {signal['confidence']:.0%})")
    
    print("\nStarting trading loop... (Press Ctrl+C to stop)")
    bot.run()