import logging
import threading
import time
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any, Callable
from dataclasses import dataclass, field
from enum import Enum
import json
import numpy as np

from alpaca_client import AlpacaClient

class OrderStatus(Enum):
    PENDING = "pending"
    SUBMITTED = "submitted"
    FILLED = "filled"
    PARTIALLY_FILLED = "partially_filled"
    CANCELED = "canceled"
    REJECTED = "rejected"

class PositionStatus(Enum):
    OPEN = "open"
    CLOSED = "closed"

class SignalType(Enum):
    BUY = "buy"
    SELL = "sell"
    HOLD = "hold"

@dataclass
class TradingSignal:
    symbol: str
    signal_type: SignalType
    strength: float  # 0.0 to 1.0
    timestamp: datetime
    price: float
    metadata: Dict[str, Any] = field(default_factory=dict)

@dataclass
class Position:
    symbol: str
    qty: float
    avg_entry_price: float
    current_price: float
    side: str  # 'long' or 'short'
    status: PositionStatus
    unrealized_pl: float = 0.0
    unrealized_plpc: float = 0.0
    market_value: float = 0.0
    created_at: datetime = field(default_factory=datetime.now)
    updated_at: datetime = field(default_factory=datetime.now)
    
    def update(self, current_price: float):
        """Update position with current price"""
        self.current_price = current_price
        self.market_value = self.qty * current_price
        
        if self.side == 'long':
            self.unrealized_pl = (current_price - self.avg_entry_price) * self.qty
        else:  # short
            self.unrealized_pl = (self.avg_entry_price - current_price) * self.qty
            
        self.unrealized_plpc = (self.unrealized_pl / (self.avg_entry_price * self.qty)) * 100
        self.updated_at = datetime.now()

@dataclass
class Order:
    symbol: str
    qty: float
    side: str
    order_type: str
    status: OrderStatus
    order_id: Optional[str] = None
    filled_qty: float = 0.0
    filled_avg_price: float = 0.0
    limit_price: Optional[float] = None
    stop_price: Optional[float] = None
    time_in_force: str = 'day'
    submitted_at: Optional[datetime] = None
    filled_at: Optional[datetime] = None
    canceled_at: Optional[datetime] = None
    metadata: Dict[str, Any] = field(default_factory=dict)

class RiskManager:
    """Manages trading risk and position sizing"""
    
    def __init__(self, 
                 max_position_size: float = 0.1,  # Max 10% of portfolio per position
                 max_portfolio_risk: float = 0.02,  # Max 2% portfolio risk per trade
                 max_daily_loss: float = 0.05,  # Max 5% daily loss
                 stop_loss_pct: float = 0.02,  # 2% stop loss
                 take_profit_pct: float = 0.05,  # 5% take profit
                 max_positions: int = 10):  # Max 10 concurrent positions
        
        self.max_position_size = max_position_size
        self.max_portfolio_risk = max_portfolio_risk
        self.max_daily_loss = max_daily_loss
        self.stop_loss_pct = stop_loss_pct
        self.take_profit_pct = take_profit_pct
        self.max_positions = max_positions
        
        self.daily_loss = 0.0
        self.last_loss_reset = datetime.now().date()
        
        self.logger = logging.getLogger(__name__)
    
    def reset_daily_loss(self):
        """Reset daily loss counter"""
        today = datetime.now().date()
        if today > self.last_loss_reset:
            self.daily_loss = 0.0
            self.last_loss_reset = today
    
    def can_trade(self, account_value: float, current_positions: int) -> bool:
        """Check if trading is allowed based on risk rules"""
        self.reset_daily_loss()
        
        # Check daily loss limit
        if self.daily_loss >= (account_value * self.max_daily_loss):
            self.logger.warning(f"Daily loss limit reached: ${self.daily_loss:.2f}")
            return False
        
        # Check max positions
        if current_positions >= self.max_positions:
            self.logger.warning(f"Max positions reached: {current_positions}")
            return False
        
        return True
    
    def calculate_position_size(self, 
                               account_value: float, 
                               symbol: str,
                               current_price: float,
                               atr: Optional[float] = None) -> float:
        """Calculate position size based on risk rules"""
        
        # Maximum position size based on portfolio percentage
        max_size = account_value * self.max_position_size
        
        # Risk-based position sizing
        if atr and atr > 0:
            # Position size based on ATR (Average True Range)
            risk_per_share = atr * 1.5  # 1.5x ATR as risk
            risk_based_size = (account_value * self.max_portfolio_risk) / risk_per_share
            
            # Take the minimum of max size and risk-based size
            position_value = min(max_size, risk_based_size * current_price)
        else:
            position_value = max_size
        
        # Convert to shares
        qty = position_value / current_price
        
        # Round down to nearest whole share for stocks
        return int(qty)
    
    def check_stop_loss(self, position: Position) -> bool:
        """Check if position should be stopped out"""
        if position.unrealized_plpc <= -self.stop_loss_pct * 100:
            self.logger.info(f"Stop loss triggered for {position.symbol}: {position.unrealized_plpc:.2f}%")
            return True
        return False
    
    def check_take_profit(self, position: Position) -> bool:
        """Check if position should take profit"""
        if position.unrealized_plpc >= self.take_profit_pct * 100:
            self.logger.info(f"Take profit triggered for {position.symbol}: {position.unrealized_plpc:.2f}%")
            return True
        return False
    
    def update_daily_loss(self, realized_pl: float):
        """Update daily loss tracking"""
        if realized_pl < 0:
            self.daily_loss += abs(realized_pl)
            self.logger.info(f"Daily loss updated: ${self.daily_loss:.2f}")

