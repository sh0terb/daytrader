#!/usr/bin/env python3
"""
Main entry point for Day Trading Bot.

Usage:
    python main.py [options]

Options:
    --paper          Use paper trading (default)
    --live           Use live trading (requires API keys)
    --scan           Run a single scan and exit
    --dashboard      Run the terminal dashboard
    --discord        Run with Discord integration
    --auto           Run continuous auto-trading
    --backtest       Run backtesting mode
"""

import asyncio
import sys
import argparse
from datetime import datetime

from broker import AlpacaBroker
from trader import TradingBot
from scanner import MarketScanner
from dashboard import TradingDashboard
from discord_bot import DiscordTradingBot
from config import TRADE_SYMBOLS, CHECK_API_KEYS
from logger import logger


def parse_args():
    """Parse command line arguments."""
    parser = argparse.ArgumentParser(
        description='Day Trading Bot - Automated trading system',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
    python main.py --paper --scan          # Run single scan in paper mode
    python main.py --paper --dashboard      # Run dashboard in paper mode
    python main.py --paper --auto           # Run auto trading in paper mode
    python main.py --live --scan            # Run scan in live mode (be careful!)
        """
    )
    
    parser.add_argument('--paper', action='store_true', default=True,
                        help='Use paper trading account (default)')
    parser.add_argument('--live', action='store_true',
                        help='Use live trading account (use with caution!)')
    parser.add_argument('--scan', action='store_true',
                        help='Run a single scan and exit')
    parser.add_argument('--dashboard', action='store_true',
                        help='Run interactive terminal dashboard')
    parser.add_argument('--discord', action='store_true',
                        help='Run with Discord integration')
    parser.add_argument('--auto', action='store_true',
                        help='Run continuous auto-trading')
    parser.add_argument('--backtest', action='store_true',
                        help='Run backtesting mode')
    parser.add_argument('--symbols', nargs='+',
                        help='Override default trading symbols')
    parser.add_argument('--interval', type=int, default=60,
                        help='Scan interval in seconds (default: 60)')
    
    return parser.parse_args()


async def run_scan(broker: AlpacaBroker, symbols=None):
    """Run a single scan."""
    logger.info("Running single scan...")
    
    scanner = MarketScanner(broker)
    opportunities = await scanner.scan_all(symbols)
    
    if opportunities:
        logger.info(f"Found {len(opportunities)} opportunities:")
        for i, opp in enumerate(opportunities[:10], 1):
            signal = opp['signal']
            symbol = opp['symbol']
            confidence = opp['confidence']
            price = opp['price']
            logger.info(f"  {i}. {symbol}: {signal} (confidence: {confidence:.2f}, price: ${price:.2f})")
    else:
        logger.info("No opportunities found")
    
    # Also get market status
    status = await scanner.get_market_status()
    if status:
        logger.info(f"Market open: {status['market_open']}")
        logger.info(f"Buying power: ${status['buying_power']:,.2f}")
        logger.info(f"Current positions: {status['positions_count']}")
    
    return opportunities


async def run_dashboard(broker: AlpacaBroker):
    """Run the terminal dashboard."""
    trading_bot = TradingBot(broker)
    
    if not await trading_bot.initialize():
        logger.error("Failed to initialize trading bot")
        return
    
    dashboard = TradingDashboard(trading_bot)
    
    try:
        await dashboard.run_interactive()
    except KeyboardInterrupt:
        logger.info("Dashboard stopped")
    finally:
        await trading_bot.shutdown()


async def run_auto_trading(broker: AlpacaBroker, interval: int = 60):
    """Run continuous auto-trading."""
    trading_bot = TradingBot(broker)
    
    if not await trading_bot.initialize():
        logger.error("Failed to initialize trading bot")
        return
    
    logger.info(f"Starting auto-trading with {interval} second interval...")
    logger.warning("Auto-trading is enabled. Press Ctrl+C to stop.")
    
    try:
        await trading_bot.run_continuous(interval)
    except KeyboardInterrupt:
        logger.info("Stopping auto-trading...")
    finally:
        await trading_bot.shutdown()


async def run_discord_bot(broker: AlpacaBroker, channel_id: str = None):
    """Run with Discord integration."""
    # Channel ID would come from config or env
    channel_id = channel_id or "trading-channel"
    
    trading_bot = TradingBot(broker)
    
    if not await trading_bot.initialize():
        logger.error("Failed to initialize trading bot")
        return
    
    discord_bot = DiscordTradingBot(trading_bot, channel_id)
    
    # Set up callbacks
    trading_bot.on_trade = discord_bot.send_trade_alert
    
    try:
        # Send startup message
        await discord_bot.send_message("🤖 Trading bot started!")
        await discord_bot.send_portfolio_status()
        
        # Run continuous trading
        await trading_bot.run_continuous()
        
    except KeyboardInterrupt:
        logger.info("Stopping...")
    finally:
        await trading_bot.shutdown()


async def run_backtest(broker: AlpacaBroker, symbols=None):
    """Run backtesting mode."""
    logger.info("Backtesting mode not yet implemented")
    logger.info("To backtest a strategy, use:")
    logger.info("  from backtest import Backtester")
    logger.info("  backtester = Backtester()")
    logger.info("  results = backtester.run_backtest('SPY', '2024-01-01', '2024-12-31')")


async def main():
    """Main entry point."""
    args = parse_args()
    
    # Check API keys
    if not CHECK_API_KEYS():
        logger.error("API keys not found. Please set environment variables:")
        logger.error("  ALPACA_API_KEY=your_key")
        logger.error("  ALPACA_SECRET_KEY=your_secret")
        logger.error("\nOr create a .env file with these values")
        sys.exit(1)
    
    # Determine trading mode
    paper = not args.live
    if args.live:
        logger.warning("⚠️ LIVE TRADING MODE ENABLED ⚠️")
        logger.warning("This will use real money. Be careful!")
        response = input("Are you sure you want to continue? (yes/no): ")
        if response.lower() != 'yes':
            logger.info("Aborted")
            sys.exit(0)
    
    # Create broker
    broker = AlpacaBroker(paper=paper)
    
    # Override symbols if specified
    symbols = args.symbols if args.symbols else None
    
    # Run appropriate mode
    try:
        if args.scan:
            await run_scan(broker, symbols)
        
        elif args.dashboard:
            await run_dashboard(broker)
        
        elif args.auto:
            await run_auto_trading(broker, args.interval)
        
        elif args.discord:
            await run_discord_bot(broker)
        
        elif args.backtest:
            await run_backtest(broker, symbols)
        
        else:
            # Default: run single scan
            logger.info("No mode specified. Running single scan...")
            logger.info("Use --help to see available options")
            logger.info("")
            await run_scan(broker, symbols)
    
    except Exception as e:
        logger.error(f"Error in main: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)


if __name__ == '__main__':
    asyncio.run(main())