"""
OpenClaw Day Trading Algorithm - Momentum Strategy
Analyzes signals and executes trades based on momentum, VWAP, and options flow
"""

import json
import time
import logging
from datetime import datetime
from typing import Dict, List, Optional, Tuple
import os

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('/home/sh0ter/.openclaw/workspace/daytrader/logs/trading.log'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

class DayTradingAlgorithm:
    def __init__(self, state_dir: str = '/home/sh0ter/.openclaw/workspace/daytrader/state'):
        self.state_dir = state_dir
        self.portfolio_file = f"{state_dir}/portfolio.json"
        self.signals_file = f"{state_dir}/signals.json"
        self.market_data_file = f"{state_dir}/market_data.json"
        self.options_flow_file = f"{state_dir}/options_flow.json"
        self.risk_file = f"{state_dir}/risk.json"
        self.price_history_file = f"{state_dir}/price_history.json"
        self.activity_log_file = f"{state_dir}/activity_log.json"
        
        # Trading parameters
        self.max_position_size = 1000  # Max shares per position
        self.min_position_size = 100   # Min shares per position
        self.risk_per_trade = 0.02     # 2% risk per trade
        self.profit_target = 0.03      # 3% profit target
        self.stop_loss = 0.015         # 1.5% stop loss
        self.vwap_threshold = 0.001    # 0.1% VWAP threshold
        self.momentum_threshold = 0.02 # 2% momentum threshold
        
    def load_json(self, filepath: str) -> Dict:
        """Load JSON data from file"""
        try:
            with open(filepath, 'r') as f:
                return json.load(f)
        except Exception as e:
            logger.error(f"Error loading {filepath}: {e}")
            return {}
    
    def save_json(self, filepath: str, data: Dict):
        """Save JSON data to file"""
        try:
            with open(filepath, 'w') as f:
                json.dump(data, f, indent=2)
            logger.info(f"Saved data to {filepath}")
        except Exception as e:
            logger.error(f"Error saving {filepath}: {e}")
    
    def analyze_momentum_signals(self, signals: List[Dict]) -> List[Dict]:
        """Analyze momentum signals for trading opportunities"""
        momentum_trades = []
        
        for signal in signals:
            if signal.get('type') == 'momentum':
                ticker = signal.get('ticker')
                strength = signal.get('strength', 0)
                direction = signal.get('direction')
                
                # Strong momentum signal
                if abs(strength) >= self.momentum_threshold:
                    trade_signal = {
                        'ticker': ticker,
                        'type': 'momentum',
                        'direction': direction,
                        'strength': strength,
                        'confidence': min(abs(strength) * 10, 0.95),  # Scale confidence
                        'timestamp': datetime.now().isoformat()
                    }
                    momentum_trades.append(trade_signal)
                    logger.info(f"Momentum signal: {ticker} {direction} (strength: {strength:.2%})")
        
        return momentum_trades
    
    def analyze_vwap_signals(self, signals: List[Dict]) -> List[Dict]:
        """Analyze VWAP signals for mean reversion opportunities"""
        vwap_trades = []
        
        for signal in signals:
            if signal.get('type') == 'vwap':
                ticker = signal.get('ticker')
                deviation = signal.get('deviation_from_vwap', 0)
                
                # Significant deviation from VWAP
                if abs(deviation) >= self.vwap_threshold:
                    # Mean reversion trade (buy when below VWAP, sell when above)
                    direction = 'buy' if deviation < -self.vwap_threshold else 'sell'
                    
                    trade_signal = {
                        'ticker': ticker,
                        'type': 'vwap_mean_reversion',
                        'direction': direction,
                        'deviation': deviation,
                        'confidence': min(abs(deviation) * 5, 0.85),
                        'timestamp': datetime.now().isoformat()
                    }
                    vwap_trades.append(trade_signal)
                    logger.info(f"VWAP signal: {ticker} {direction} (deviation: {deviation:.2%})")
        
        return vwap_trades
    
    def analyze_options_flow(self, options_flow: Dict) -> List[Dict]:
        """Analyze options flow for sentiment and unusual activity"""
        flow_trades = []
        
        for ticker, flows in options_flow.items():
            bullish_flow = 0
            bearish_flow = 0
            total_flow = 0
            
            for flow in flows:
                premium = flow.get('premium', 0)
                sentiment = flow.get('sentiment', 'neutral')
                
                if sentiment == 'bullish':
                    bullish_flow += premium
                elif sentiment == 'bearish':
                    bearish_flow += premium
                
                total_flow += premium
            
            # If significant flow and clear sentiment
            if total_flow > 1000000:  # $1M+ in flow
                if bullish_flow > bearish_flow * 2:  # 2:1 bullish ratio
                    flow_trades.append({
                        'ticker': ticker,
                        'type': 'options_flow',
                        'direction': 'buy',
                        'bullish_flow': bullish_flow,
                        'bearish_flow': bearish_flow,
                        'confidence': min(bullish_flow / total_flow, 0.90),
                        'timestamp': datetime.now().isoformat()
                    })
                    logger.info(f"Options flow signal: {ticker} BUY (bullish: ${bullish_flow:,.0f})")
                elif bearish_flow > bullish_flow * 2:  # 2:1 bearish ratio
                    flow_trades.append({
                        'ticker': ticker,
                        'type': 'options_flow',
                        'direction': 'sell',
                        'bullish_flow': bullish_flow,
                        'bearish_flow': bearish_flow,
                        'confidence': min(bearish_flow / total_flow, 0.90),
                        'timestamp': datetime.now().isoformat()
                    })
                    logger.info(f"Options flow signal: {ticker} SELL (bearish: ${bearish_flow:,.0f})")
        
        return flow_trades
    
    def calculate_position_size(self, ticker: str, confidence: float, portfolio: Dict) -> int:
        """Calculate position size based on confidence and risk parameters"""
        account_value = portfolio.get('account_value', 100000)
        
        # Base position size on confidence and account value
        base_size = int((account_value * self.risk_per_trade * confidence) / 100)  # Assuming $100 avg price
        
        # Constrain to min/max position sizes
        position_size = max(self.min_position_size, min(base_size, self.max_position_size))
        
        logger.info(f"Position size for {ticker}: {position_size} shares (confidence: {confidence:.2%})")
        return position_size
    
    def check_portfolio_limits(self, ticker: str, direction: str, position_size: int, portfolio: Dict) -> bool:
        """Check if trade would exceed portfolio limits"""
        positions = portfolio.get('positions', [])
        
        # Count current positions
        current_shares = 0
        for pos in positions:
            if pos.get('ticker') == ticker:
                current_shares = pos.get('shares', 0)
                break
        
        # For buys, check max position size
        if direction == 'buy':
            if current_shares + position_size > self.max_position_size:
                logger.warning(f"Trade would exceed max position size for {ticker}")
                return False
        
        # For sells, check we have enough shares
        elif direction == 'sell':
            if current_shares < position_size:
                logger.warning(f"Insufficient shares to sell {position_size} of {ticker}")
                return False
        
        # Check total positions limit (max 5 positions)
        if direction == 'buy' and len(positions) >= 5:
            # Check if we already have this position
            has_position = any(pos.get('ticker') == ticker for pos in positions)
            if not has_position:
                logger.warning("Maximum number of positions reached")
                return False
        
        return True
    
    def generate_trade_decisions(self) -> List[Dict]:
        """Generate trade decisions based on signal analysis"""
        logger.info("=== Starting Trade Analysis ===")
        
        # Load current state
        portfolio = self.load_json(self.portfolio_file)
        signals = self.load_json(self.signals_file)
        options_flow = self.load_json(self.options_flow_file)
        
        if not portfolio or not signals:
            logger.error("Failed to load required state files")
            return []
        
        all_trade_signals = []
        
        # Analyze different signal types
        momentum_trades = self.analyze_momentum_signals(signals.get('signals', []))
        vwap_trades = self.analyze_vwap_signals(signals.get('signals', []))
        flow_trades = self.analyze_options_flow(options_flow)
        
        all_trade_signals.extend(momentum_trades)
        all_trade_signals.extend(vwap_trades)
        all_trade_signals.extend(flow_trades)
        
        # Combine and prioritize signals
        final_trades = []
        used_tickers = set()
        
        for trade_signal in sorted(all_trade_signals, key=lambda x: x['confidence'], reverse=True):
            ticker = trade_signal['ticker']
            
            # Skip if we already have a trade for this ticker
            if ticker in used_tickers:
                continue
            
            # Calculate position size
            position_size = self.calculate_position_size(
                ticker, 
                trade_signal['confidence'], 
                portfolio
            )
            
            # Check portfolio limits
            if not self.check_portfolio_limits(
                ticker, 
                trade_signal['direction'], 
                position_size, 
                portfolio
            ):
                continue
            
            # Create final trade decision
            final_trade = {
                'ticker': ticker,
                'direction': trade_signal['direction'],
                'position_size': position_size,
                'signal_type': trade_signal['type'],
                'confidence': trade_signal['confidence'],
                'timestamp': datetime.now().isoformat(),
                'status': 'pending'
            }
            
            final_trades.append(final_trade)
            used_tickers.add(ticker)
            
            logger.info(f"Trade decision: {ticker} {trade_signal['direction']} {position_size} shares "
                       f"(type: {trade_signal['type']}, confidence: {trade_signal['confidence']:.2%})")
        
        logger.info(f"Generated {len(final_trades)} trade decisions")
        return final_trades
    
    def execute_trades(self, trades: List[Dict]):
        """Execute trades and update portfolio"""
        logger.info("=== Executing Trades ===")
        
        portfolio = self.load_json(self.portfolio_file)
        positions = portfolio.get('positions', [])
        
        executed_trades = []
        
        for trade in trades:
            ticker = trade['ticker']
            direction = trade['direction']
            position_size = trade['position_size']
            
            # Simulate execution (in real trading, this would call a broker API)
            execution_price = self.get_current_price(ticker)
            
            if execution_price is None:
                logger.error(f"Could not get price for {ticker}, skipping trade")
                continue
            
            # Find existing position
            existing_pos = None
            for pos in positions:
                if pos.get('ticker') == ticker:
                    existing_pos = pos
                    break
            
            if direction == 'buy':
                if existing_pos:
                    # Add to existing position
                    current_shares = existing_pos.get('shares', 0)
                    current_cost = existing_pos.get('cost_basis', 0) * current_shares
                    
                    new_shares = current_shares + position_size
                    new_cost = (current_cost + position_size * execution_price) / new_shares
                    
                    existing_pos['shares'] = new_shares
                    existing_pos['cost_basis'] = new_cost
                    existing_pos['last_updated'] = datetime.now().isoformat()
                    
                    logger.info(f"Added {position_size} shares to {ticker} "
                               f"(new total: {new_shares} @ ${new_cost:.2f})")
                else:
                    # Create new position
                    new_position = {
                        'ticker': ticker,
                        'shares': position_size,
                        'cost_basis': execution_price,
                        'current_price': execution_price,
                        'unrealized_pl': 0,
                        'unrealized_pl_percent': 0,
                        'last_updated': datetime.now().isoformat()
                    }
                    positions.append(new_position)
                    logger.info(f"Opened new position: {ticker} {position_size} shares @ ${execution_price:.2f}")
            
            elif direction == 'sell':
                if existing_pos:
                    current_shares = existing_pos.get('shares', 0)
                    cost_basis = existing_pos.get('cost_basis', 0)
                    
                    if current_shares <= position_size:
                        # Close position
                        realized_pl = (execution_price - cost_basis) * current_shares
                        logger.info(f"Closed position: {ticker} {current_shares} shares "
                                   f"(P&L: ${realized_pl:.2f})")
                        positions.remove(existing_pos)
                    else:
                        # Reduce position
                        new_shares = current_shares - position_size
                        existing_pos['shares'] = new_shares
                        existing_pos['last_updated'] = datetime.now().isoformat()
                        
                        realized_pl = (execution_price - cost_basis) * position_size
                        logger.info(f"Reduced position: {ticker} -{position_size} shares "
                                   f"(remaining: {new_shares}, P&L: ${realized_pl:.2f})")
            
            # Record executed trade
            executed_trade = trade.copy()
            executed_trade['execution_price'] = execution_price
            executed_trade['status'] = 'executed'
            executed_trade['executed_at'] = datetime.now().isoformat()
            executed_trades.append(executed_trade)
        
        # Update portfolio
        portfolio['positions'] = positions
        portfolio['last_updated'] = datetime.now().isoformat()
        self.save_json(self.portfolio_file, portfolio)
        
        # Log activity
        self.log_activity('trade_execution', {
            'trades': executed_trades,
            'timestamp': datetime.now().isoformat()
        })
        
        logger.info(f"Executed {len(executed_trades)} trades")
        return executed_trades
    
    def get_current_price(self, ticker: str) -> Optional[float]:
        """Get current price for a ticker (simulated)"""
        # In real implementation, this would call a market data API
        # For simulation, return a realistic price based on known data
        price_map = {
            'AAPL': 195.82,
            'NVDA': 485.50,
            'TSLA': 245.20,
            'AMD': 125.80,
            'MSFT': 380.25,
            'GOOGL': 142.60,
            'AMZN': 155.40,
            'META': 325.75
        }
        return price_map.get(ticker, 100.0)  # Default to $100
    
    def update_portfolio_value(self):
        """Update portfolio values and P&L"""
        portfolio = self.load_json(self.portfolio_file)
        positions = portfolio.get('positions', [])
        
        total_value = 0
        total_cost = 0
        
        for position in positions:
            ticker = position.get('ticker')
            shares = position.get('shares', 0)
            cost_basis = position.get('cost_basis', 0)
            
            current_price = self.get_current_price(ticker)
            if current_price:
                position_value = shares * current_price
                position_cost = shares * cost_basis
                unrealized_pl = position_value - position_cost
                unrealized_pl_percent = (unrealized_pl / position_cost) if position_cost > 0 else 0
                
                position['current_price'] = current_price
                position['unrealized_pl'] = unrealized_pl
                position['unrealized_pl_percent'] = unrealized_pl_percent
                position['position_value'] = position_value
                
                total_value += position_value
                total_cost += position_cost
        
        portfolio['account_value'] = total_value
        portfolio['total_cost'] = total_cost
        portfolio['unrealized_pl'] = total_value - total_cost
        portfolio['unrealized_pl_percent'] = (total_value - total_cost) / total_cost if total_cost > 0 else 0
        portfolio['last_updated'] = datetime.now().isoformat()
        
        self.save_json(self.portfolio_file, portfolio)
        logger.info(f"Portfolio updated: ${total_value:,.2f} "
                   f"(P&L: ${total_value - total_cost:,.2f})")
    
    def log_activity(self, activity_type: str, data: Dict):
        """Log trading activity"""
        activity_log = self.load_json(self.activity_log_file)
        
        if 'activities' not in activity_log:
            activity_log['activities'] = []
        
        activity = {
            'type': activity_type,
            'timestamp': datetime.now().isoformat(),
            'data': data
        }
        
        activity_log['activities'].append(activity)
        self.save_json(self.activity_log_file, activity_log)
    
    def run(self):
        """Run the trading algorithm"""
        logger.info("=" * 50)
        logger.info("Starting Day Trading Algorithm Run")
        logger.info(f"Time: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        logger.info("=" * 50)
        
        try:
            # Update portfolio values first
            self.update_portfolio_value()
            
            # Generate trade decisions
            trade_decisions = self.generate_trade_decisions()
            
            # Execute trades
            if trade_decisions:
                executed_trades = self.execute_trades(trade_decisions)
                
                # Update portfolio values after trades
                self.update_portfolio_value()
                
                logger.info(f"Algorithm run complete. Executed {len(executed_trades)} trades.")
            else:
                logger.info("No trade signals generated. Algorithm run complete.")
            
        except Exception as e:
            logger.error(f"Error in algorithm run: {e}", exc_info=True)
            self.log_activity('error', {'message': str(e)})

# Main execution
if __name__ == "__main__":
    algorithm = DayTradingAlgorithm()
    algorithm.run()