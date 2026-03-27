"""
Risk/Reward Calculator Module
Task: QNT-005 - Calculate risk/reward ratios and position sizing

Calculates:
- Risk/reward ratios
- Position sizing based on account
- Stop loss levels
- Take profit targets
- Expected value calculations
"""

import os
import json
from datetime import datetime
from typing import Dict, List, Optional, Tuple
from dataclasses import dataclass, field
from enum import Enum
import math

# Local imports
import sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from utils.db import DatabaseManager


class RiskLevel(Enum):
    """Risk level classification"""
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    EXTREME = "extreme"


class TradeDirection(Enum):
    """Trade direction"""
    LONG = "long"
    SHORT = "short"


@dataclass
class RiskRewardResult:
    """Risk/reward calculation result"""
    symbol: str
    direction: TradeDirection
    entry_price: float
    stop_loss: float
    take_profit: float
    risk_per_share: float
    reward_per_share: float
    risk_reward_ratio: float
    position_size: int
    dollar_risk: float
    dollar_reward: float
    win_probability: float
    expected_value: float
    risk_level: RiskLevel
    account_risk_percent: float
    metadata: Dict = field(default_factory=dict)
    
    def to_dict(self) -> Dict:
        return {
            "symbol": self.symbol,
            "direction": self.direction.value,
            "entry_price": self.entry_price,
            "stop_loss": self.stop_loss,
            "take_profit": self.take_profit,
            "risk_per_share": self.risk_per_share,
            "reward_per_share": self.reward_per_share,
            "risk_reward_ratio": self.risk_reward_ratio,
            "position_size": self.position_size,
            "dollar_risk": self.dollar_risk,
            "dollar_reward": self.dollar_reward,
            "win_probability": self.win_probability,
            "expected_value": self.expected_value,
            "risk_level": self.risk_level.value,
            "account_risk_percent": self.account_risk_percent,
            "metadata": self.metadata
        }


@dataclass
class PositionSizing:
    """Position sizing recommendation"""
    symbol: str
    shares: int
    dollar_amount: float
    account_percent: float
    max_loss_amount: float
    max_loss_percent: float
    stop_price: float
    take_profit_price: float
    risk_reward_ratio: float
    kelly_fraction: float
    confidence: float
    
    def to_dict(self) -> Dict:
        return {
            "symbol": self.symbol,
            "shares": self.shares,
            "dollar_amount": self.dollar_amount,
            "account_percent": self.account_percent,
            "max_loss_amount": self.max_loss_amount,
            "max_loss_percent": self.max_loss_percent,
            "stop_price": self.stop_price,
            "take_profit_price": self.take_profit_price,
            "risk_reward_ratio": self.risk_reward_ratio,
            "kelly_fraction": self.kelly_fraction,
            "confidence": self.confidence
        }


