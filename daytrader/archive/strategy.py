"""
Trading strategies for day trading.
"""
from typing import Dict, List, Optional, Tuple
import pandas as pd
from dataclasses import dataclass
from enum import Enum

from indicators import (
    generate_signals, RSI, MACD, BollingerBands, SMA, EMA,
    ATR, Stochastic, SupportResistance
)
from config import (
    RSI_OVERSOLD, RSI_OVERBOUGHT, STOP_LOSS_PERCENT, TAKE_PROFIT_PERCENT
)
from logger import logger


class Signal(Enum):
    """Trading signal types."""
    BUY = 1
    SELL = -1
    HOLD = 0
    STRONG_BUY = 2
    STRONG_SELL = -2


@dataclass
class TradeSignal:
    """Trade signal with details."""
    symbol: str
    signal: Signal
    confidence: float  # 0-1
    entry_price: float
    stop_loss: Optional[float] = None
    take_profit: Optional[float] = None
    reason: str = ""


class Strategy:
    """Base trading strategy class."""
    
    def __init__(self, name: str):
        self.name = name
        self.logger = logger
    
    def analyze(self, df: pd.DataFrame) -> pd.DataFrame:
        """Analyze price data and add indicators."""
        raise NotImplementedError
    
    def generate_signal(self, df: pd.DataFrame, position: Optional[Dict] = None) -> TradeSignal:
        """Generate trading signal based on analysis."""
        raise NotImplementedError


class MomentumStrategy(Strategy):
    """
    Momentum-based trading strategy.
    Combines RSI, MACD, and trend indicators.
    """
    
    def __init__(self, 
                 rsi_oversold: float = RSI_OVERSOLD,
                 rsi_overbought: float = RSI_OVERBOUGHT,
                 stop_loss: float = STOP_LOSS_PERCENT,
                 take_profit: float = TAKE_PROFIT_PERCENT):
        super().__init__("Momentum Strategy")
        self.rsi_oversold = rsi_oversold
        self.rsi_overbought = rsi_overbought
        self.stop_loss_pct = stop_loss
        self.take_profit_pct = take_profit
    
    def analyze(self, df: pd.DataFrame) -> pd.DataFrame:
        """Analyze price data and add momentum indicators."""
        df = df.copy()
        
        # Generate all indicators
        df = generate_signals(df)
        
        # Additional momentum indicators
        df['momentum'] = df['close'].pct_change(10) * 100
        df['momentum_ma'] = df['momentum'].rolling(5).mean()
        
        # Volatility
        df['volatility'] = df['close'].pct_change().rolling(20).std() * 100
        
        return df
    
    def generate_signal(self, df: pd.DataFrame, position: Optional[Dict] = None) -> TradeSignal:
        """Generate momentum-based trading signal."""
        if len(df) < 50:
            return TradeSignal(
                symbol=df['symbol'].iloc[0] if 'symbol' in df.columns else 'UNKNOWN',
                signal=Signal.HOLD,
                confidence=0.0,
                entry_price=0,
                reason="Not enough data"
            )
        
        # Analyze data
        df = self.analyze(df)
        
        # Get latest values
        latest = df.iloc[-1]
        prev = df.iloc[-2]
        
        symbol = df['symbol'].iloc[0] if 'symbol' in df.columns else 'UNKNOWN'
        current_price = latest['close']
        
        # Initialize score components
        buy_score = 0.0
        sell_score = 0.0
        
        # RSI analysis
        rsi = latest['rsi']
        if rsi < 30:
            buy_score += 2
        elif rsi < 40:
            buy_score += 1
        elif rsi > 70:
            sell_score += 2
        elif rsi > 60:
            sell_score += 1
        
        # MACD analysis
        if latest['macd_hist'] > 0 and prev['macd_hist'] <= 0:
            buy_score += 2  # MACD crossover bullish
        elif latest['macd_hist'] > 0:
            buy_score += 1
        elif latest['macd_hist'] < 0 and prev['macd_hist'] >= 0:
            sell_score += 2  # MACD crossover bearish
        elif latest['macd_hist'] < 0:
            sell_score += 1
        
        # Bollinger Bands
        if current_price < latest['bb_lower']:
            buy_score += 1.5  # Price below lower band - potential reversal
        elif current_price > latest['bb_upper']:
            sell_score += 1.5  # Price above upper band - potential reversal
        
        # Trend analysis (SMA)
        if latest['sma_20'] > latest['sma_50']:
            buy_score += 1
        else:
            sell_score += 1
        
        # Price position relative to SMAs
        if current_price > latest['sma_20'] and current_price > latest['sma_50']:
            buy_score += 0.5
        elif current_price < latest['sma_20'] and current_price < latest['sma_50']:
            sell_score += 0.5
        
        # Stochastic
        if latest['stoch_k'] < 20 and latest['stoch_k'] > latest['stoch_d']:
            buy_score += 1
        elif latest['stoch_k'] > 80 and latest['stoch_k'] < latest['stoch_d']:
            sell_score += 1
        
        # Calculate total scores
        total_buy_score = buy_score
        total_sell_score = sell_score
        
        # Calculate confidence based on signal strength
        max_possible = 7.5
        signal_strength = latest['signal_strength']
        
        # Determine signal
        net_score = total_buy_score - total_sell_score
        
        if net_score >= 3:
            signal = Signal.STRONG_BUY
            confidence = min(total_buy_score / max_possible, 1.0)
        elif net_score >= 1:
            signal = Signal.BUY
            confidence = min(total_buy_score / max_possible, 1.0)
        elif net_score <= -3:
            signal = Signal.STRONG_SELL
            confidence = min(total_sell_score / max_possible, 1.0)
        elif net_score <= -1:
            signal = Signal.SELL
            confidence = min(total_sell_score / max_possible, 1.0)
        else:
            signal = Signal.HOLD
            confidence = abs(signal_strength)
        
        # If we have a position, adjust signals
        if position and position.get('qty', 0) > 0:
            # Check stop loss / take profit
            entry_price = position.get('avg_price', current_price)
            pnl_pct = (current_price - entry_price) / entry_price * 100
            
            if pnl_pct <= -self.stop_loss_pct:
                signal = Signal.SELL
                confidence = 1.0
                reason = f"Stop loss triggered ({pnl_pct:.2f}%)"
            elif pnl_pct >= self.take_profit_pct:
                signal = Signal.SELL
                confidence = 1.0
                reason = f"Take profit triggered ({pnl_pct:.2f}%)"
            else:
                reason = f"P&L: {pnl_pct:.2f}%"
        else:
            reason = f"Buy: {total_buy_score:.1f}, Sell: {total_sell_score:.1f}"
        
        # Calculate stop loss and take profit for buy signals
        stop_loss = None
        take_profit = None
        
        if signal in [Signal.BUY, Signal.STRONG_BUY]:
            stop_loss = current_price * (1 - self.stop_loss_pct / 100)
            take_profit = current_price * (1 + self.take_profit_pct / 100)
        
        return TradeSignal(
            symbol=symbol,
            signal=signal,
            confidence=confidence,
            entry_price=current_price,
            stop_loss=stop_loss,
            take_profit=take_profit,
            reason=reason
        )