class TradingStrategy:
    """Base class for trading strategies"""
    
    def __init__(self, name: str):
        self.name = name
        self.logger = logging.getLogger(__name__)
    
    def generate_signal(self, symbol: str, data: Dict[str, Any]) -> TradingSignal:
        """Generate trading signal - to be implemented by subclasses"""
        raise NotImplementedError
    
    def get_required_indicators(self) -> List[str]:
        """Get list of required technical indicators"""
        return []

class MovingAverageCrossoverStrategy(TradingStrategy):
    """Moving Average Crossover Strategy"""
    
    def __init__(self, short_window: int = 20, long_window: int = 50):
        super().__init__("MA_Crossover")
        self.short_window = short_window
        self.long_window = long_window
    
    def generate_signal(self, symbol: str, data: Dict[str, Any]) -> TradingSignal:
        """Generate signal based on MA crossover"""
        
        if 'close' not in data or len(data['close']) < self.long_window:
            return TradingSignal(symbol, SignalType.HOLD, 0.0, datetime.now(), 0.0)
        
        closes = data['close']
        short_ma = np.mean(closes[-self.short_window:])
        long_ma = np.mean(closes[-self.long_window:])
        current_price = closes[-1]
        
        # Check for crossover
        if len(closes) > self.long_window + 1:
            prev_short_ma = np.mean(closes[-self.short_window-1:-1])
            prev_long_ma = np.mean(closes[-self.long_window-1:-1])
            
            # Bullish crossover
            if prev_short_ma <= prev_long_ma and short_ma > long_ma:
                strength = min(1.0, (short_ma - long_ma) / long_ma * 100)
                return TradingSignal(symbol, SignalType.BUY, strength, datetime.now(), current_price)
            
            # Bearish crossover
            elif prev_short_ma >= prev_long_ma and short_ma < long_ma:
                strength = min(1.0, (long_ma - short_ma) / long_ma * 100)
                return TradingSignal(symbol, SignalType.SELL, strength, datetime.now(), current_price)
        
        return TradingSignal(symbol, SignalType.HOLD, 0.0, datetime.now(), current_price)
    
    def get_required_indicators(self) -> List[str]:
        return ['close']