class RiskRewardCalculator:
    """Calculates risk/reward metrics and position sizing"""
    
    # Default risk parameters
    DEFAULT_ACCOUNT_RISK = 1.0  # 1% of account per trade
    MAX_ACCOUNT_RISK = 2.0  # Maximum 2% per trade
    MIN_RISK_REWARD = 1.5  # Minimum 1.5:1 ratio
    GOOD_RISK_REWARD = 2.0  # Good ratio at 2:1
    EXCELLENT_RISK_REWARD = 3.0  # Excellent at 3:1
    
    # Position sizing methods
    SIZING_FIXED = "fixed"
    SIZING_VOLATILITY = "volatility"
    SIZING_KELLY = "kelly"
    SIZING_RISK_PARITY = "risk_parity"
    
    def __init__(self, db_path: str = None):
        """Initialize risk/reward calculator"""
        self.db = DatabaseManager(db_path) if db_path else DatabaseManager()
    
    def calculate_risk_reward(self, symbol: str, direction: TradeDirection,
                             entry_price: float, stop_loss: float,
                             take_profit: float, account_value: float,
                             risk_percent: float = 1.0,
                             win_probability: float = None,
                             atr: float = None) -> RiskRewardResult:
        """
        Calculate risk/reward metrics for a trade.
        
        Args:
            symbol: Stock symbol
            direction: LONG or SHORT
            entry_price: Entry price
            stop_loss: Stop loss price
            take_profit: Take profit price
            account_value: Total account value
            risk_percent: Percentage of account to risk (default 1%)
            win_probability: Estimated win probability (optional)
            atr: Average True Range for volatility adjustment (optional)
            
        Returns:
            RiskRewardResult with all calculations
        """
        # Calculate per-share risk and reward
        if direction == TradeDirection.LONG:
            risk_per_share = entry_price - stop_loss
            reward_per_share = take_profit - entry_price
        else:
            risk_per_share = stop_loss - entry_price
            reward_per_share = entry_price - take_profit
        
        # Ensure positive values
        risk_per_share = abs(risk_per_share)
        reward_per_share = abs(reward_per_share)
        
        # Calculate risk/reward ratio
        if risk_per_share > 0:
            risk_reward_ratio = reward_per_share / risk_per_share
        else:
            risk_reward_ratio = 0.0
        
        # Calculate position size
        dollar_risk = account_value * (risk_percent / 100)
        if risk_per_share > 0:
            position_size = int(dollar_risk / risk_per_share)
        else:
            position_size = 0
        
        # Calculate actual dollar amounts
        dollar_reward = position_size * reward_per_share
        
        # Estimate win probability if not provided
        if win_probability is None:
            win_probability = self._estimate_win_probability(
                risk_reward_ratio, atr, entry_price
            )
        
        # Calculate expected value
        expected_value = (win_probability * reward_per_share) - ((1 - win_probability) * risk_per_share)
        
        # Determine risk level
        risk_level = self._determine_risk_level(risk_reward_ratio, win_probability, atr, entry_price)
        
        # Actual account risk percent
        actual_risk = (position_size * risk_per_share) / account_value * 100
        
        return RiskRewardResult(
            symbol=symbol,
            direction=direction,
            entry_price=entry_price,
            stop_loss=stop_loss,
            take_profit=take_profit,
            risk_per_share=risk_per_share,
            reward_per_share=reward_per_share,
            risk_reward_ratio=risk_reward_ratio,
            position_size=position_size,
            dollar_risk=dollar_risk,
            dollar_reward=dollar_reward,
            win_probability=win_probability,
            expected_value=expected_value,
            risk_level=risk_level,
            account_risk_percent=actual_risk,
            metadata={
                "atr": atr,
                "account_value": account_value,
                "target_risk_percent": risk_percent
            }
        )
    
    def calculate_position_size(self, symbol: str, account_value: float,
                                entry_price: float, stop_loss: float,
                                method: str = "fixed",
                                risk_percent: float = 1.0,
                                atr: float = None,
                                win_rate: float = None,
                                avg_win: float = None,
                                avg_loss: float = None) -> PositionSizing:
        """
        Calculate position size using various methods.
        
        Args:
            symbol: Stock symbol
            account_value: Total account value
            entry_price: Entry price
            stop_loss: Stop loss price
            method: Sizing method (fixed, volatility, kelly)
            risk_percent: Percentage of account to risk
            atr: Average True Range (for volatility method)
            win_rate: Historical win rate (for Kelly)
            avg_win: Average winning trade amount (for Kelly)
            avg_loss: Average losing trade amount (for Kelly)
            
        Returns:
            PositionSizing with recommendations
        """
        risk_per_share = abs(entry_price - stop_loss)
        
        if method == self.SIZING_FIXED:
            shares, dollar_amount = self._fixed_sizing(
                account_value, entry_price, risk_per_share, risk_percent
            )
            kelly_fraction = 0
        
        elif method == self.SIZING_VOLATILITY:
            shares, dollar_amount = self._volatility_sizing(
                account_value, entry_price, atr, risk_percent
            )
            kelly_fraction = 0
        
        elif method == self.SIZING_KELLY:
            shares, dollar_amount, kelly_fraction = self._kelly_sizing(
                account_value, entry_price, win_rate, avg_win, avg_loss
            )
        
        else:
            shares, dollar_amount = self._fixed_sizing(
                account_value, entry_price, risk_per_share, risk_percent
            )
            kelly_fraction = 0
        
        # Calculate metrics
        account_percent = (dollar_amount / account_value) * 100
        max_loss_amount = shares * risk_per_share
        max_loss_percent = (max_loss_amount / account_value) * 100
        
        # Calculate take profit based on risk/reward
        take_profit_price = entry_price + (entry_price - stop_loss) * 2  # 2:1 R:R
        if entry_price < stop_loss:  # Short position
            take_profit_price = entry_price - (stop_loss - entry_price) * 2
        
        risk_reward_ratio = 2.0  # Target 2:1
        
        return PositionSizing(
            symbol=symbol,
            shares=shares,
            dollar_amount=dollar_amount,
            account_percent=account_percent,
            max_loss_amount=max_loss_amount,
            max_loss_percent=max_loss_percent,
            stop_price=stop_loss,
            take_profit_price=take_profit_price,
            risk_reward_ratio=risk_reward_ratio,
            kelly_fraction=kelly_fraction,
            confidence=0.8 if method == self.SIZING_FIXED else 0.7
        )
    
    def _fixed_sizing(self, account_value: float, entry_price: float,
                      risk_per_share: float, risk_percent: float) -> Tuple[int, float]:
        """Fixed percentage position sizing"""
        dollar_risk = account_value * (risk_percent / 100)
        
        if risk_per_share > 0:
            shares = int(dollar_risk / risk_per_share)
        else:
            shares = 0
        
        dollar_amount = shares * entry_price
        return shares, dollar_amount
    
    def _volatility_sizing(self, account_value: float, entry_price: float,
                           atr: float, risk_percent: float) -> Tuple[int, float]:
        """Volatility-adjusted position sizing"""
        if atr is None or atr <= 0:
            return self._fixed_sizing(account_value, entry_price, atr, risk_percent)
        
        # Use ATR as the risk metric
        dollar_risk = account_value * (risk_percent / 100)
        shares = int(dollar_risk / atr)
        dollar_amount = shares * entry_price
        
        return shares, dollar_amount
    
    def _kelly_sizing(self, account_value: float, entry_price: float,
                      win_rate: float, avg_win: float, avg_loss: float) -> Tuple[int, float, float]:
        """Kelly Criterion position sizing"""
        if win_rate is None or avg_win is None or avg_loss is None:
            return self._fixed_sizing(account_value, entry_price, avg_loss, 1.0) + (0,)
        
        if avg_loss <= 0:
            return self._fixed_sizing(account_value, entry_price, avg_win * 0.1, 1.0) + (0,)
        
        # Kelly formula: f = (p * b - q) / b
        # where p = win probability, q = loss probability, b = win/loss ratio
        p = win_rate
        q = 1 - win_rate
        b = avg_win / avg_loss if avg_loss > 0 else 1
        
        kelly_fraction = (p * b - q) / b
        
        # Cap Kelly at 25% and use half-Kelly for safety
        kelly_fraction = max(0, min(0.25, kelly_fraction * 0.5))
        
        # Calculate position size
        dollar_amount = account_value * kelly_fraction
        shares = int(dollar_amount / entry_price)
        
        return shares, dollar_amount, kelly_fraction
    
    def _estimate_win_probability(self, risk_reward_ratio: float, 
                                  atr: float, price: float) -> float:
        """Estimate win probability based on setup quality"""
        # Base probability
        base_prob = 0.5
        
        # Adjust for risk/reward ratio
        if risk_reward_ratio >= 3.0:
            base_prob -= 0.05  # Harder targets
        elif risk_reward_ratio >= 2.0:
            base_prob += 0.05  # Good setup
        elif risk_reward_ratio >= 1.5:
            base_prob += 0.10  # Easier target
        
        # Adjust for volatility
        if atr and price > 0:
            atr_percent = atr / price
            if atr_percent > 0.05:  # High volatility
                base_prob -= 0.05
            elif atr_percent < 0.02:  # Low volatility
                base_prob -= 0.03
        
        return max(0.3, min(0.7, base_prob))
    
    def _determine_risk_level(self, risk_reward_ratio: float, 
                              win_probability: float, atr: float, price: float) -> RiskLevel:
        """Determine overall risk level"""
        risk_score = 0
        
        # Risk/reward contribution
        if risk_reward_ratio < 1.0:
            risk_score += 3
        elif risk_reward_ratio < 1.5:
            risk_score += 2
        elif risk_reward_ratio < 2.0:
            risk_score += 1
        
        # Win probability contribution
        if win_probability < 0.4:
            risk_score += 2
        elif win_probability < 0.5:
            risk_score += 1
        
        # Volatility contribution
        if atr and price > 0:
            atr_percent = atr / price
            if atr_percent > 0.05:
                risk_score += 2
            elif atr_percent > 0.03:
                risk_score += 1
        
        # Classify
        if risk_score >= 5:
            return RiskLevel.EXTREME
        elif risk_score >= 3:
            return RiskLevel.HIGH
        elif risk_score >= 1:
            return RiskLevel.MEDIUM
        else:
            return RiskLevel.LOW
    
    def calculate_optimal_stop(self, entry_price: float, direction: TradeDirection,
                               atr: float = None, support_resistance: List[float] = None,
                               volatility_percentile: float = 0.5) -> float:
        """
        Calculate optimal stop loss level.
        
        Args:
            entry_price: Entry price
            direction: LONG or SHORT
            atr: Average True Range (optional)
            support_resistance: Support/resistance levels (optional)
            volatility_percentile: Volatility percentile 0-1 (optional)
            
        Returns:
            Optimal stop loss price
        """
        # Default stop distance
        default_stop_percent = 0.02  # 2%
        
        # Adjust for volatility
        if volatility_percentile > 0.75:
            default_stop_percent = 0.03  # Wider stop for high volatility
        elif volatility_percentile < 0.25:
            default_stop_percent = 0.015  # Tighter stop for low volatility
        
        # Use ATR if available
        if atr:
            stop_distance = atr * 1.5  # 1.5x ATR stop
        else:
            stop_distance = entry_price * default_stop_percent
        
        # Consider support/resistance
        if support_resistance:
            if direction == TradeDirection.LONG:
                # Find nearest support below entry
                supports_below = [s for s in support_resistance if s < entry_price]
                if supports_below:
                    nearest_support = max(supports_below)
                    # Place stop just below support
                    stop_distance = max(stop_distance, entry_price - nearest_support)
            else:
                # Find nearest resistance above entry
                resistance_above = [r for r in support_resistance if r > entry_price]
                if resistance_above:
                    nearest_resistance = min(resistance_above)
                    # Place stop just above resistance
                    stop_distance = max(stop_distance, nearest_resistance - entry_price)
        
        # Calculate stop price
        if direction == TradeDirection.LONG:
            stop_loss = entry_price - stop_distance
        else:
            stop_loss = entry_price + stop_distance
        
        return round(stop_loss, 2)
    
    def calculate_take_profit_targets(self, entry_price: float, stop_loss: float,
                                       direction: TradeDirection,
                                       levels: List[float] = None) -> List[Dict]:
        """
        Calculate multiple take profit targets.
        
        Args:
            entry_price: Entry price
            stop_loss: Stop loss price
            direction: LONG or SHORT
            levels: List of risk/reward ratios for targets (default [1.5, 2.0, 3.0])
            
        Returns:
            List of target dictionaries with price and percentage
        """
        if levels is None:
            levels = [1.5, 2.0, 3.0]
        
        risk_distance = abs(entry_price - stop_loss)
        targets = []
        
        for level in levels:
            if direction == TradeDirection.LONG:
                target_price = entry_price + (risk_distance * level)
            else:
                target_price = entry_price - (risk_distance * level)
            
            targets.append({
                "risk_reward": level,
                "price": round(target_price, 2),
                "percent_from_entry": round((target_price - entry_price) / entry_price * 100, 2)
            })
        
        return targets
    
    def calculate_break_even(self, entry_price: float, stop_loss: float,
                            direction: TradeDirection, commission: float = 0.01) -> float:
        """
        Calculate break-even price including commissions.
        
        Args:
            entry_price: Entry price
            stop_loss: Stop loss price
            direction: LONG or SHORT
            commission: Commission per share (default $0.01)
            
        Returns:
            Break-even price
        """
        risk_distance = abs(entry_price - stop_loss)
        
        # Need to cover risk distance + commission
        if direction == TradeDirection.LONG:
            break_even = entry_price + risk_distance + commission
        else:
            break_even = entry_price - risk_distance - commission
        
        return round(break_even, 2)