class MeanReversionStrategy(Strategy):
    """
    Mean reversion strategy using Bollinger Bands and RSI.
    Buys when price is oversold and at lower Bollinger Band.
    Sells when price is overbought and at upper Bollinger Band.
    """
    
    def __init__(self,
                 rsi_oversold: float = 25,
                 rsi_overbought: float = 75,
                 stop_loss: float = STOP_LOSS_PERCENT,
                 take_profit: float = TAKE_PROFIT_PERCENT):
        super().__init__("Mean Reversion Strategy")
        self.rsi_oversold = rsi_oversold
        self.rsi_overbought = rsi_overbought
        self.stop_loss_pct = stop_loss
        self.take_profit_pct = take_profit
    
    def analyze(self, df: pd.DataFrame) -> pd.DataFrame:
        """Analyze price data for mean reversion."""
        df = df.copy()
        
        # Bollinger Bands
        bb = BollingerBands(df['close'])
        df['bb_upper'] = bb['upper']
        df['bb_middle'] = bb['middle']
        df['bb_lower'] = bb['lower']
        
        # RSI
        df['rsi'] = RSI(df['close'], period=14)
        
        # BB position (0 = at lower band, 1 = at upper band)
        df['bb_position'] = (df['close'] - df['bb_lower']) / (df['bb_upper'] - df['bb_lower'])
        
        # Z-score
        df['z_score'] = (df['close'] - df['bb_middle']) / df['close'].rolling(20).std()
        
        return df
    
    def generate_signal(self, df: pd.DataFrame, position: Optional[Dict] = None) -> TradeSignal:
        """Generate mean reversion signal."""
        if len(df) < 30:
            return TradeSignal(
                symbol='UNKNOWN',
                signal=Signal.HOLD,
                confidence=0.0,
                entry_price=0,
                reason="Not enough data"
            )
        
        df = self.analyze(df)
        latest = df.iloc[-1]
        symbol = df['symbol'].iloc[0] if 'symbol' in df.columns else 'UNKNOWN'
        current_price = latest['close']
        
        buy_score = 0.0
        sell_score = 0.0
        
        # RSI conditions
        if latest['rsi'] < self.rsi_oversold:
            buy_score += 2
        elif latest['rsi'] > self.rsi_overbought:
            sell_score += 2
        
        # BB position
        if latest['bb_position'] < 0.2:  # Near lower band
            buy_score += 2
        elif latest['bb_position'] > 0.8:  # Near upper band
            sell_score += 2
        
        # Z-score
        if latest['z_score'] < -2:
            buy_score += 1.5
        elif latest['z_score'] > 2:
            sell_score += 1.5
        
        # Determine signal
        net_score = buy_score - sell_score
        max_possible = 5.5
        
        if net_score >= 3:
            signal = Signal.STRONG_BUY
            confidence = min(buy_score / max_possible, 1.0)
        elif net_score >= 1:
            signal = Signal.BUY
            confidence = min(buy_score / max_possible, 1.0)
        elif net_score <= -3:
            signal = Signal.STRONG_SELL
            confidence = min(sell_score / max_possible, 1.0)
        elif net_score <= -1:
            signal = Signal.SELL
            confidence = min(sell_score / max_possible, 1.0)
        else:
            signal = Signal.HOLD
            confidence = 0.3
        
        stop_loss = current_price * (1 - self.stop_loss_pct / 100) if signal in [Signal.BUY, Signal.STRONG_BUY] else None
        take_profit = current_price * (1 + self.take_profit_pct / 100) if signal in [Signal.BUY, Signal.STRONG_BUY] else None
        
        return TradeSignal(
            symbol=symbol,
            signal=signal,
            confidence=confidence,
            entry_price=current_price,
            stop_loss=stop_loss,
            take_profit=take_profit,
            reason=f"Buy: {buy_score:.1f}, Sell: {sell_score:.1f}, BB_pos: {latest['bb_position']:.2f}"
        )