class RSIStrategy(TradingStrategy):
    """RSI-based Strategy"""
    
    def __init__(self, period: int = 14, overbought: float = 70, oversold: float = 30):
        super().__init__("RSI")
        self.period = period
        self.overbought = overbought
        self.oversold = oversold
    
    def calculate_rsi(self, closes: List[float]) -> float:
        """Calculate RSI"""
        if len(closes) < self.period + 1:
            return 50.0
        
        deltas = np.diff(closes)
        gains = np.where(deltas > 0, deltas, 0)
        losses = np.where(deltas < 0, -deltas, 0)
        
        avg_gain = np.mean(gains[-self.period:])
        avg_loss = np.mean(losses[-self.period:])
        
        if avg_loss == 0:
            return 100.0
        
        rs = avg_gain / avg_loss
        rsi = 100 - (100 / (1 + rs))
        
        return rsi
    
    def generate_signal(self, symbol: str, data: Dict[str, Any]) -> TradingSignal:
        """Generate signal based on RSI"""
        
        if 'close' not in data or len(data['close']) < self.period + 1:
            return TradingSignal(symbol, SignalType.HOLD, 0.0, datetime.now(), 0.0)
        
        closes = data['close']
        current_price = closes[-1]
        rsi = self.calculate_rsi(closes)
        
        # Overbought - sell signal
        if rsi > self.overbought:
            strength = min(1.0, (rsi - self.overbought) / (100 - self.overbought))
            return TradingSignal(symbol, SignalType.SELL, strength, datetime.now(), current_price)
        
        # Oversold - buy signal
        elif rsi < self.oversold:
            strength = min(1.0, (self.oversold - rsi) / self.oversold)
            return TradingSignal(symbol, SignalType.BUY, strength, datetime.now(), current_price)
        
        return TradingSignal(symbol, SignalType.HOLD, 0.0, datetime.now(), current_price)
    
    def get_required_indicators(self) -> List[str]:
        return ['close']