# Convenience functions for OpenClaw integration
def calculate_trade_risk(symbol: str, direction: str, entry: float,
                         stop_loss: float, take_profit: float,
                         account_value: float, risk_percent: float = 1.0) -> Dict:
    """
    Calculate risk/reward for a trade.
    
    Args:
        symbol: Stock symbol
        direction: "long" or "short"
        entry: Entry price
        stop_loss: Stop loss price
        take_profit: Take profit price
        account_value: Account value
        risk_percent: Risk percentage (default 1%)
        
    Returns:
        Risk/reward calculation results
    """
    calculator = RiskRewardCalculator()
    
    trade_direction = TradeDirection.LONG if direction.lower() == "long" else TradeDirection.SHORT
    
    result = calculator.calculate_risk_reward(
        symbol=symbol,
        direction=trade_direction,
        entry_price=entry,
        stop_loss=stop_loss,
        take_profit=take_profit,
        account_value=account_value,
        risk_percent=risk_percent
    )
    
    return result.to_dict()


def get_position_size(symbol: str, account_value: float, entry: float,
                     stop_loss: float, method: str = "fixed",
                     risk_percent: float = 1.0) -> Dict:
    """
    Get recommended position size.
    
    Args:
        symbol: Stock symbol
        account_value: Account value
        entry: Entry price
        stop_loss: Stop loss price
        method: Sizing method (fixed, volatility, kelly)
        risk_percent: Risk percentage
        
    Returns:
        Position sizing recommendations
    """
    calculator = RiskRewardCalculator()
    
    sizing = calculator.calculate_position_size(
        symbol=symbol,
        account_value=account_value,
        entry_price=entry,
        stop_loss=stop_loss,
        method=method,
        risk_percent=risk_percent
    )
    
    return sizing.to_dict()


