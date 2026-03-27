#!/usr/bin/env python3
"""
OpenClaw DayTrader Bot
A comprehensive day trading bot that manages portfolio, market analysis, and risk
"""

import json
import time
import logging
import argparse
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any
from dataclasses import dataclass, asdict
import requests
import pandas as pd
import numpy as np

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('/home/sh0ter/.openclaw/workspace/daytrader/trading.log'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

# Import yfinance for real-time data
import yfinance as yf

@dataclass
class Position:
    """Represents a portfolio position"""
    symbol: str
    shares: int
    avg_cost_basis: float
    current_price: float
    
    @property
    def market_value(self) -> float:
        return self.shares * self.current_price
    
    @property
    def unrealized_pl(self) -> float:
        return (self.current_price - self.avg_cost_basis) * self.shares
    
    @property
    def unrealized_pl_percent(self) -> float:
        return ((self.current_price - self.avg_cost_basis) / self.avg_cost_basis) * 100

class StateManager:
    """Manages all state files for the trading bot"""
    
    def __init__(self, workspace_path: str):
        self.workspace_path = workspace_path
        self.state_files = {
            'portfolio': f"{workspace_path}/portfolio_state.json",
            'market': f"{workspace_path}/market_state.json", 
            'trading': f"{workspace_path}/trading_state.json",
            'risk': f"{workspace_path}/risk_state.json",
            'config': f"{workspace_path}/config_state.json"
        }
    
    def load_state(self, state_type: str, default: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        """Load a specific state file"""
        try:
            with open(self.state_files[state_type], 'r') as f:
                return json.load(f)
        except Exception as e:
            logger.error(f"Error loading {state_type} state: {e}")
            return default if default is not None else {}
    
    def save_state(self, state_type: str, data: Dict[str, Any]) -> bool:
        """Save data to a specific state file"""
        try:
            data['timestamp'] = datetime.utcnow().isoformat() + 'Z'
            with open(self.state_files[state_type], 'w') as f:
                json.dump(data, f, indent=2)
            return True
        except Exception as e:
            logger.error(f"Error saving {state_type} state: {e}")
            return False
    
    def update_portfolio_position(self, symbol: str, new_price: float) -> bool:
        """Update a position's current price in portfolio state"""
        portfolio = self.load_state('portfolio')
        
        for position in portfolio.get('positions', []):
            if position['symbol'] == symbol:
                position['current_price'] = new_price
                # Recalculate derived values
                position['market_value'] = position['shares'] * new_price
                position['unrealized_pl'] = (new_price - position['avg_cost_basis']) * position['shares']
                position['unrealized_pl_percent'] = ((new_price - position['avg_cost_basis']) / position['avg_cost_basis']) * 100
                
                # Update total portfolio value
                total_value = portfolio['cash_balance']
                for pos in portfolio['positions']:
                    total_value += pos['market_value']
                portfolio['total_portfolio_value'] = total_value
                
                return self.save_state('portfolio', portfolio)
        
        return False
    
    def add_trade_to_daily_pl(self, pl: float) -> bool:
        """Add trade P&L to daily totals"""
        trading = self.load_state('trading')
        portfolio = self.load_state('portfolio')
        
        trading['current_daily_pl'] += pl
        trading['trades_today'] += 1
        
        # Check risk limits
        if trading['current_daily_pl'] <= -trading['daily_loss_limit']:
            trading['trading_mode'] = 'halted'
            logger.warning(f"Daily loss limit reached! Trading halted.")
        
        self.save_state('trading', trading)
        self.save_state('portfolio', portfolio)
        return True

class RiskManager:
    """Manages risk assessment and position sizing"""
    
    def __init__(self, state_manager: StateManager):
        self.state_manager = state_manager
    
    def calculate_position_size(self, symbol: str, account_value: float) -> float:
        """Calculate appropriate position size based on risk parameters"""
        risk_state = self.state_manager.load_state('risk')
        trading_state = self.state_manager.load_state('trading')
        
        risk_per_trade = trading_state['position_sizing']['risk_per_trade']
        max_position_size = trading_state['position_sizing']['max_position_size']
        
        # Get volatility for the symbol
        for pos_risk in risk_state['position_risk']:
            if pos_risk['symbol'] == symbol:
                volatility = pos_risk['volatility']
                break
        else:
            volatility = 0.02  # Default 2% volatility
        
        # Position sizing based on volatility and risk per trade
        # Smaller positions for more volatile stocks
        base_position = (account_value * risk_per_trade) / volatility
        position_size = min(base_position, max_position_size)
        
        logger.info(f"Calculated position size for {symbol}: ${position_size:.2f}")
        return position_size
    
    def check_risk_limits(self) -> Dict[str, Any]:
        """Check if any risk limits are breached"""
        risk_state = self.state_manager.load_state('risk')
        portfolio = self.state_manager.load_state('portfolio')
        trading = self.state_manager.load_state('trading')
        
        alerts = []
        can_trade = True
        
        # Check daily loss limit
        if trading['current_daily_pl'] <= -trading['daily_loss_limit']:
            alerts.append("DAILY_LOSS_LIMIT_BREACHED")
            can_trade = False
        
        # Check position concentration
        for position in risk_state['position_risk']:
            if position['portfolio_weight'] > risk_state['risk_limits']['max_position_concentration']:
                alerts.append(f"POSITION_CONCENTRATION_HIGH:{position['symbol']}")
        
        # Check sector exposure
        for sector, exposure in risk_state['sector_exposure'].items():
            if exposure > risk_state['risk_limits']['max_sector_exposure']:
                alerts.append(f"SECTOR_EXPOSURE_HIGH:{sector}")
        
        # Check margin usage
        if risk_state['margin_risk']['margin_usage'] > 0.8:
            alerts.append("MARGIN_USAGE_HIGH")
        
        return {
            'can_trade': can_trade,
            'alerts': alerts,
            'risk_score': self.calculate_overall_risk_score()
        }
    
    def calculate_overall_risk_score(self) -> float:
        """Calculate overall portfolio risk score (0-100)"""
        risk_state = self.state_manager.load_state('risk')
        
        # Weight different risk factors
        var_contribution = min(risk_state['risk_metrics']['portfolio_var_95'] / 1000, 10) * 2
        concentration_risk = max(risk_state['sector_exposure']['technology'] - 0.5, 0) * 100
        margin_risk = risk_state['margin_risk']['margin_usage'] * 20
        correlation_risk = risk_state['correlation_risk']['avg_correlation'] * 15
        
        total_score = var_contribution + concentration_risk + margin_risk + correlation_risk
        
        return min(total_score, 100)

class TradingEngine:
    """Main trading engine that executes strategies"""
    
    def __init__(self, state_manager: StateManager):
        self.state_manager = state_manager
        self.risk_manager = RiskManager(state_manager)
    
    def evaluate_trading_opportunities(self) -> List[Dict[str, Any]]:
        """Evaluate watchlist for trading opportunities"""
        market_state = self.state_manager.load_state('market')
        portfolio = self.state_manager.load_state('portfolio')
        
        opportunities = []
        held_symbols = [pos['symbol'] for pos in portfolio['positions']]
        
        for stock in market_state['watchlist']:
            symbol = stock['symbol']
            
            # Skip if already at max positions
            if symbol not in held_symbols and len(held_symbols) >= 5:
                continue
            
            # Look for breakout patterns
            if self.is_breakout_candidate(stock):
                opportunities.append({
                    'symbol': symbol,
                    'action': 'buy',
                    'reason': 'momentum_breakout',
                    'confidence': self.calculate_signal_confidence(stock),
                    'target_price': stock['resistance_levels'][0],
                    'stop_loss': stock['support_levels'][0]
                })
            
            # Check for exit signals on existing positions
            elif symbol in held_symbols:
                exit_signal = self.check_exit_signal(stock)
                if exit_signal:
                    opportunities.append(exit_signal)
        
        return opportunities
    
    def is_breakout_candidate(self, stock: Dict[str, Any]) -> bool:
        """Check if stock is showing breakout signals"""
        # Price above previous close
        if stock['day_change_percent'] < 0.5:
            return False
        
        # Volume confirmation
        if stock['volume'] < stock['avg_volume'] * 0.8:
            return False
        
        # Volatility not too high
        if stock['volatility'] > 0.06:
            return False
        
        # Price near resistance (within 2%)
        resistance = stock['resistance_levels'][0]
        if (resistance - stock['current_price']) / resistance > 0.02:
            return False
        
        return True
    
    def check_exit_signal(self, stock: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        """Check if we should exit a position"""
        portfolio = self.state_manager.load_state('portfolio')
        trading = self.state_manager.load_state('trading')
        
        # Find position
        position = None
        for pos in portfolio['positions']:
            if pos['symbol'] == stock['symbol']:
                position = pos
                break
        
        if not position:
            return None
        
        # Stop loss check
        stop_loss_price = position['avg_cost_basis'] * (1 - trading['order_management']['stop_loss_percent'])
        if stock['current_price'] <= stop_loss_price:
            return {
                'symbol': stock['symbol'],
                'action': 'sell',
                'reason': 'stop_loss',
                'confidence': 1.0
            }
        
        # Take profit check
        take_profit_price = position['avg_cost_basis'] * (1 + trading['order_management']['take_profit_percent'])
        if stock['current_price'] >= take_profit_price:
            return {
                'symbol': stock['symbol'],
                'action': 'sell',
                'reason': 'take_profit',
                'confidence': 1.0
            }
        
        return None
    
    def calculate_signal_confidence(self, stock: Dict[str, Any]) -> float:
        """Calculate confidence score for a trading signal (0-1)"""
        confidence = 0.5  # Base confidence
        
        # Volume factor
        volume_ratio = stock['volume'] / stock['avg_volume']
        if volume_ratio > 1.5:
            confidence += 0.2
        elif volume_ratio > 1.2:
            confidence += 0.1
        
        # Trend factor
        if stock['trend'] == 'uptrend':
            confidence += 0.15
        elif stock['trend'] == 'downtrend':
            confidence -= 0.2
        
        # Volatility factor (moderate volatility is good)
        if 0.02 <= stock['volatility'] <= 0.04:
            confidence += 0.1
        elif stock['volatility'] > 0.06:
            confidence -= 0.15
        
        return min(max(confidence, 0), 1)
    
    def execute_trade(self, opportunity: Dict[str, Any]) -> bool:
        """Execute a trade based on opportunity"""
        risk_check = self.risk_manager.check_risk_limits()
        
        if not risk_check['can_trade']:
            logger.warning(f"Cannot execute trade - risk limits: {risk_check['alerts']}")
            return False
        
        portfolio = self.state_manager.load_state('portfolio')
        account_value = portfolio['total_portfolio_value']
        
        if opportunity['action'] == 'buy':
            position_size = self.risk_manager.calculate_position_size(
                opportunity['symbol'], 
                account_value
            )
            
            # Calculate shares to buy
            market_state = self.state_manager.load_state('market')
            current_price = 0
            for stock in market_state['watchlist']:
                if stock['symbol'] == opportunity['symbol']:
                    current_price = stock['current_price']
                    break
            
            if current_price == 0:
                logger.error(f"Could not find price for {opportunity['symbol']}")
                return False
            
            shares = int(position_size / current_price)
            
            if shares == 0:
                logger.info(f"Position size too small for {opportunity['symbol']}")
                return False
            
            total_cost = shares * current_price
            
            # Check buying power
            if total_cost > portfolio['buying_power']:
                logger.warning(f"Insufficient buying power for {opportunity['symbol']}")
                return False
            
            # Execute buy
            logger.info(f"EXECUTING BUY: {shares} shares of {opportunity['symbol']} @ ${current_price}")
            
            # Update portfolio
            new_position = {
                "symbol": opportunity['symbol'],
                "shares": shares,
                "avg_cost_basis": current_price,
                "current_price": current_price,
                "market_value": total_cost,
                "unrealized_pl": 0.0,
                "unrealized_pl_percent": 0.0
            }
            
            portfolio['positions'].append(new_position)
            portfolio['cash_balance'] -= total_cost
            
            # Update trading state
            self.state_manager.add_trade_to_daily_pl(0)  # No P&L on buy
            
        elif opportunity['action'] == 'sell':
            # Find and remove position
            position_idx = None
            for idx, pos in enumerate(portfolio['positions']):
                if pos['symbol'] == opportunity['symbol']:
                    position_idx = idx
                    break
            
            if position_idx is None:
                logger.error(f"Position not found for {opportunity['symbol']}")
                return False
            
            position = portfolio['positions'][position_idx]
            
            # Get current price
            market_state = self.state_manager.load_state('market')
            current_price = 0
            for stock in market_state['watchlist']:
                if stock['symbol'] == opportunity['symbol']:
                    current_price = stock['current_price']
                    break
            
            # Calculate P&L
            realized_pl = (current_price - position['avg_cost_basis']) * position['shares']
            total_value = current_price * position['shares']
            
            logger.info(f"EXECUTING SELL: {position['shares']} shares of {opportunity['symbol']} @ ${current_price}")
            logger.info(f"REALIZED P&L: ${realized_pl:.2f}")
            
            # Update portfolio
            del portfolio['positions'][position_idx]
            portfolio['cash_balance'] += total_value
            
            # Update trading state with P&L
            self.state_manager.add_trade_to_daily_pl(realized_pl)
        
        # Save updated states
        self.state_manager.save_state('portfolio', portfolio)
        
        return True

class DayTraderBot:
    """Main day trading bot orchestrator"""
    
    def __init__(self, workspace_path: str):
        self.state_manager = StateManager(workspace_path)
        self.risk_manager = RiskManager(self.state_manager)
        self.trading_engine = TradingEngine(self.state_manager)
        self.running = False
    
    def start(self):
        """Start the trading bot"""
        logger.info("Starting OpenClaw DayTrader Bot...")
        self.running = True
        
        try:
            while self.running:
                self.trading_cycle()
                time.sleep(60)  # Wait 1 minute between cycles
        except KeyboardInterrupt:
            logger.info("Shutting down bot...")
            self.stop()
        except Exception as e:
            logger.error(f"Unexpected error: {e}")
            self.stop()
    
    def trading_cycle(self):
        """Execute one trading cycle"""
        logger.info("=== TRADING CYCLE START ===")
        
        # Update market data (simulated - in real bot would fetch from API)
        self.update_market_data()
        
        # Check risk limits
        risk_status = self.risk_manager.check_risk_limits()
        logger.info(f"Risk Status: {risk_status}")
        
        if not risk_status['can_trade']:
            logger.warning("Trading halted due to risk limits")
            return
        
        # Find trading opportunities
        opportunities = self.trading_engine.evaluate_trading_opportunities()
        logger.info(f"Found {len(opportunities)} trading opportunities")
        
        # Execute trades
        for opportunity in opportunities:
            if opportunity['confidence'] > 0.7:  # Only high confidence trades
                logger.info(f"Executing trade: {opportunity}")
                self.trading_engine.execute_trade(opportunity)
        
        # Update risk calculations
        self.update_risk_metrics()
        
        # Log status
        self.log_status()
        
        logger.info("=== TRADING CYCLE END ===")
    
    def update_market_data(self):
        """Update market data with real-time prices from yfinance"""
        market_state = self.state_manager.load_state('market')
        portfolio = self.state_manager.load_state('portfolio')
        
        # Fetch real prices from yfinance
        symbols = [stock['symbol'] for stock in market_state['watchlist']]
        if not symbols:
            logger.info("No symbols in watchlist")
            return
        
        logger.info(f"Fetching real-time data for {len(symbols)} symbols...")
        
        try:
            # Fetch data for all symbols at once
            tickers = yf.Tickers(" ".join(symbols))
            
            for stock in market_state['watchlist']:
                symbol = stock['symbol']
                try:
                    ticker = tickers.tickers[symbol]
                    info = ticker.fast_info
                    
                    # Get current price
                    current_price = float(info.last_price) if info.last_price else stock['current_price']
                    
                    # Get previous close
                    prev_close = float(info.previous_close) if info.previous_close else stock.get('prev_close', current_price)
                    
                    # Update stock data
                    old_price = stock['current_price']
                    stock['current_price'] = current_price
                    stock['prev_close'] = prev_close
                    stock['day_change'] = current_price - prev_close
                    stock['day_change_percent'] = ((current_price - prev_close) / prev_close) * 100 if prev_close > 0 else 0
                    
                    # Update volume if available
                    if hasattr(info, 'last_volume'):
                        stock['volume'] = int(info.last_volume) if info.last_volume else stock.get('avg_volume', 1000000)
                    
                    logger.info(f"  {symbol}: ${current_price:.2f} ({stock['day_change_percent']:+.2f}%)")
                    
                    # Update portfolio positions with new price
                    self.state_manager.update_portfolio_position(symbol, current_price)
                    
                except Exception as e:
                    logger.error(f"Error fetching data for {symbol}: {e}")
                    # Keep old data on error
                    continue
            
            self.state_manager.save_state('market', market_state)
            logger.info("Market data updated successfully")
            
        except Exception as e:
            logger.error(f"Error updating market data: {e}")
    
    def update_risk_metrics(self):
        """Update risk calculations"""
        risk_state = self.state_manager.load_state('risk')
        portfolio = self.state_manager.load_state('portfolio')
        
        # Recalculate portfolio weights
        total_value = portfolio['total_portfolio_value']
        for position in portfolio['positions']:
            weight = position['market_value'] / total_value
            # Update corresponding risk entry
            for risk_pos in risk_state['position_risk']:
                if risk_pos['symbol'] == position['symbol']:
                    risk_pos['portfolio_weight'] = weight
                    risk_pos['var_95'] = position['market_value'] * risk_pos['volatility'] * 1.65
                    break
        
        self.state_manager.save_state('risk', risk_state)
    
    def log_status(self):
        """Log current trading status"""
        portfolio = self.state_manager.load_state('portfolio')
        trading = self.state_manager.load_state('trading')
        risk = self.state_manager.load_state('risk')
        
        logger.info(f"Portfolio Value: ${portfolio['total_portfolio_value']:.2f}")
        logger.info(f"Cash Balance: ${portfolio['cash_balance']:.2f}")
        logger.info(f"Daily P&L: ${trading['current_daily_pl']:.2f}")
        logger.info(f"Positions: {len(portfolio['positions'])}")
        logger.info(f"Risk Score: {risk['risk_metrics']['portfolio_var_95']:.2f}")
    
    def stop(self):
        """Stop the trading bot"""
        self.running = False
        logger.info("Bot stopped")

def display_status(workspace_path: str):
    """Display current bot status without starting the bot"""
    try:
        state_manager = StateManager(workspace_path)
        
        # Load all relevant states (with defaults for missing states)
        portfolio = state_manager.load_state('portfolio', default={'total_portfolio_value': 0, 'cash_balance': 0, 'positions': []})
        trading = state_manager.load_state('trading', default={'bot_running': False, 'current_daily_pl': 0, 'trades_today': 0, 'total_trades': 0})
        risk = state_manager.load_state('risk', default={'risk_metrics': {'portfolio_var_95': 0, 'risk_score': 0, 'max_drawdown': 0}})
        market = state_manager.load_state('market', default={'watchlist': []})
        config = state_manager.load_state('config', default={'initial_capital': 50000, 'max_positions': 10, 'risk_per_trade': 0.02})
        
        print("\n" + "="*60)
        print("           DAYTRADER BOT STATUS")
        print("="*60)
        
        # Portfolio Summary
        print("\n📊 PORTFOLIO SUMMARY")
        print(f"   Total Value:     ${portfolio.get('total_portfolio_value', 0):,.2f}")
        print(f"   Cash Balance:    ${portfolio.get('cash_balance', 0):,.2f}")
        print(f"   Invested:        ${portfolio.get('total_portfolio_value', 0) - portfolio.get('cash_balance', 0):,.2f}")
        
        # Positions
        positions = portfolio.get('positions', [])
        print(f"\n📈 POSITIONS ({len(positions)})")
        if positions:
            print(f"   {'Symbol':<10} {'Qty':>12} {'Entry':>12} {'Current':>12} {'P&L':>14}")
            print("   " + "-"*62)
            for pos in positions:
                qty = pos.get('shares', 0)
                entry = pos.get('avg_cost_basis', 0)
                current = pos.get('current_price', 0)
                pl = pos.get('unrealized_pl', pos.get('market_value', 0) - (qty * entry))
                pl_pct = pos.get('unrealized_pl_percent', 0) if pos.get('unrealized_pl_percent') else (pl / (qty * entry)) * 100 if entry > 0 else 0
                print(f"   {pos.get('symbol', 'N/A'):<10} {qty:>12,.4f} ${entry:>10.4f} ${current:>10.4f} ${pl:>12,.2f} ({pl_pct:+.2f}%)")
        else:
            print("   No open positions")
        
        # Trading Status
        print("\n💼 TRADING STATUS")
        print(f"   Bot Running:     {trading.get('bot_running', False)}")
        print(f"   Daily P&L:       ${trading.get('current_daily_pl', 0):,.2f}")
        print(f"   Trades Today:    {trading.get('trades_today', 0)}")
        print(f"   Total Trades:    {trading.get('total_trades', 0)}")
        
        # Risk Metrics
        risk_metrics = risk.get('risk_metrics', {})
        print("\n⚠️  RISK METRICS")
        print(f"   Portfolio VaR:   ${risk_metrics.get('portfolio_var_95', 0):,.2f}")
        print(f"   Risk Score:      {risk_metrics.get('risk_score', 0):.2f}")
        max_dd = risk_metrics.get('max_drawdown', 0)
        if isinstance(max_dd, float) and max_dd < 1:
            print(f"   Max Drawdown:    {max_dd:.2%}")
        else:
            print(f"   Max Drawdown:    {max_dd:.2f}%")
        
        # Market Watchlist
        watchlist = market.get('watchlist', [])
        print(f"\n👁️  WATCHLIST ({len(watchlist)})")
        if watchlist:
            print(f"   {'Symbol':<10} {'Price':>12} {'Change':>12}")
            print("   " + "-"*36)
            for stock in watchlist:
                change_pct = stock.get('day_change_percent', 0)
                change_sign = "+" if change_pct >= 0 else "-"
                print(f"   {stock.get('symbol', 'N/A'):<10} ${stock.get('current_price', 0):>10.2f} {change_sign}{abs(change_pct):>10.2f}%")
        else:
            print("   No stocks in watchlist")
        
        # Config
        print("\n⚙️  CONFIGURATION")
        print(f"   Initial Capital: ${config.get('initial_capital', 50000):,.2f}")
        print(f"   Max Positions:   {config.get('max_positions', 10)}")
        risk_per_trade = config.get('risk_per_trade', 0.02)
        if isinstance(risk_per_trade, float) and risk_per_trade < 1:
            print(f"   Risk per Trade:  {risk_per_trade:.1%}")
        else:
            print(f"   Risk per Trade:  {risk_per_trade}%")
        
        print("\n" + "="*60)
        print(f"Status as of: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        print("="*60 + "\n")
        
    except Exception as e:
        print(f"Error loading status: {e}")
        logger.error(f"Failed to display status: {e}")

def main():
    """Main entry point"""
    parser = argparse.ArgumentParser(description='OpenClaw DayTrader Bot')
    parser.add_argument('--status', action='store_true', help='Display current bot status and exit')
    parser.add_argument('--workspace', type=str, default='/home/sh0ter/.openclaw/workspace/daytrader', help='Workspace path')
    args = parser.parse_args()
    
    workspace_path = args.workspace
    
    if args.status:
        display_status(workspace_path)
        return
    
    # Initialize bot
    bot = DayTraderBot(workspace_path)
    
    # Start trading
    bot.start()

if __name__ == "__main__":
    main()