class TradingEngine:
    """Main trading engine that coordinates all components"""
    
    def __init__(self, 
                 alpaca_client: AlpacaClient,
                 risk_manager: RiskManager,
                 strategies: List[TradingStrategy],
                 watchlist: List[str]):
        
        self.alpaca_client = alpaca_client
        self.risk_manager = risk_manager
        self.strategies = strategies
        self.watchlist = watchlist
        
        self.positions: Dict[str, Position] = {}
        self.orders: Dict[str, Order] = {}
        self.data_cache: Dict[str, Dict[str, Any]] = {}
        self.is_running = False
        self.trading_thread: Optional[threading.Thread] = None
        
        self.logger = logging.getLogger(__name__)
        
        # Performance tracking
        self.total_trades = 0
        self.winning_trades = 0
        self.total_profit = 0.0
        self.total_loss = 0.0
        
        # Callbacks
        self.on_signal: Optional[Callable[[TradingSignal], None]] = None
        self.on_position_update: Optional[Callable[[Position], None]] = None
        self.on_order_update: Optional[Callable[[Order], None]] = None
    
    def start(self):
        """Start the trading engine"""
        if self.is_running:
            self.logger.warning("Trading engine is already running")
            return
        
        self.is_running = True
        self.trading_thread = threading.Thread(target=self._trading_loop, daemon=True)
        self.trading_thread.start()
        self.logger.info("Trading engine started")
    
    def stop(self):
        """Stop the trading engine"""
        self.is_running = False
        if self.trading_thread:
            self.trading_thread.join(timeout=5)
        self.logger.info("Trading engine stopped")
    
    def _trading_loop(self):
        """Main trading loop"""
        while self.is_running:
            try:
                self._update_positions()
                self._update_orders()
                self._update_market_data()
                self._evaluate_strategies()
                self._manage_risk()
                time.sleep(60)  # Update every minute
            except Exception as e:
                self.logger.error(f"Error in trading loop: {e}")
                time.sleep(60)  # Wait before retrying
    
    def _update_positions(self):
        """Update current positions from Alpaca"""
        try:
            alpaca_positions = self.alpaca_client.get_positions()
            
            # Update existing positions and add new ones
            current_symbols = set()
            for pos_data in alpaca_positions:
                symbol = pos_data['symbol']
                current_symbols.add(symbol)
                
                if symbol not in self.positions:
                    self.positions[symbol] = Position(
                        symbol=symbol,
                        qty=float(pos_data['qty']),
                        avg_entry_price=float(pos_data['avg_entry_price']),
                        current_price=float(pos_data['current_price']),
                        side='long' if float(pos_data['qty']) > 0 else 'short',
                        status=PositionStatus.OPEN,
                        unrealized_pl=float(pos_data['unrealized_pl']),
                        unrealized_plpc=float(pos_data['unrealized_plpc']),
                        market_value=float(pos_data['market_value'])
                    )
                else:
                    # Update existing position
                    position = self.positions[symbol]
                    position.qty = float(pos_data['qty'])
                    position.avg_entry_price = float(pos_data['avg_entry_price'])
                    position.current_price = float(pos_data['current_price'])
                    position.unrealized_pl = float(pos_data['unrealized_pl'])
                    position.unrealized_plpc = float(pos_data['unrealized_plpc'])
                    position.market_value = float(pos_data['market_value'])
                    position.updated_at = datetime.now()
                
                if self.on_position_update:
                    self.on_position_update(self.positions[symbol])
            
            # Mark closed positions
            for symbol, position in list(self.positions.items()):
                if symbol not in current_symbols and position.status == PositionStatus.OPEN:
                    position.status = PositionStatus.CLOSED
                    if self.on_position_update:
                        self.on_position_update(position)
                    
        except Exception as e:
            self.logger.error(f"Error updating positions: {e}")
    
    def _update_orders(self):
        """Update orders from Alpaca"""
        try:
            alpaca_orders = self.alpaca_client.get_orders()
            
            for order_data in alpaca_orders:
                order_id = order_data['id']
                
                if order_id not in self.orders:
                    self.orders[order_id] = Order(
                        symbol=order_data['symbol'],
                        qty=float(order_data['qty']),
                        side=order_data['side'],
                        order_type=order_data['type'],
                        status=OrderStatus(order_data['status']),
                        order_id=order_id,
                        filled_qty=float(order_data.get('filled_qty', 0)),
                        filled_avg_price=float(order_data.get('filled_avg_price', 0)),
                        limit_price=float(order_data['limit_price']) if order_data.get('limit_price') else None,
                        stop_price=float(order_data['stop_price']) if order_data.get('stop_price') else None,
                        time_in_force=order_data['time_in_force'],
                        submitted_at=datetime.fromisoformat(order_data['submitted_at'].replace('Z', '+00:00')) if order_data.get('submitted_at') else None,
                        filled_at=datetime.fromisoformat(order_data['filled_at'].replace('Z', '+00:00')) if order_data.get('filled_at') else None,
                        canceled_at=datetime.fromisoformat(order_data['canceled_at'].replace('Z', '+00:00')) if order_data.get('canceled_at') else None
                    )
                else:
                    # Update existing order
                    order = self.orders[order_id]
                    order.status = OrderStatus(order_data['status'])
                    order.filled_qty = float(order_data.get('filled_qty', 0))
                    order.filled_avg_price = float(order_data.get('filled_avg_price', 0))
                    
                    if order_data.get('filled_at') and not order.filled_at:
                        order.filled_at = datetime.fromisoformat(order_data['filled_at'].replace('Z', '+00:00'))
                        self._handle_order_filled(order)
                    
                    if order_data.get('canceled_at') and not order.canceled_at:
                        order.canceled_at = datetime.fromisoformat(order_data['canceled_at'].replace('Z', '+00:00'))
                
                if self.on_order_update:
                    self.on_order_update(order)
                    
        except Exception as e:
            self.logger.error(f"Error updating orders: {e}")
    
    def _update_market_data(self):
        """Update market data for watchlist symbols"""
        try:
            account = self.alpaca_client.get_account()
            account_value = float(account['portfolio_value'])
            
            for symbol in self.watchlist:
                try:
                    # Get recent bars
                    end_time = datetime.now()
                    start_time = end_time - timedelta(days=5)
                    
                    bars = self.alpaca_client.get_bars(
                        symbol, 
                        timeframe='1Min', 
                        start=start_time, 
                        end=end_time,
                        limit=100
                    )
                    
                    if bars:
                        # Extract data for indicators
                        self.data_cache[symbol] = {
                            'close': [float(bar['c']) for bar in bars],
                            'open': [float(bar['o']) for bar in bars],
                            'high': [float(bar['h']) for bar in bars],
                            'low': [float(bar['l']) for bar in bars],
                            'volume': [float(bar['v']) for bar in bars],
                            'timestamp': [bar['t'] for bar in bars],
                            'current_price': float(bars[-1]['c']),
                            'account_value': account_value
                        }
                    
                    # Also update position prices
                    if symbol in self.positions:
                        quote = self.alpaca_client.get_latest_quote(symbol)
                        if quote:
                            current_price = float(quote.get('ap', self.positions[symbol].current_price))
                            self.positions[symbol].update(current_price)
                            
                except Exception as e:
                    self.logger.warning(f"Error updating data for {symbol}: {e}")
                    
        except Exception as e:
            self.logger.error(f"Error updating market data: {e}")
    
    def _evaluate_strategies(self):
        """Evaluate all strategies on all symbols"""
        try:
            for symbol in self.watchlist:
                if symbol not in self.data_cache:
                    continue
                
                data = self.data_cache[symbol]
                
                for strategy in self.strategies:
                    try:
                        signal = strategy.generate_signal(symbol, data)
                        
                        if signal.signal_type != SignalType.HOLD:
                            self.logger.info(f"Signal from {strategy.name} for {symbol}: {signal.signal_type.value} (strength: {signal.strength:.2f})")
                            
                            if self.on_signal:
                                self.on_signal(signal)
                            
                            self._execute_signal(signal)
                            
                    except Exception as e:
                        self.logger.warning(f"Error evaluating {strategy.name} on {symbol}: {e}")
                        
        except Exception as e:
            self.logger.error(f"Error evaluating strategies: {e}")
    
    def _execute_signal(self, signal: TradingSignal):
        """Execute a trading signal"""
        try:
            account = self.alpaca_client.get_account()
            account_value = float(account['portfolio_value'])
            
            # Check if trading is allowed
            if not self.risk_manager.can_trade(account_value, len(self.positions)):
                self.logger.warning(f"Trading not allowed for {signal.symbol}")
                return
            
            current_position = self.positions.get(signal.symbol)
            
            if signal.signal_type == SignalType.BUY:
                self._handle_buy_signal(signal, account_value, current_position)
            elif signal.signal_type == SignalType.SELL:
                self._handle_sell_signal(signal, current_position)
                
        except Exception as e:
            self.logger.error(f"Error executing signal for {signal.symbol}: {e}")
    
    def _handle_buy_signal(self, signal: TradingSignal, account_value: float, current_position: Optional[Position]):
        """Handle buy signal"""
        try:
            # Check if we already have a position
            if current_position and current_position.side == 'long':
                self.logger.info(f"Already have long position in {signal.symbol}, skipping buy signal")
                return
            
            # Calculate position size
            data = self.data_cache.get(signal.symbol, {})
            atr = data.get('atr')  # Could be calculated and stored in data_cache
            
            qty = self.risk_manager.calculate_position_size(
                account_value, signal.symbol, signal.price, atr
            )
            
            if qty <= 0:
                self.logger.warning(f"Calculated position size for {signal.symbol} is 0 or negative")
                return
            
            # Place buy order
            self.logger.info(f"Placing buy order for {signal.symbol}: {qty} shares at ${signal.price:.2f}")
            order_data = self.alpaca_client.place_order(
                symbol=signal.symbol,
                qty=qty,
                side='buy',
                order_type='market',
                time_in_force='day'
            )
            
            # Create order object
            order = Order(
                symbol=signal.symbol,
                qty=qty,
                side='buy',
                order_type='market',
                status=OrderStatus.SUBMITTED,
                order_id=order_data['id'],
                submitted_at=datetime.now(),
                metadata={'signal_strength': signal.strength, 'strategy': signal.metadata.get('strategy', 'unknown')}
            )
            
            self.orders[order_data['id']] = order
            
            if self.on_order_update:
                self.on_order_update(order)
                
        except Exception as e:
            self.logger.error(f"Error handling buy signal for {signal.symbol}: {e}")
    
    def _handle_sell_signal(self, signal: TradingSignal, current_position: Optional[Position]):
        """Handle sell signal"""
        try:
            # Check if we have a long position to sell
            if not current_position or current_position.side != 'long':
                self.logger.info(f"No long position in {signal.symbol}, skipping sell signal")
                return
            
            # Place sell order
            self.logger.info(f"Placing sell order for {signal.symbol}: {current_position.qty} shares")
            order_data = self.alpaca_client.place_order(
                symbol=signal.symbol,
                qty=current_position.qty,
                side='sell',
                order_type='market',
                time_in_force='day'
            )
            
            # Create order object
            order = Order(
                symbol=signal.symbol,
                qty=current_position.qty,
                side='sell',
                order_type='market',
                status=OrderStatus.SUBMITTED,
                order_id=order_data['id'],
                submitted_at=datetime.now(),
                metadata={'signal_strength': signal.strength, 'strategy': signal.metadata.get('strategy', 'unknown')}
            )
            
            self.orders[order_data['id']] = order
            
            if self.on_order_update:
                self.on_order_update(order)
                
        except Exception as e:
            self.logger.error(f"Error handling sell signal for {signal.symbol}: {e}")
    
    def _manage_risk(self):
        """Manage risk for open positions"""
        try:
            for symbol, position in list(self.positions.items()):
                if position.status != PositionStatus.OPEN:
                    continue
                
                # Check stop loss
                if self.risk_manager.check_stop_loss(position):
                    self._close_position(position, "stop_loss")
                    continue
                
                # Check take profit
                if self.risk_manager.check_take_profit(position):
                    self._close_position(position, "take_profit")
                    continue
                
        except Exception as e:
            self.logger.error(f"Error in risk management: {e}")
    
    def _close_position(self, position: Position, reason: str):
        """Close a position"""
        try:
            self.logger.info(f"Closing position in {position.symbol} due to {reason}: {position.unrealized_plpc:.2f}% P&L")
            
            order_data = self.alpaca_client.place_order(
                symbol=position.symbol,
                qty=position.qty,
                side='sell' if position.side == 'long' else 'buy',
                order_type='market',
                time_in_force='day'
            )
            
            order = Order(
                symbol=position.symbol,
                qty=position.qty,
                side='sell' if position.side == 'long' else 'buy',
                order_type='market',
                status=OrderStatus.SUBMITTED,
                order_id=order_data['id'],
                submitted_at=datetime.now(),
                metadata={'reason': reason, 'unrealized_plpc': position.unrealized_plpc}
            )
            
            self.orders[order_data['id']] = order
            
            if self.on_order_update:
                self.on_order_update(order)
                
        except Exception as e:
            self.logger.error(f"Error closing position in {position.symbol}: {e}")
    
    def _handle_order_filled(self, order: Order):
        """Handle order filled event"""
        try:
            self.total_trades += 1
            
            if order.filled_avg_price > 0:
                realized_pl = 0.0
                
                if order.side == 'sell' and order.symbol in self.positions:
                    position = self.positions[order.symbol]
                    realized_pl = (order.filled_avg_price - position.avg_entry_price) * order.filled_qty
                    
                    if realized_pl > 0:
                        self.winning_trades += 1
                        self.total_profit += realized_pl
                    else:
                        self.total_loss += abs(realized_pl)
                    
                    self.risk_manager.update_daily_loss(realized_pl)
                
                self.logger.info(f"Order filled: {order.symbol} {order.side} {order.filled_qty} shares @ ${order.filled_avg_price:.2f}, P&L: ${realized_pl:.2f}")
                
        except Exception as e:
            self.logger.error(f"Error handling order filled event: {e}")
    
    def get_performance_metrics(self) -> Dict[str, Any]:
        """Get trading performance metrics"""
        win_rate = (self.winning_trades / self.total_trades * 100) if self.total_trades > 0 else 0
        profit_factor = (self.total_profit / self.total_loss) if self.total_loss > 0 else float('inf')
        
        return {
            'total_trades': self.total_trades,
            'winning_trades': self.winning_trades,
            'win_rate': win_rate,
            'total_profit': self.total_profit,
            'total_loss': self.total_loss,
            'profit_factor': profit_factor,
            'net_profit': self.total_profit - self.total_loss
        }
    
    def add_to_watchlist(self, symbol: str):
        """Add symbol to watchlist"""
        if symbol not in self.watchlist:
            self.watchlist.append(symbol)
            self.logger.info(f"Added {symbol} to watchlist")
    
    def remove_from_watchlist(self, symbol: str):
        """Remove symbol from watchlist"""
        if symbol in self.watchlist:
            self.watchlist.remove(symbol)
            self.logger.info(f"Removed {symbol} from watchlist")
    
    def get_watchlist(self) -> List[str]:
        """Get current watchlist"""
        return self.watchlist.copy()
    
    def emergency_stop(self):
        """Emergency stop - close all positions and cancel all orders"""
        self.logger.warning("EMERGENCY STOP - Closing all positions and canceling all orders")
        
        try:
            # Cancel all orders
            self.alpaca_client.cancel_all_orders()
            
            # Close all positions
            for symbol, position in list(self.positions.items()):
                if position.status == PositionStatus.OPEN:
                    self._close_position(position, "emergency_stop")
            
            self.is_running = False
            
        except Exception as e:
            self.logger.error(f"Error during emergency stop: {e}")