def get_optimal_stops(entry: float, direction: str, atr: float = None) -> Dict:
    """
    Calculate optimal stop loss and take profit levels.
    
    Args:
        entry: Entry price
        direction: "long" or "short"
        atr: Average True Range (optional)
        
    Returns:
        Stop loss and take profit recommendations
    """
    calculator = RiskRewardCalculator()
    
    trade_direction = TradeDirection.LONG if direction.lower() == "long" else TradeDirection.SHORT
    
    stop_loss = calculator.calculate_optimal_stop(entry, trade_direction, atr)
    targets = calculator.calculate_take_profit_targets(entry, stop_loss, trade_direction)
    
    return {
        "entry": entry,
        "stop_loss": stop_loss,
        "take_profit_targets": targets,
        "direction": direction
    }


if __name__ == "__main__":
    # Test the risk/reward calculator
    print("Testing Risk/Reward Calculator...")
    
    calculator = RiskRewardCalculator()
    
    # Test long position
    result = calculator.calculate_risk_reward(
        symbol="AAPL",
        direction=TradeDirection.LONG,
        entry_price=150.0,
        stop_loss=147.0,
        take_profit=156.0,
        account_value=10000,
        risk_percent=1.0,
        win_probability=0.55
    )
    
    print(f"Long Position: {json.dumps(result.to_dict(), indent=2)}")
    
    # Test position sizing
    sizing = calculator.calculate_position_size(
        symbol="AAPL",
        account_value=10000,
        entry_price=150.0,
        stop_loss=147.0,
        method="fixed",
        risk_percent=1.0
    )
    
    print(f"\nPosition Sizing: {json.dumps(sizing.to_dict(), indent=2)}")
    
    # Test optimal stops
    stops = calculator.calculate_optimal_stop(150.0, TradeDirection.LONG, atr=3.0)
    targets = calculator.calculate_take_profit_targets(150.0, stops, TradeDirection.LONG)
    
    print(f"\nStop Loss: {stops}")
    print(f"Take Profit Targets: {json.dumps(targets, indent=2)}")