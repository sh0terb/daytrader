"""
Terminal dashboard for trading bot.
"""
import asyncio
from datetime import datetime
from typing import Optional, Dict, List
import os

try:
    from rich.console import Console
    from rich.table import Table
    from rich.panel import Panel
    from rich.layout import Layout
    from rich.live import Live
    from rich.text import Text
    RICH_AVAILABLE = True
except ImportError:
    RICH_AVAILABLE = False

from trader import TradingBot
from broker import AlpacaBroker
from config import TRADE_SYMBOLS, STOP_LOSS_PERCENT, TAKE_PROFIT_PERCENT
from logger import logger


class TradingDashboard:
    """Terminal dashboard for monitoring trading bot."""
    
    def __init__(self, trading_bot: TradingBot):
        self.trading_bot = trading_bot
        self.console = Console() if RICH_AVAILABLE else None
        self.running = False
    
    def clear_screen(self):
        """Clear terminal screen."""
        os.system('cls' if os.name == 'nt' else 'clear')
    
    def format_currency(self, value: float) -> str:
        """Format currency value."""
        return f"${value:,.2f}"
    
    def format_percent(self, value: float) -> str:
        """Format percentage value."""
        if value >= 0:
            return f"+{value:.2f}%"
        return f"{value:.2f}%"
    
    def format_timestamp(self, dt: datetime) -> str:
        """Format timestamp."""
        return dt.strftime("%Y-%m-%d %H:%M:%S")
    
    def print_header(self):
        """Print dashboard header."""
        if self.console:
            header = Panel(
                "[bold cyan]Day Trading Bot Dashboard[/bold cyan]\n"
                f"[dim]{self.format_timestamp(datetime.now())}[/dim]",
                style="bold blue"
            )
            self.console.print(header)
        else:
            print("=" * 60)
            print(f"  Day Trading Bot Dashboard - {self.format_timestamp(datetime.now())}")
            print("=" * 60)
    
    async def print_account_info(self):
        """Print account information."""
        try:
            account = await self.trading_bot.broker.get_account()
            
            if self.console:
                table = Table(title="Account Info", show_header=False)
                table.add_column("Field", style="cyan")
                table.add_column("Value", style="green")
                
                table.add_row("Portfolio Value", self.format_currency(float(account['portfolio_value'])))
                table.add_row("Cash", self.format_currency(float(account['cash'])))
                table.add_row("Buying Power", self.format_currency(float(account['buying_power'])))
                table.add_row("Equity", self.format_currency(float(account['equity'])))
                table.add_row("Day Trade Count", str(account.get('daytrade_count', 'N/A')))
                
                self.console.print(table)
            else:
                print("\n--- Account Info ---")
                print(f"Portfolio Value: {self.format_currency(float(account['portfolio_value']))}")
                print(f"Cash: {self.format_currency(float(account['cash']))}")
                print(f"Buying Power: {self.format_currency(float(account['buying_power']))}")
                print(f"Equity: {self.format_currency(float(account['equity']))}")
                
        except Exception as e:
            if self.console:
                self.console.print(f"[red]Error getting account info: {e}[/red]")
            else:
                print(f"Error getting account info: {e}")
    
    async def print_positions(self):
        """Print current positions."""
        try:
            positions = await self.trading_bot.broker.get_positions()
            
            if not positions:
                if self.console:
                    self.console.print("\n[yellow]No open positions[/yellow]")
                else:
                    print("\n--- Positions: No open positions ---")
                return
            
            if self.console:
                table = Table(title="Open Positions")
                table.add_column("Symbol", style="cyan", bold=True)
                table.add_column("Qty", justify="right")
                table.add_column("Entry", justify="right")
                table.add_column("Current", justify="right")
                table.add_column("Value", justify="right")
                table.add_column("P&L", justify="right")
                table.add_column("P&L %", justify="right")
                
                total_pnl = 0
                total_value = 0
                
                for pos in positions:
                    symbol = pos['symbol']
                    qty = float(pos['qty'])
                    entry_price = float(pos['avg_entry_price'])
                    current_price = float(pos['current_price'])
                    market_value = float(pos['market_value'])
                    unrealized_pl = float(pos['unrealized_pl'])
                    unrealized_plpc = float(pos['unrealized_plpc']) * 100
                    
                    total_pnl += unrealized_pl
                    total_value += market_value
                    
                    pnl_style = "green" if unrealized_pl >= 0 else "red"
                    
                    table.add_row(
                        symbol,
                        f"{qty:.0f}",
                        self.format_currency(entry_price),
                        self.format_currency(current_price),
                        self.format_currency(market_value),
                        f"[{pnl_style}]{self.format_currency(unrealized_pl)}[/{pnl_style}]",
                        f"[{pnl_style}]{self.format_percent(unrealized_plpc)}[/{pnl_style}]"
                    )
                
                # Add totals row
                table.add_row("", "", "", "", 
                              self.format_currency(total_value),
                              self.format_currency(total_pnl),
                              "", style="bold")
                
                self.console.print(table)
            else:
                print("\n--- Open Positions ---")
                print(f"{'Symbol':<8} {'Qty':>8} {'Entry':>10} {'Current':>10} {'P&L':>12}")
                print("-" * 60)
                
                total_pnl = 0
                for pos in positions:
                    symbol = pos['symbol']
                    qty = float(pos['qty'])
                    entry_price = float(pos['avg_entry_price'])
                    current_price = float(pos['current_price'])
                    unrealized_pl = float(pos['unrealized_pl'])
                    total_pnl += unrealized_pl
                    
                    print(f"{symbol:<8} {qty:>8.0f} {entry_price:>10.2f} {current_price:>10.2f} {unrealized_pl:>12.2f}")
                
                print("-" * 60)
                print(f"{'Total P&L:':<36} {total_pnl:>12.2f}")
                
        except Exception as e:
            if self.console:
                self.console.print(f"[red]Error getting positions: {e}[/red]")
            else:
                print(f"Error getting positions: {e}")
    
    async def print_opportunities(self, opportunities: List[Dict]):
        """Print trading opportunities."""
        if not opportunities:
            if self.console:
                self.console.print("\n[yellow]No trading opportunities found[/yellow]")
            else:
                print("\n--- No trading opportunities ---")
            return
        
        if self.console:
            table = Table(title="Trading Opportunities")
            table.add_column("#", style="dim", width=2)
            table.add_column("Symbol", style="cyan", bold=True)
            table.add_column("Signal", style="magenta")
            table.add_column("Price", justify="right")
            table.add_column("Confidence", justify="right")
            table.add_column("Stop Loss", justify="right")
            table.add_column("Take Profit", justify="right")
            
            for i, opp in enumerate(opportunities[:15], 1):
                signal = opp['signal']
                signal_style = "green" if 'BUY' in signal else "red" if 'SELL' in signal else "white"
                
                table.add_row(
                    str(i),
                    opp['symbol'],
                    f"[{signal_style}]{signal}[/{signal_style}]",
                    self.format_currency(opp['price']),
                    f"{opp['confidence']*100:.0f}%",
                    self.format_currency(opp.get('stop_loss', 0)),
                    self.format_currency(opp.get('take_profit', 0))
                )
            
            self.console.print(table)
        else:
            print("\n--- Trading Opportunities ---")
            print(f"{'#':<3} {'Symbol':<8} {'Signal':<10} {'Price':>10} {'Confidence':>10}")
            print("-" * 50)
            
            for i, opp in enumerate(opportunities[:15], 1):
                print(f"{i:<3} {opp['symbol']:<8} {opp['signal']:<10} "
                      f"{opp['price']:>10.2f} {opp['confidence']*100:>9.0f}%")
    
    def print_trade_history(self):
        """Print trade history."""
        if not self.trading_bot.trade_history:
            if self.console:
                self.console.print("\n[yellow]No trades today[/yellow]")
            else:
                print("\n--- No trades today ---")
            return
        
        if self.console:
            table = Table(title="Trade History")
            table.add_column("Time", style="dim")
            table.add_column("Symbol", style="cyan")
            table.add_column("Side", style="magenta")
            table.add_column("Qty", justify="right")
            table.add_column("Entry", justify="right")
            table.add_column("Exit", justify="right")
            table.add_column("P&L", justify="right")
            table.add_column("P&L %", justify="right")
            
            total_pnl = 0
            for trade in self.trading_bot.trade_history[-20:]:  # Last 20 trades
                pnl_style = "green" if trade['pnl'] >= 0 else "red"
                total_pnl += trade['pnl']
                
                table.add_row(
                    trade['timestamp'].strftime("%H:%M:%S"),
                    trade['symbol'],
                    trade['side'].upper(),
                    f"{trade['quantity']:.0f}",
                    self.format_currency(trade['entry_price']),
                    self.format_currency(trade['exit_price']),
                    f"[{pnl_style}]{self.format_currency(trade['pnl'])}[/{pnl_style}]",
                    f"[{pnl_style}]{self.format_percent(trade['pnl_pct'])}[/{pnl_style}]"
                )
            
            table.add_row("", "", "", "", "", "",
                          self.format_currency(total_pnl), "", style="bold")
            
            self.console.print(table)
        else:
            print("\n--- Trade History ---")
            print(f"{'Time':<10} {'Symbol':<8} {'Side':<6} {'Qty':>6} {'P&L':>12}")
            print("-" * 50)
            
            total_pnl = 0
            for trade in self.trading_bot.trade_history[-20:]:
                total_pnl += trade['pnl']
                print(f"{trade['timestamp'].strftime('%H:%M:%S'):<10} "
                      f"{trade['symbol']:<8} {trade['side'].upper():<6} "
                      f"{trade['quantity']:>6.0f} {trade['pnl']:>12.2f}")
            
            print("-" * 50)
            print(f"{'Total P&L:':<36} {total_pnl:>12.2f}")
    
    async def print_market_status(self):
        """Print market status."""
        try:
            clock = await self.trading_bot.broker.get_market_clock()
            
            if self.console:
                is_open = clock['is_open']
                status_color = "green" if is_open else "red"
                status_text = "🟢 OPEN" if is_open else "🔴 CLOSED"
                
                panel = Panel(
                    f"[bold]Status:[/bold] {status_text}\n"
                    f"[bold]Next Open:[/bold] {clock['next_open']}\n"
                    f"[bold]Next Close:[/bold] {clock['next_close']}",
                    title="Market Status",
                    style=status_color
                )
                self.console.print(panel)
            else:
                print("\n--- Market Status ---")
                is_open = clock['is_open']
                print(f"Status: {'OPEN' if is_open else 'CLOSED'}")
                print(f"Next Open: {clock['next_open']}")
                print(f"Next Close: {clock['next_close']}")
                
        except Exception as e:
            if self.console:
                self.console.print(f"[red]Error getting market status: {e}[/red]")
            else:
                print(f"Error getting market status: {e}")
    
    async def display_full_dashboard(self):
        """Display complete dashboard."""
        self.clear_screen()
        self.print_header()
        
        await self.print_market_status()
        await self.print_account_info()
        await self.print_positions()
        
        # Scan for opportunities
        opportunities = await self.trading_bot.scan_opportunities()
        await self.print_opportunities(opportunities)
        
        self.print_trade_history()
        
        if self.console:
            self.console.print("\n[dim]Press 'r' to refresh, 'q' to quit[/dim]")
    
    async def run_interactive(self, refresh_interval: int = 30):
        """Run interactive dashboard."""
        self.running = True
        
        while self.running:
            await self.display_full_dashboard()
            
            # Wait for input or timeout
            try:
                import select
                import sys
                
                # Check for input with timeout
                if sys.stdin in select.select([sys.stdin], [], [], refresh_interval)[0]:
                    char = sys.stdin.read(1)
                    if char.lower() == 'q':
                        self.running = False
                        break
                    elif char.lower() == 'r':
                        continue  # Refresh immediately
            except:
                await asyncio.sleep(refresh_interval)
    
    async def run_live(self, refresh_interval: int = 5):
        """Run live updating dashboard using Rich."""
        if not RICH_AVAILABLE:
            await self.run_interactive(refresh_interval)
            return
        
        self.running = True
        
        while self.running:
            await self.display_full_dashboard()
            await asyncio.sleep(refresh_interval)


async def main():
    """Main entry point for dashboard."""
    # Create broker and trading bot
    broker = AlpacaBroker(paper=True)
    trading_bot = TradingBot(broker)
    
    # Initialize
    if not await trading_bot.initialize():
        logger.error("Failed to initialize trading bot")
        return
    
    # Create and run dashboard
    dashboard = TradingDashboard(trading_bot)
    
    try:
        await dashboard.run_interactive()
    except KeyboardInterrupt:
        logger.info("Dashboard stopped by user")
    finally:
        await trading_bot.shutdown()


if __name__ == '__main__':
    asyncio.run(main())