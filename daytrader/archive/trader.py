"""
Main trading engine for day trading bot.
"""
import asyncio
from datetime import datetime, timedelta
from typing import List, Dict, Optional, Callable
import pandas as pd

from broker import AlpacaBroker
from strategy import Strategy, TradeSignal, Signal, MomentumStrategy
from scanner import MarketScanner, ContinuousScanner
from config import (
    MAX_POSITIONS, MAX_POSITION_SIZE, MAX_TRADES_PER_DAY,
    STOP_LOSS_PERCENT, TAKE_PROFIT_PERCENT, RISK_PER_TRADE,
    MAX_CAPITAL_DEPLOYMENT
)
from logger import logger


class TradingBot:
    """Main trading bot that orchestrates all components."""
    
    def __init__(self, broker: AlpacaBroker, strategy: Optional[Strategy] = None):
        self.broker = broker
        self.strategy = strategy or MomentumStrategy()
        self.scanner = MarketScanner(broker, self.strategy)
        self.logger = logger
        
        # Tracking
        self.trades_today = 0
        self.positions = {}
        self.pending_orders = {}
        self.trade_history = []
        
        # Callbacks
        self.on_trade: Optional[Callable] = None
        self.on_signal: Optional[Callable] = None
    
    async def initialize(self) -> bool:
        """Initialize the trading bot."""
        try:
            # Check market status
            is_open = await self.broker.is_market_open()
            self.logger.info(f"Market open: {is_open}")
            
            # Get account info
            account = await self.broker.get_account()
            self.logger.info(f"Buying power: ${account['buying_power']:,.2f}")
            self.logger.info(f"Portfolio value: ${account['portfolio_value']:,.2f}")
            
            # Get current positions
            positions = await self.broker.get_positions()
            self.positions = {pos['symbol']: pos for pos in positions}
            self.logger.info(f"Current positions: {len(self.positions)}")
            
            return True
        except Exception as e:
            self.logger.error(f"Failed to initialize: {e}")
            return False
    
    async def scan_opportunities(self) -> List[Dict]:
        """Scan for trading opportunities."""
        self.logger.info("Scanning for opportunities...")
        opportunities = await self.scanner.scan_all()
        
        if opportunities:
            self.logger.info(f"Found {len(opportunities)} opportunities")
            for opp in opportunities[:5]:  # Log top 5
                self.logger.info(
                    f"  {opp['symbol']}: {opp['signal']} "
                    f"(confidence: {opp['confidence']:.2f}, "
                    f"price: ${opp['price']:.2f})"
                )
        
        # Call callback if set
        if self.on_signal and opportunities:
            await self.on_signal(opportunities)
        
        return opportunities
    
    async def execute_signal(self, signal: Dict, quantity: Optional[int] = None) -> Optional[Dict]:
        """Execute a trading signal."""
        symbol = signal['symbol']
        signal_type = signal['signal']
        price = signal['price']
        
        # Check trade limits
        if self.trades_today >= MAX_TRADES_PER_DAY:
            self.logger.warning(f"Daily trade limit reached ({MAX_TRADES_PER_DAY})")
            return None
        
        # Check position limits
        if len(self.positions) >= MAX_POSITIONS and 'BUY' in signal_type:
            self.logger.warning(f"Position limit reached ({MAX_POSITIONS})")
            return None
        
        # Get current price
        current_price = await self.broker.get_current_price(symbol)
        if not current_price:
            self.logger.error(f"Could not get current price for {symbol}")
            return None
        
        # Determine order type and side
        if 'BUY' in signal_type:
            # Calculate position size
            account = await self.broker.get_account()
            buying_power = account['buying_power']
            
            # Risk-based position sizing
            if quantity is None:
                max_risk_amount = buying_power * (RISK_PER_TRADE / 100)
                stop_loss_price = signal.get('stop_loss', current_price * (1 - STOP_LOSS_PERCENT / 100))
                risk_per_share = current_price - stop_loss_price
                
                if risk_per_share > 0:
                    quantity = int(max_risk_amount / risk_per_share)
                    quantity = min(quantity, MAX_POSITION_SIZE)
                else:
                    quantity = 1  # Minimum
                
                # Also cap by available capital
                max_affordable = int(buying_power * 0.95 / current_price)
                quantity = min(quantity, max_affordable)
            
            if quantity <= 0:
                self.logger.warning(f"Cannot buy {symbol}: insufficient buying power")
                return None
            
            # Check capital deployment limit
            portfolio_value = account['portfolio_value']
            current_deployed = sum(
                pos['market_value'] for pos in self.positions.values()
            )
            new_position_value = quantity * current_price
            max_allowed = portfolio_value * MAX_CAPITAL_DEPLOYMENT
            
            if current_deployed + new_position_value > max_allowed:
                deployed_pct = (current_deployed / portfolio_value) * 100
                self.logger.warning(
                    f"Capital deployment limit reached: "
                    f"${current_deployed:,.0f} deployed ({deployed_pct:.1f}% of portfolio), "
                    f"max is {MAX_CAPITAL_DEPLOYMENT * 100:.0f}%"
                )
                return None
            
            # Place order
            try:
                order = await self.broker.place_market_order(symbol, 'buy', quantity)
                
                # Set stop loss if configured
                if signal.get('stop_loss') and 'STOP' not in signal_type:
                    await asyncio.sleep(1)  # Wait for order to fill
                    try:
                        await self.broker.place_stop_loss(
                            symbol, quantity, signal['stop_loss']
                        )
                    except Exception as e:
                        self.logger.warning(f"Could not set stop loss: {e}")
                
                self.trades_today += 1
                self.pending_orders[order['id']] = {
                    'symbol': symbol,
                    'side': 'buy',
                    'quantity': quantity,
                    'price': current_price,
                    'timestamp': datetime.now()
                }
                
                self.logger.info(
                    f"BUY {quantity} shares of {symbol} at ${current_price:.2f} "
                    f"(order id: {order['id']})"
                )
                
                # Call callback if set
                if self.on_trade:
                    await self.on_trade({
                        'type': 'buy',
                        'symbol': symbol,
                        'quantity': quantity,
                        'price': current_price,
                        'order_id': order['id']
                    })
                
                return order
                
            except Exception as e:
                self.logger.error(f"Error executing buy for {symbol}: {e}")
                return None
        
        elif 'SELL' in signal_type:
            # Check if we have a position
            if symbol not in self.positions:
                self.logger.debug(f"No position to sell for {symbol}")
                return None
            
            position = self.positions[symbol]
            quantity = int(position['qty'])
            
            if quantity <= 0:
                self.logger.warning(f"No shares to sell for {symbol}")
                return None
            
            try:
                order = await self.broker.place_market_order(symbol, 'sell', quantity)
                
                self.trades_today += 1
                
                # Calculate P&L
                pnl = (current_price - position['avg_price']) * quantity
                pnl_pct = (current_price - position['avg_price']) / position['avg_price'] * 100
                
                self.logger.info(
                    f"SELL {quantity} shares of {symbol} at ${current_price:.2f} "
                    f"(P&L: ${pnl:.2f}, {pnl_pct:.2f}%)"
                )
                
                # Record trade
                self.trade_history.append({
                    'symbol': symbol,
                    'side': 'sell',
                    'quantity': quantity,
                    'entry_price': position['avg_price'],
                    'exit_price': current_price,
                    'pnl': pnl,
                    'pnl_pct': pnl_pct,
                    'timestamp': datetime.now()
                })
                
                # Remove from positions tracking
                del self.positions[symbol]
                
                # Call callback if set
                if self.on_trade:
                    await self.on_trade({
                        'type': 'sell',
                        'symbol': symbol,
                        'quantity': quantity,
                        'price': current_price,
                        'pnl': pnl,
                        'pnl_pct': pnl_pct,
                        'order_id': order['id']
                    })
                
                return order
                
            except Exception as e:
                self.logger.error(f"Error executing sell for {symbol}: {e}")
                return None
        
        return None
    
    async def execute_opportunities(self, opportunities: List[Dict],
                                    max_trades: int = 3) -> List[Dict]:
        """Execute top opportunities."""
        executed = []
        
        # Filter buy opportunities and sort by confidence
        buy_opps = [o for o in opportunities if 'BUY' in o['signal']]
        buy_opps.sort(key=lambda x: x['confidence'], reverse=True)
        
        # Execute top opportunities
        for opp in buy_opps[:max_trades]:
            result = await self.execute_signal(opp)
            if result:
                executed.append(result)
        
        # Check existing positions for sell signals
        for symbol, position in self.positions.items():
            for opp in opportunities:
                if opp['symbol'] == symbol and 'SELL' in opp['signal']:
                    if opp['confidence'] > 0.5:  # Only sell on high confidence
                        result = await self.execute_signal(opp)
                        if result:
                            executed.append(result)
                        break
        
        return executed
    
    async def manage_positions(self) -> List[Dict]:
        """Manage existing positions (stop loss, take profit)."""
        actions = []
        
        for symbol, position in self.positions.items():
            current_price = await self.broker.get_current_price(symbol)
            if not current_price:
                continue
            
            entry_price = position['avg_price']
            pnl_pct = (current_price - entry_price) / entry_price * 100
            
            # Check stop loss
            if pnl_pct <= -STOP_LOSS_PERCENT:
                self.logger.warning(f"Stop loss triggered for {symbol} ({pnl_pct:.2f}%)")
                qty = int(position['qty'])
                order = await self.broker.place_market_order(symbol, 'sell', qty)
                
                if order:
                    actions.append({
                        'symbol': symbol,
                        'action': 'stop_loss',
                        'pnl_pct': pnl_pct
                    })
                    del self.positions[symbol]
            
            # Check take profit
            elif pnl_pct >= TAKE_PROFIT_PERCENT:
                self.logger.info(f"Take profit triggered for {symbol} ({pnl_pct:.2f}%)")
                qty = int(position['qty'])
                order = await self.broker.place_market_order(symbol, 'sell', qty)
                
                if order:
                    actions.append({
                        'symbol': symbol,
                        'action': 'take_profit',
                        'pnl_pct': pnl_pct
                    })
                    del self.positions[symbol]
        
        return actions
    
    async def update_positions(self) -> None:
        """Update positions from broker."""
        positions = await self.broker.get_positions()
        self.positions = {pos['symbol']: pos for pos in positions}
    
    async def run_once(self) -> Dict:
        """Run one iteration of the trading loop."""
        try:
            # Check market status
            if not await self.broker.is_market_open():
                self.logger.info("Market is closed")
                return {'status': 'closed'}
            
            # Update positions
            await self.update_positions()
            
            # Manage existing positions
            position_actions = await self.manage_positions()
            
            # Scan for opportunities
            opportunities = await self.scan_opportunities()
            
            # Execute opportunities
            executed = await self.execute_opportunities(opportunities)
            
            return {
                'status': 'success',
                'opportunities': len(opportunities),
                'executed': len(executed),
                'position_actions': position_actions
            }
            
        except Exception as e:
            self.logger.error(f"Error in trading loop: {e}")
            return {'status': 'error', 'error': str(e)}
    
    async def run_continuous(self, interval_seconds: int = 60) -> None:
        """Run continuous trading loop."""
        self.logger.info("Starting continuous trading...")
        
        while True:
            try:
                result = await self.run_once()
                self.logger.info(f"Trading cycle result: {result}")
                
                # Wait for next cycle
                await asyncio.sleep(interval_seconds)
                
            except KeyboardInterrupt:
                self.logger.info("Stopping trading...")
                break
            except Exception as e:
                self.logger.error(f"Error in continuous trading: {e}")
                await asyncio.sleep(5)
    
    async def shutdown(self) -> None:
        """Graceful shutdown."""
        self.logger.info("Shutting down...")
        
        # Cancel pending orders
        if self.pending_orders:
            self.logger.info(f"Cancelling {len(self.pending_orders)} pending orders...")
            await self.broker.cancel_all_orders()
        
        # Log summary
        if self.trade_history:
            total_pnl = sum(t['pnl'] for t in self.trade_history)
            win_count = sum(1 for t in self.trade_history if t['pnl'] > 0)
            loss_count = len(self.trade_history) - win_count
            
            self.logger.info(f"Trading summary:")
            self.logger.info(f"  Total trades: {len(self.trade_history)}")
            self.logger.info(f"  Winners: {win_count}, Losers: {loss_count}")
            self.logger.info(f"  Total P&L: ${total_pnl:.2f}")
            if len(self.trade_history) > 0:
                win_rate = win_count / len(self.trade_history) * 100
                self.logger.info(f"  Win rate: {win_rate:.1f}%")


async def main():
    """Main entry point."""
    # Create broker
    broker = AlpacaBroker(paper=True)
    
    # Create trading bot
    bot = TradingBot(broker)
    
    # Initialize
    if not await bot.initialize():
        logger.error("Failed to initialize")
        return
    
    # Run one cycle
    result = await bot.run_once()
    logger.info(f"Result: {result}")
    
    # Shutdown
    await bot.shutdown()


if __name__ == '__main__':
    asyncio.run(main())