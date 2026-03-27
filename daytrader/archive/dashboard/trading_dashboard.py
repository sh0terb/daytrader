#!/usr/bin/env python3
"""
Real-Time Trading Dashboard
March 20, 2025

Provides live monitoring of trading positions with visual indicators
"""

import json
import time
import curses
from datetime import datetime
from typing import Dict, List, Optional
import sys

class TradingDashboard:
    def __init__(self, signals_file: str):
        self.signals = self.load_signals(signals_file)
        self.positions = {}
        self.orders = []
        self.price_cache = {}
        self.last_update = datetime.now()
        
        # Mock current prices (in real implementation, use API)
        self.mock_prices = {
            'MARA': 4.15,
            'NVDA': 127.80,
            'COIN': 266.20,
            'AAPL': 232.50,
            'TSLA': 303.00,
            'SPY': 571.00,
            'QQQ': 497.20,
            'BTC': 93500
        }
        
        # Color pairs for curses
        self.colors = {}
        
    def load_signals(self, file_path: str) -> Dict:
        """Load trading signals"""
        try:
            with open(file_path, 'r') as f:
                return json.load(f)
        except Exception as e:
            print(f"Error loading signals: {e}")
            sys.exit(1)
    
    def get_current_price(self, symbol: str) -> Optional[float]:
        """Get current price (mock implementation)"""
        return self.mock_prices.get(symbol)
    
    def calculate_pnl(self, position: Dict, current_price: float) -> Dict:
        """Calculate P&L metrics"""
        entry_price = position['entry_price']
        shares = position['shares']
        
        unrealized_pnl = (current_price - entry_price) * shares
        unrealized_pnl_pct = ((current_price - entry_price) / entry_price) * 100
        
        # Distance to stop loss and take profit
        if current_price <= position['stop_loss']:
            sl_distance = 0
        else:
            sl_distance = ((current_price - position['stop_loss']) / current_price) * 100
        
        if current_price >= position['take_profit']:
            tp_distance = 0
        else:
            tp_distance = ((position['take_profit'] - current_price) / current_price) * 100
        
        return {
            'unrealized_pnl': unrealized_pnl,
            'unrealized_pnl_pct': unrealized_pnl_pct,
            'sl_distance': sl_distance,
            'tp_distance': tp_distance
        }
    
    def format_money(self, amount: float) -> str:
        """Format monetary values"""
        if amount >= 1000000:
            return f"${amount/1000000:.2f}M"
        elif amount >= 1000:
            return f"${amount/1000:.1f}K"
        else:
            return f"${amount:.2f}"
    
    def format_percentage(self, percent: float) -> str:
        """Format percentage values"""
        return f"{percent:+.2f}%"
    
    def get_status_color(self, pnl_pct: float) -> int:
        """Get color based on P&L"""
        if pnl_pct > 2:
            return curses.color_pair(3)  # Green (strong profit)
        elif pnl_pct > 0:
            return curses.color_pair(2)  # Yellow (light profit)
        elif pnl_pct > -2:
            return curses.color_pair(4)  # Orange (small loss)
        else:
            return curses.color_pair(1)  # Red (large loss)
    
    def draw_header(self, stdscr):
        """Draw dashboard header"""
        height, width = stdscr.getmaxyx()
        
        # Title
        title = "🚀 TRADING DASHBOARD - March 20, 2025"
        stdscr.addstr(0, (width - len(title)) // 2, title, curses.A_BOLD | curses.color_pair(5))
        
        # Market status
        current_time = datetime.now().strftime("%H:%M:%S")
        market_status = "🔴 MARKET OPEN" if 9 <= datetime.now().hour < 16 else "⚫ MARKET CLOSED"
        
        stdscr.addstr(1, 2, f"Time: {current_time}", curses.color_pair(5))
        stdscr.addstr(1, width - len(market_status) - 2, market_status, curses.color_pair(2))
        
        # Draw separator
        stdscr.addstr(2, 0, "=" * width, curses.color_pair(5))
    
    def draw_portfolio_summary(self, stdscr, start_y: int):
        """Draw portfolio summary section"""
        # Mock portfolio data
        portfolio = {
            'total_value': 82500,
            'total_pnl': 2500,
            'pnl_percent': 3.125,
            'open_positions': 3,
            'closed_positions': 2,
            'cash': 15000
        }
        
        # Section title
        stdscr.addstr(start_y, 2, "📊 PORTFOLIO SUMMARY", curses.A_BOLD | curses.color_pair(5))
        
        # Summary metrics
        y = start_y + 1
        stdscr.addstr(y, 2, f"Total Value: {self.format_money(portfolio['total_value'])}", curses.color_pair(5))
        
        pnl_color = self.get_status_color(portfolio['pnl_percent'])
        stdscr.addstr(y, 30, f"P&L: {self.format_money(portfolio['total_pnl'])}", pnl_color)
        stdscr.addstr(y, 50, f"({self.format_percentage(portfolio['pnl_percent'])})", pnl_color)
        
        y += 1
        stdscr.addstr(y, 2, f"Open Positions: {portfolio['open_positions']}", curses.color_pair(5))
        stdscr.addstr(y, 30, f"Closed Today: {portfolio['closed_positions']}", curses.color_pair(5))
        stdscr.addstr(y, 50, f"Cash: {self.format_money(portfolio['cash'])}", curses.color_pair(5))
        
        return y + 2
    
    def draw_positions(self, stdscr, start_y: int):
        """Draw open positions table"""
        if not self.signals['signals']:
            stdscr.addstr(start_y, 2, "No positions to display", curses.color_pair(4))
            return start_y + 2
        
        # Table headers
        stdscr.addstr(start_y, 2, "📈 OPEN POSITIONS", curses.A_BOLD | curses.color_pair(5))
        
        headers = ["Symbol", "Entry", "Current", "Shares", "P&L $", "P&L %", "SL Dist", "TP Dist", "Status"]
        x_positions = [2, 12, 22, 32, 42, 52, 62, 72, 82]
        
        y = start_y + 1
        for i, header in enumerate(headers):
            stdscr.addstr(y, x_positions[i], header, curses.A_BOLD | curses.color_pair(5))
        
        # Draw separator
        y += 1
        stdscr.addstr(y, 2, "-" * 90, curses.color_pair(5))
        
        # Draw positions
        y += 1
        for signal in self.signals['signals']:
            symbol = signal['symbol']
            current_price = self.get_current_price(symbol)
            
            if not current_price:
                continue
            
            # Mock position data (in real implementation, load from trading bot)
            position = {
                'entry_price': signal['entry_price'],
                'shares': int(signal['position_size'] / signal['entry_price']),
                'stop_loss': signal['stop_loss'],
                'take_profit': signal['take_profit']
            }
            
            pnl_data = self.calculate_pnl(position, current_price)
            
            # Color coding
            pnl_color = self.get_status_color(pnl_data['unrealized_pnl_pct'])
            
            # Status indicator
            if current_price <= position['stop_loss']:
                status = "🔴 STOPPED"
                status_color = curses.color_pair(1)
            elif current_price >= position['take_profit']:
                status = "🟢 PROFIT"
                status_color = curses.color_pair(3)
            else:
                status = "🟡 ACTIVE"
                status_color = curses.color_pair(2)
            
            # Draw row
            row_data = [
                symbol,
                f"${position['entry_price']:.2f}",
                f"${current_price:.2f}",
                f"{position['shares']}",
                self.format_money(pnl_data['unrealized_pnl']),
                self.format_percentage(pnl_data['unrealized_pnl_pct']),
                f"{pnl_data['sl_distance']:.1f}%",
                f"{pnl_data['tp_distance']:.1f}%",
                status
            ]
            
            for i, data in enumerate(row_data):
                if i in [5]:  # P&L % column
                    stdscr.addstr(y, x_positions[i], data, pnl_color)
                elif i == 8:  # Status column
                    stdscr.addstr(y, x_positions[i], data, status_color)
                else:
                    stdscr.addstr(y, x_positions[i], data, curses.color_pair(5))
            
            y += 1
        
        return y + 1
    
    def draw_market_indicators(self, stdscr, start_y: int):
        """Draw market indicators section"""
        stdscr.addstr(start_y, 2, "🌍 MARKET INDICATORS", curses.A_BOLD | curses.color_pair(5))
        
        indicators = [
            ("S&P 500", self.get_current_price('SPY'), 570.07),
            ("NASDAQ", self.get_current_price('QQQ'), 495.71),
            ("Bitcoin", self.get_current_price('BTC'), 92000),
            ("VIX", 18.5, 18.5)  # Mock VIX data
        ]
        
        y = start_y + 1
        for name, current, previous in indicators:
            if current and previous:
                change = ((current - previous) / previous) * 100
                change_str = self.format_percentage(change)
                
                if change > 0:
                    color = curses.color_pair(3)
                elif change < 0:
                    color = curses.color_pair(1)
                else:
                    color = curses.color_pair(5)
                
                if name == "VIX":
                    # VIX is inverse (higher = more fear)
                    stdscr.addstr(y, 2, f"{name:12} {current:8.2f} {change_str:>10}", 
                                curses.color_pair(1) if change > 0 else curses.color_pair(3))
                else:
                    stdscr.addstr(y, 2, f"{name:12} {current:8.2f} {change_str:>10}", color)
                
                y += 1
        
        return y + 1
    
    def draw_news_ticker(self, stdscr, start_y: int):
        """Draw news/headlines section"""
        height, width = stdscr.getmaxyx()
        
        stdscr.addstr(start_y, 2, "📰 MARKET HEADLINES", curses.A_BOLD | curses.color_pair(5))
        
        headlines = [
            "• Trump announces crypto strategic reserve (BTC, ETH, SOL)",
            "• NVDA AI chip demand surge continues",
            "• AAPL positive earnings momentum holding",
            "• TSLA new model launch event today"
        ]
        
        y = start_y + 1
        for headline in headlines:
            # Truncate if too long
            if len(headline) > width - 4:
                headline = headline[:width - 7] + "..."
            stdscr.addstr(y, 2, headline, curses.color_pair(2))
            y += 1
        
        return y + 1
    
    def draw_footer(self, stdscr):
        """Draw dashboard footer"""
        height, width = stdscr.getmaxyx()
        
        # Draw separator
        stdscr.addstr(height - 3, 0, "=" * width, curses.color_pair(5))
        
        # Instructions
        footer_text = "Press 'q' to quit | Press 'r' to refresh | Auto-refresh every 5 seconds"
        stdscr.addstr(height - 2, (width - len(footer_text)) // 2, footer_text, curses.color_pair(5))
    
    def update_prices(self):
        """Update price cache with some random movement"""
        for symbol in self.mock_prices:
            # Simulate price movement
            base_price = self.mock_prices[symbol]
            movement = (hash(f"{symbol}{time.time()}") % 100 - 50) / 1000  # -0.05% to +0.05%
            self.price_cache[symbol] = base_price * (1 + movement)
    
    def run(self, stdscr):
        """Main dashboard loop"""
        # Initialize curses
        curses.curs_set(0)  # Hide cursor
        stdscr.nodelay(1)   # Non-blocking input
        
        # Initialize colors
        curses.start_color()
        curses.use_default_colors()
        
        # Color pairs: (foreground, background)
        curses.init_pair(1, curses.COLOR_RED, -1)      # Losses/Stop
        curses.init_pair(2, curses.COLOR_YELLOW, -1)   # Warning/Active
        curses.init_pair(3, curses.COLOR_GREEN, -1)    # Profits
        curses.init_pair(4, curses.COLOR_MAGENTA, -1)  # Small losses
        curses.init_pair(5, curses.COLOR_WHITE, -1)    # Default
        curses.init_pair(6, curses.COLOR_CYAN, -1)     # Info
        
        # Main loop
        last_refresh = time.time()
        
        while True:
            # Clear screen
            stdscr.clear()
            
            # Update prices periodically
            if time.time() - last_refresh > 5:
                self.update_prices()
                last_refresh = time.time()
            
            # Draw all sections
            self.draw_header(stdscr)
            
            y = 3
            y = self.draw_portfolio_summary(stdscr, y)
            y = self.draw_positions(stdscr, y)
            y = self.draw_market_indicators(stdscr, y)
            y = self.draw_news_ticker(stdscr, y)
            self.draw_footer(stdscr)
            
            # Refresh screen
            stdscr.refresh()
            
            # Check for user input
            key = stdscr.getch()
            if key == ord('q'):
                break
            elif key == ord('r'):
                self.update_prices()
                last_refresh = time.time()
            
            # Wait before next update
            time.sleep(0.1)

def main():
    dashboard = TradingDashboard('signals/2025-03-20-pre-market-signals.json')
    curses.wrapper(dashboard.run)

if __name__ == "__main__":
    main()