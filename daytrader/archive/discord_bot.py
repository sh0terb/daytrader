"""
Discord bot integration for trading bot.
"""
import asyncio
from datetime import datetime
from typing import Optional, Dict, List
import json
import discord
from discord.ext import commands

from trader import TradingBot
from broker import AlpacaBroker
from scanner import MarketScanner
from config import TRADE_SYMBOLS
from logger import logger


class DiscordTradingBot(commands.Bot):
    """Discord bot that interfaces with the trading bot."""
    
    def __init__(self, trading_bot: TradingBot, channel_id: int):
        # Set up bot with commands
        intents = discord.Intents.default()
        intents.message_content = True
        intents.guilds = True
        
        super().__init__(
            command_prefix='!',
            intents=intents,
            description="Day Trading Bot"
        )
        
        self.trading_bot = trading_bot
        self.channel_id = channel_id
        self.logger = logger
        self.running = False
        
    async def setup_hook(self):
        """Set up the bot."""
        self.logger.info("Discord bot setup complete")
    
    async def on_ready(self):
        """Called when bot is ready."""
        self.logger.info(f"Logged in as {self.user}")
        
        # Send startup message to trading channel
        channel = self.get_channel(self.channel_id)
        if channel:
            await channel.send("🤖 Trading bot started!")
            # Show initial portfolio status
            await self.send_portfolio_status(channel)
    
    async def send_trade_alert(self, channel, trade: Dict):
        """Send trade alert to Discord."""
        try:
            symbol = trade['symbol']
            side = trade['type'].upper()
            quantity = trade['quantity']
            price = trade['price']
            
            # Color based on side
            color = 0x00ff00 if side == 'BUY' else 0xff0000
            
            embed = discord.Embed(
                title=f"📊 Trade Alert: {side} {symbol}",
                color=color
            )
            
            embed.add_field(name="Symbol", value=symbol, inline=True)
            embed.add_field(name="Side", value=side, inline=True)
            embed.add_field(name="Quantity", value=str(quantity), inline=True)
            embed.add_field(name="Price", value=f"${price:.2f}", inline=True)
            embed.add_field(name="Total", value=f"${quantity * price:,.2f}", inline=True)
            
            if 'pnl' in trade:
                pnl = trade['pnl']
                pnl_pct = trade['pnl_pct']
                pnl_emoji = "📈" if pnl > 0 else "📉"
                embed.add_field(
                    name="P&L",
                    value=f"{pnl_emoji} ${pnl:.2f} ({pnl_pct:.2f}%)",
                    inline=False
                )
            
            embed.timestamp = datetime.now()
            
            await channel.send(embed=embed)
            
        except Exception as e:
            self.logger.error(f"Error sending trade alert: {e}")
    
    async def send_scan_results(self, channel, opportunities: List[Dict]):
        """Send scan results to Discord."""
        if not opportunities:
            await channel.send("No trading opportunities found.")
            return
        
        # Build message for top opportunities
        lines = ["🔍 **Trading Opportunities**\n"]
        
        for i, opp in enumerate(opportunities[:10], 1):
            signal_emoji = "🟢" if 'BUY' in opp['signal'] else "🔴" if 'SELL' in opp['signal'] else "⚪"
            
            lines.append(
                f"{i}. {signal_emoji} **{opp['symbol']}** - {opp['signal']}"
            )
            lines.append(
                f"   Price: ${opp['price']:.2f} | Confidence: {opp['confidence']*100:.0f}%"
            )
            if opp.get('stop_loss'):
                lines.append(
                    f"   SL: ${opp['stop_loss']:.2f} | TP: ${opp['take_profit']:.2f}"
                )
            lines.append("")
        
        # Split into multiple messages if too long
        message = "\n".join(lines)
        if len(message) > 2000:
            for i in range(0, len(message), 1900):
                await channel.send(message[i:i+1900])
        else:
            await channel.send(message)
    
    async def send_portfolio_status(self, channel):
        """Send portfolio status to Discord."""
        try:
            account = await self.trading_bot.broker.get_account()
            positions = await self.trading_bot.broker.get_positions()
            
            portfolio_value = float(account['portfolio_value'])
            cash = float(account['cash'])
            buying_power = float(account['buying_power'])
            equity = float(account['equity'])
            
            # Calculate total P&L
            total_pnl = 0
            position_lines = []
            
            for pos in positions:
                symbol = pos['symbol']
                qty = float(pos['qty'])
                avg_price = float(pos['avg_entry_price'])
                current_price = float(pos['current_price'])
                market_value = float(pos['market_value'])
                unrealized_pl = float(pos['unrealized_pl'])
                unrealized_plpc = float(pos['unrealized_plpc']) * 100
                
                total_pnl += unrealized_pl
                
                pnl_emoji = "📈" if unrealized_pl > 0 else "📉"
                position_lines.append(
                    f"• {symbol}: {qty} shares @ ${avg_price:.2f} "
                    f"({pnl_emoji} ${unrealized_pl:.2f}, {unrealized_plpc:.2f}%)"
                )
            
            embed = discord.Embed(
                title="📊 Portfolio Status",
                color=0x5865F2
            )
            
            embed.add_field(
                name="Portfolio Value",
                value=f"${portfolio_value:,.2f}",
                inline=True
            )
            embed.add_field(
                name="Cash",
                value=f"${cash:,.2f}",
                inline=True
            )
            embed.add_field(
                name="Buying Power",
                value=f"${buying_power:,.2f}",
                inline=True
            )
            embed.add_field(
                name="Equity",
                value=f"${equity:,.2f}",
                inline=True
            )
            embed.add_field(
                name="Total P&L",
                value=f"${total_pnl:,.2f}",
                inline=True
            )
            
            if position_lines:
                positions_text = "\n".join(position_lines[:10])
                if len(position_lines) > 10:
                    positions_text += f"\n... and {len(position_lines) - 10} more"
                embed.add_field(
                    name=f"Positions ({len(positions)})",
                    value=positions_text or "No open positions",
                    inline=False
                )
            else:
                embed.add_field(
                    name="Positions",
                    value="No open positions",
                    inline=False
                )
            
            embed.timestamp = datetime.now()
            
            await channel.send(embed=embed)
            
        except Exception as e:
            self.logger.error(f"Error sending portfolio status: {e}")
            await channel.send(f"Error getting portfolio status: {e}")
    
    async def send_market_status(self, channel):
        """Send market status to Discord."""
        try:
            clock = await self.trading_bot.broker.get_market_clock()
            
            is_open = clock['is_open']
            status_emoji = "🟢" if is_open else "🔴"
            
            embed = discord.Embed(
                title="📅 Market Status",
                color=0x00ff00 if is_open else 0xff0000
            )
            
            embed.add_field(
                name="Status",
                value=f"{status_emoji} {'Open' if is_open else 'Closed'}",
                inline=True
            )
            embed.add_field(
                name="Next Open",
                value=clock['next_open'],
                inline=True
            )
            embed.add_field(
                name="Next Close",
                value=clock['next_close'],
                inline=True
            )
            
            embed.timestamp = datetime.now()
            
            await channel.send(embed=embed)
            
        except Exception as e:
            self.logger.error(f"Error sending market status: {e}")
            await channel.send(f"Error getting market status: {e}")
    
    async def send_daily_summary(self, channel):
        """Send daily trading summary."""
        try:
            history = self.trading_bot.trade_history
            
            if not history:
                await channel.send("No trades today.")
                return
            
            total_pnl = sum(t['pnl'] for t in history)
            win_count = sum(1 for t in history if t['pnl'] > 0)
            loss_count = len(history) - win_count
            win_rate = (win_count / len(history) * 100) if history else 0
            
            # Get account info
            account = await self.trading_bot.broker.get_account()
            portfolio_value = float(account['portfolio_value'])
            
            embed = discord.Embed(
                title="📊 Daily Trading Summary",
                color=0xFFD700
            )
            
            embed.add_field(name="Total Trades", value=str(len(history)), inline=True)
            embed.add_field(name="Winners", value=str(win_count), inline=True)
            embed.add_field(name="Losers", value=str(loss_count), inline=True)
            embed.add_field(name="Win Rate", value=f"{win_rate:.1f}%", inline=True)
            embed.add_field(name="Total P&L", value=f"${total_pnl:,.2f}", inline=True)
            embed.add_field(name="Portfolio Value", value=f"${portfolio_value:,.2f}", inline=True)
            
            # Recent trades
            recent_trades = history[-5:]
            if recent_trades:
                trades_text = []
                for trade in recent_trades:
                    pnl_emoji = "📈" if trade['pnl'] > 0 else "📉"
                    trades_text.append(
                        f"{pnl_emoji} {trade['side'].upper()} {trade['symbol']}: ${trade['pnl']:.2f} ({trade['pnl_pct']:.2f}%)"
                    )
                embed.add_field(
                    name="Recent Trades",
                    value="\n".join(trades_text),
                    inline=False
                )
            
            embed.timestamp = datetime.now()
            
            await channel.send(embed=embed)
            
        except Exception as e:
            self.logger.error(f"Error sending daily summary: {e}")
            await channel.send(f"Error getting daily summary: {e}")
    
    # Discord Commands
    
    @commands.command(name='status', aliases=['portfolio'])
    async def status_command(self, ctx):
        """Show portfolio status."""
        await self.send_portfolio_status(ctx.channel)
    
    @commands.command(name='scan')
    async def scan_command(self, ctx):
        """Scan for trading opportunities."""
        await ctx.send("🔍 Scanning for opportunities...")
        opportunities = await self.trading_bot.scan_opportunities()
        await self.send_scan_results(ctx.channel, opportunities)
    
    @commands.command(name='market')
    async def market_command(self, ctx):
        """Show market status."""
        await self.send_market_status(ctx.channel)
    
    @commands.command(name='positions')
    async def positions_command(self, ctx):
        """Show current positions."""
        positions = await self.trading_bot.broker.get_positions()
        
        if positions:
            embed = discord.Embed(
                title="📊 Current Positions",
                color=0x5865F2
            )
            
            for pos in positions[:20]:  # Limit to 20 positions
                symbol = pos['symbol']
                qty = float(pos['qty'])
                avg_price = float(pos['avg_entry_price'])
                current_price = float(pos['current_price'])
                unrealized_pl = float(pos['unrealized_pl'])
                unrealized_plpc = float(pos['unrealized_plpc']) * 100
                
                pnl_emoji = "📈" if unrealized_pl > 0 else "📉"
                
                embed.add_field(
                    name=symbol,
                    value=f"{qty} shares @ ${avg_price:.2f}\n"
                         f"Current: ${current_price:.2f}\n"
                         f"P&L: {pnl_emoji} ${unrealized_pl:.2f} ({unrealized_plpc:.2f}%)",
                    inline=True
                )
            
            await ctx.send(embed=embed)
        else:
            await ctx.send("No open positions.")
    
    @commands.command(name='buy')
    async def buy_command(self, ctx, symbol: str, quantity: int = 1):
        """Buy a stock."""
        symbol = symbol.upper()
        
        price = await self.trading_bot.broker.get_current_price(symbol)
        if price:
            await ctx.send(f"Buying {quantity} shares of {symbol} at ${price:.2f}...")
            
            # Execute trade
            opportunities = await self.trading_bot.scan_opportunities()
            for opp in opportunities:
                if opp['symbol'] == symbol:
                    await self.trading_bot.execute_signal(opp, quantity)
                    break
            
            await ctx.send(f"✅ Order placed for {quantity} shares of {symbol}")
        else:
            await ctx.send(f"❌ Could not get price for {symbol}")
    
    @commands.command(name='sell')
    async def sell_command(self, ctx, symbol: str):
        """Sell a position."""
        symbol = symbol.upper()
        positions = await self.trading_bot.broker.get_positions()
        
        pos = next((p for p in positions if p['symbol'] == symbol), None)
        if pos:
            quantity = int(float(pos['qty']))
            price = float(pos['current_price'])
            
            await ctx.send(f"Selling {quantity} shares of {symbol} at ${price:.2f}...")
            await self.trading_bot.broker.place_market_order(symbol, 'sell', quantity)
            await ctx.send(f"✅ Sold {quantity} shares of {symbol}")
        else:
            await ctx.send(f"❌ No position in {symbol}")
    
    @commands.command(name='summary')
    async def summary_command(self, ctx):
        """Show daily summary."""
        await self.send_daily_summary(ctx.channel)
    
    @commands.command(name='closeall')
    async def closeall_command(self, ctx):
        """Close all positions."""
        positions = await self.trading_bot.broker.get_positions()
        if positions:
            await ctx.send(f"Closing {len(positions)} positions...")
            await self.trading_bot.broker.close_all_positions()
            await ctx.send("✅ All positions closed.")
        else:
            await ctx.send("No positions to close.")
    
    @commands.command(name='trailing_stop', aliases=['trail'])
    async def trailing_stop_command(self, ctx, symbol: str, trail_percent: float = 5.0):
        """Set a trailing stop order."""
        symbol = symbol.upper()
        
        # Get current position
        position = await self.trading_bot.broker.get_position(symbol)
        
        if not position:
            await ctx.send(f"❌ No position found for **{symbol}**")
            return
        
        qty = int(float(position['qty']))
        current_price = float(position['current_price'])
        
        try:
            order = await self.trading_bot.broker.place_trailing_stop(
                symbol=symbol,
                qty=qty,
                trail_percent=trail_percent
            )
            
            embed = discord.Embed(
                title="📉 Trailing Stop Order",
                color=0x00ff00
            )
            
            embed.add_field(name="Symbol", value=symbol, inline=True)
            embed.add_field(name="Quantity", value=f"{qty} shares", inline=True)
            embed.add_field(name="Trail Percent", value=f"{trail_percent}%", inline=True)
            embed.add_field(name="Current Price", value=f"${current_price:.2f}", inline=True)
            embed.add_field(
                name="Initial Stop",
                value=f"${current_price * (1 - trail_percent/100):.2f}",
                inline=True
            )
            embed.add_field(name="Order ID", value=order.get('id', 'N/A'), inline=False)
            
            await ctx.send(embed=embed)
            
        except Exception as e:
            await ctx.send(f"❌ Error setting trailing stop: {e}")
    
    @commands.command(name='cancel_trail')
    async def cancel_trail_command(self, ctx, symbol: str):
        """Cancel trailing stop orders for a symbol."""
        symbol = symbol.upper()
        
        try:
            cancelled = await self.trading_bot.broker.cancel_trailing_stops(symbol)
            if cancelled > 0:
                await ctx.send(f"✅ Cancelled {cancelled} trailing stop order(s) for **{symbol}**")
            else:
                await ctx.send(f"No trailing stop orders found for **{symbol}**")
        except Exception as e:
            await ctx.send(f"❌ Error cancelling trailing stops: {e}")
    
    @commands.command(name='update_trail')
    async def update_trail_command(self, ctx, symbol: str, new_percent: float):
        """Update trailing stop percentage."""
        symbol = symbol.upper()
        
        try:
            # Get existing orders
            orders = await self.trading_bot.broker.get_open_orders(symbol)
            trail_orders = [o for o in orders if 'trail' in str(o.get('type', '')).lower() or o.get('trail_percent')]
            
            if not trail_orders:
                await ctx.send(f"No trailing stop orders found for **{symbol}**")
                return
            
            # Update the first trailing stop
            order_id = trail_orders[0]['id']
            updated = await self.trading_bot.broker.update_trailing_stop(
                symbol=symbol,
                order_id=order_id,
                new_trail_percent=new_percent
            )
            
            await ctx.send(
                f"✅ Updated trailing stop for **{symbol}** to **{new_percent}%**\n"
                f"New Order ID: {updated.get('id', 'N/A')}"
            )
        except Exception as e:
            await ctx.send(f"❌ Error updating trailing stop: {e}")
    
    @commands.command(name='orders')
    async def orders_command(self, ctx, symbol: str = None):
        """Show open orders."""
        orders = await self.trading_bot.broker.get_open_orders(symbol)
        
        if not orders:
            await ctx.send("No open orders." + (f" for {symbol}" if symbol else ""))
            return
        
        embed = discord.Embed(
            title="📋 Open Orders",
            color=0x5865F2
        )
        
        for order in orders[:10]:  # Limit to 10 orders
            order_type = order.get('type', 'unknown')
            order_info = (
                f"Type: {order_type}\n"
                f"Side: {order['side']}\n"
                f"Qty: {order.get('qty', '?')}\n"
            )
            if order.get('trail_percent'):
                order_info += f"Trail: {order['trail_percent']}%\n"
            order_info += f"Status: {order['status']}\n"
            order_info += f"ID: {order['id'][:12]}..."
            
            embed.add_field(
                name=order['symbol'],
                value=order_info,
                inline=True
            )
        
        await ctx.send(embed=embed)
    
    @commands.command(name='help')
    async def help_command(self, ctx):
        """Show help."""
        help_text = """
**Trading Bot Commands:**

📊 **Status & Info:**
• `!status` / `!portfolio` - Show portfolio status
• `!positions` - Show current positions
• `!market` - Show market status
• `!summary` - Show daily summary
• `!orders [symbol]` - Show open orders

🔍 **Scanning:**
• `!scan` - Scan for opportunities

💹 **Trading:**
• `!buy <symbol> [qty]` - Buy symbol
• `!sell <symbol>` - Sell position
• `!closeall` - Close all positions

📉 **Risk Management:**
• `!trailing_stop <symbol> [percent]` - Set trailing stop (default: 5%)
• `!cancel_trail <symbol>` - Cancel trailing stops
• `!update_trail <symbol> <percent>` - Update trailing stop

🤖 **Bot:**
• `!start` - Start auto trading
• `!stop` - Stop auto trading
• `!help` - Show this help

**Examples:**
• `!trailing_stop SPY 5` - Set 5% trailing stop on SPY
• `!trailing_stop AAPL 3` - Set 3% trailing stop on AAPL
• `!update_trail SPY 2` - Tighten to 2% trail
• `!cancel_trail SPY` - Remove trailing stop
"""
        await ctx.send(help_text)
    
    @commands.command(name='start')
    async def start_command(self, ctx):
        """Start auto trading."""
        if self.running:
            await ctx.send("⚠️ Auto trading is already running.")
            return
        
        self.running = True
        await ctx.send("🚀 Auto trading started! Use `!stop` to stop.")
        
        # Start trading loop in background
        self.trading_task = asyncio.create_task(self.trading_loop(ctx.channel))
    
    @commands.command(name='stop')
    async def stop_command(self, ctx):
        """Stop auto trading."""
        if not self.running:
            await ctx.send("⚠️ Auto trading is not running.")
            return
        
        self.running = False
        await ctx.send("🛑 Auto trading stopped.")
        
        if hasattr(self, 'trading_task'):
            self.trading_task.cancel()
    
    async def trading_loop(self, channel):
        """Main trading loop."""
        while self.running:
            try:
                # Scan for opportunities
                opportunities = await self.trading_bot.scan_opportunities()
                
                # Send updates
                await self.send_scan_results(channel, opportunities)
                
                # Execute signals
                for opp in opportunities[:3]:  # Limit to top 3
                    await self.trading_bot.execute_signal(opp)
                    await self.send_trade_alert(channel, {
                        'symbol': opp['symbol'],
                        'type': opp['signal'],
                        'quantity': opp.get('quantity', 1),
                        'price': opp['price']
                    })
                
                # Wait before next scan
                await asyncio.sleep(60)  # 1 minute interval
                
            except asyncio.CancelledError:
                break
            except Exception as e:
                self.logger.error(f"Error in trading loop: {e}")
                await channel.send(f"⚠️ Error in trading loop: {e}")
                await asyncio.sleep(30)  # Wait before retry


async def main():
    """Main entry point for Discord bot."""
    import os
    
    # Get Discord token and channel from environment
    discord_token = os.environ.get('DISCORD_TOKEN')
    channel_id = int(os.environ.get('DISCORD_CHANNEL_ID', '0'))
    
    if not discord_token:
        logger.error("DISCORD_TOKEN environment variable not set")
        return
    
    if not channel_id:
        logger.error("DISCORD_CHANNEL_ID environment variable not set")
        return
    
    # Create broker and trading bot
    broker = AlpacaBroker(paper=True)
    trading_bot = TradingBot(broker)
    
    # Initialize
    if not await trading_bot.initialize():
        logger.error("Failed to initialize trading bot")
        return
    
    # Create Discord bot
    discord_bot = DiscordTradingBot(trading_bot, channel_id)
    
    # Set up callback for trade alerts
    trading_bot.on_trade = lambda trade: asyncio.create_task(
        discord_bot.send_trade_alert(discord_bot.get_channel(channel_id), trade)
    )
    
    # Start the bot
    logger.info("Starting Discord bot...")
    await discord_bot.start(discord_token)


if __name__ == '__main__':
    asyncio.run(main())