class BreakoutStrategy(Strategy):
    """
    Breakout strategy using support/resistance and volume.
    Buys on upward breakouts with volume confirmation.
    Sells on downward breakouts.
    """
    
    def __init__(self,
                 lookback: int = 20,
                 volume_threshold: float = 1.5,
                 stop_loss: float = STOP_LOSS_PERCENT * 1.5,
                 take_profit: float = TAKE_PROFIT_PERCENT * 2):
        super().__init__("Breakout Strategy")
        self.lookback = lookback
        self.volume_threshold = volume_threshold
        self.stop_loss_pct = stop_loss
        self.take_profit_pct = take_profit
    
    def analyze(self, df: pd.DataFrame) -> pd.DataFrame:
        """Analyze for breakout conditions."""
        df = df.copy()
        
        # Support and resistance
        sr = SupportResistance(df['close'], self.lookback)
        df['resistance'] = sr['resistance']
        df['support'] = sr['support']
        
        # Volume analysis
        df['volume_ma'] = df['volume'].rolling(20).mean()
        df['volume_ratio'] = df['volume'] / df['volume_ma']
        
        # Price momentum
        df['price_change'] = df['close'].pct_change() * 100
        
        # High/low breakouts
        df['high_breakout'] = df['high'] > df['high'].shift(1).rolling(self.lookback).max()
        df['low_breakout'] = df['low'] < df['low'].shift(1).rolling(self.lookback).min()
        
        return df
    
    def generate_signal(self, df: pd.DataFrame, position: Optional[Dict] = None) -> TradeSignal:
        """Generate breakout signal."""
        if len(df) < self.lookback + 5:
            return TradeSignal(
                symbol='UNKNOWN',
                signal=Signal.HOLD,
                confidence=0.0,
                entry_price=0,
                reason="Not enough data"
            )
        
        df = self.analyze(df)
        latest = df.iloc[-1]
        prev = df.iloc[-2]
        symbol = df['symbol'].iloc[0] if 'symbol' in df.columns else 'UNKNOWN'
        current_price = latest['close']
        
        buy_score = 0.0
        sell_score = 0.0
        
        # Upward breakout with volume
        if latest['high_breakout'] and latest['volume_ratio'] > self.volume_threshold:
            buy_score += 2.5
        
        # Downward breakout with volume
        if latest['low_breakout'] and latest['volume_ratio'] > self.volume_threshold:
            sell_score += 2.5
        
        # Price above resistance
        if current_price > prev['resistance']:
            buy_score += 1.5
        elif current_price < prev['support']:
            sell_score += 1.5
        
        # Strong momentum
        if latest['price_change'] > 2:
            buy_score += 1
        elif latest['price_change'] < -2:
            sell_score += 1
        
        # Volume confirmation
        if latest['volume_ratio'] > 2:
            if buy_score > sell_score:
                buy_score += 0.5
            else:
                sell_score += 0.5
        
        # Determine signal
        net_score = buy_score - sell_score
        
        if net_score >= 2:
            signal = Signal.STRONG_BUY
            confidence = min(buy_score / 4.5, 1.0)
        elif net_score >= 0.5:
            signal = Signal.BUY
            confidence = min(buy_score / 4.5, 1.0)
        elif net_score <= -2:
            signal = Signal.STRONG_SELL
            confidence = min(sell_score / 4.5, 1.0)
        elif net_score <= -0.5:
            signal = Signal.SELL
            confidence = min(sell_score / 4.5, 1.0)
        else:
            signal = Signal.HOLD
            confidence = 0.2
        
        stop_loss = current_price * (1 - self.stop_loss_pct / 100) if signal in [Signal.BUY, Signal.STRONG_BUY] else None
        take_profit = current_price * (1 + self.take_profit_pct / 100) if signal in [Signal.BUY, Signal.STRONG_BUY] else None
        
        return TradeSignal(
            symbol=symbol,
            signal=signal,
            confidence=confidence,
            entry_price=current_price,
            stop_loss=stop_loss,
            take_profit=take_profit,
            reason=f"Buy: {buy_score:.1f}, Sell: {sell_score:.1f}, Vol_ratio: {latest['volume_ratio']:.2f}"
        )