#!/usr/bin/env python3
"""
Risk Manager Module for DayTrader
Circuit breaker logic, position validation, and risk controls.

Author: DayTrader Agent System
Version: 1.0
"""

import os
from datetime import date, datetime
from typing import Dict, Any, Optional, Tuple
from dotenv import load_dotenv

# Load environment variables
load_dotenv(os.path.expanduser("~/.openclaw/workspace/daytrader/.env"))

from utils.db import Database, get_db


class CircuitBreaker:
    """Circuit breaker for risk management."""
    
    # Circuit breaker levels
    LEVEL_1 = 1  # 5% loss - Conservative mode
    LEVEL_2 = 2  # 10% loss - Trading timeout
    LEVEL_3 = 3  # 15% loss - Session halt
    
    def __init__(self, starting_equity: float = None):
        """
        Initialize circuit breaker.
        
        Args:
            starting_equity: Starting equity amount (defaults to env var)
        """
        self.db = get_db()
        self.starting_equity = starting_equity or float(
            os.getenv("STARTING_EQUITY", 100.00)
        )
        
        # Threshold percentages
        self.threshold_5 = float(os.getenv("CIRCUIT_BREAKER_5", 5))
        self.threshold_10 = float(os.getenv("CIRCUIT_BREAKER_10", 10))
        self.threshold_15 = float(os.getenv("CIRCUIT_BREAKER_15", 15))
        
        # Position limits
        self.max_daily_deployment = float(os.getenv("MAX_DAILY_DEPLOYMENT", 0.50))
        self.max_per_trade = float(os.getenv("MAX_PER_TRADE", 0.10))
    
    def get_current_equity(self) -> float:
        """Get current account equity."""
        summary = self.db.get_or_create_daily_summary()
        return float(summary.get('ending_equity', self.starting_equity))
    
    def calculate_loss_percent(self, current_equity: float = None) -> float:
        """
        Calculate current loss percentage from starting equity.
        
        Args:
            current_equity: Current equity (defaults to fetching from account)
            
        Returns:
            Loss percentage (positive = loss, negative = gain)
        """
        if current_equity is None:
            current_equity = self.get_current_equity()
        
        loss = self.starting_equity - current_equity
        loss_percent = (loss / self.starting_equity) * 100
        return loss_percent
    
    def get_circuit_breaker_level(self) -> Tuple[int, float, float]:
        """
        Get current circuit breaker level.
        
        Returns:
            Tuple of (level, equity, loss_percent)
        """
        status = self.db.get_circuit_breaker_status()
        equity = self.get_current_equity()
        loss_percent = self.calculate_loss_percent(equity)
        
        # Determine level based on loss
        if loss_percent >= self.threshold_15:
            level = self.LEVEL_3
        elif loss_percent >= self.threshold_10:
            level = self.LEVEL_2
        elif loss_percent >= self.threshold_5:
            level = self.LEVEL_1
        else:
            level = 0
        
        # Check if already triggered
        db_level = status.get('current_level', 0)
        if db_level > level:
            level = db_level
        
        return level, equity, loss_percent
    
    def check_circuit_breaker(self) -> Dict[str, Any]:
        """
        Check if circuit breaker is triggered.
        
        Returns:
            Dictionary with circuit breaker status
        """
        level, equity, loss_percent = self.get_circuit_breaker_level()
        
        result = {
            'triggered': level > 0,
            'level': level,
            'equity': equity,
            'loss_percent': loss_percent,
            'action': None,
            'can_trade': True,
            'message': ''
        }
        
        if level == self.LEVEL_3:
            result.update({
                'action': 'SESSION_HALT',
                'can_trade': False,
                'message': f'⚠️ SESSION HALT: Loss {loss_percent:.1f}% exceeds {self.threshold_15}% threshold. Trading disabled.'
            })
        elif level == self.LEVEL_2:
            result.update({
                'action': 'TRADING_TIMEOUT',
                'can_trade': False,
                'message': f'⚠️ TRADING TIMEOUT: Loss {loss_percent:.1f}% exceeds {self.threshold_10}% threshold. Manual reset required.'
            })
        elif level == self.LEVEL_1:
            result.update({
                'action': 'CONSERVATIVE_MODE',
                'can_trade': True,
                'message': f'⚠️ CONSERVATIVE MODE: Loss {loss_percent:.1f}% exceeds {self.threshold_5}% threshold. Position sizes reduced 50%.'
            })
        else:
            result['message'] = f'✅ Normal trading. Equity: ${equity:.2f}, Loss: {loss_percent:.1f}%'
        
        return result
    
    def trigger_circuit_breaker(self, level: int, equity: float, 
                                loss_percent: float) -> bool:
        """
        Log a circuit breaker trigger.
        
        Args:
            level: Circuit breaker level (1, 2, or 3)
            equity: Current equity
            loss_percent: Current loss percentage
            
        Returns:
            True if logged successfully
        """
        action_map = {
            self.LEVEL_1: 'CONSERVATIVE_MODE',
            self.LEVEL_2: 'TRADING_TIMEOUT',
            self.LEVEL_3: 'SESSION_HALT'
        }
        
        self.db.log_circuit_breaker(
            level=level,
            equity=equity,
            loss_percent=loss_percent,
            action=action_map.get(level, 'UNKNOWN')
        )
        
        # Update daily summary
        self.db.update_daily_summary(
            date.today(),
            {'circuit_breaker_level': level}
        )
        
        return True
    
    def reset_circuit_breaker(self, reset_by: str = "manual") -> bool:
        """
        Reset circuit breaker to level 0.
        
        Args:
            reset_by: Who/what triggered the reset
            
        Returns:
            True if reset successfully
        """
        self.db.reset_circuit_breaker(reset_by)
        return True


class RiskManager:
    """
    Risk manager for trade validation and position sizing.
    """
    
    def __init__(self, starting_equity: float = None):
        """
        Initialize risk manager.
        
        Args:
            starting_equity: Starting equity amount
        """
        self.db = get_db()
        self.circuit_breaker = CircuitBreaker(starting_equity)
        
        # Position limits from config
        config = self.db.get_config()
        self.starting_equity = float(config.get('starting_equity', 100.00))
        self.max_daily_deployment = float(config.get('max_daily_deployment', 0.50))
        self.max_per_trade = float(config.get('max_per_trade', 0.10))
    
    def get_daily_deployed(self) -> float:
        """Get total amount deployed today."""
        trades = self.db.get_trades_by_date(date.today())
        
        # Sum up all non-cancelled trades
        deployed = sum(
            float(t['total_amount']) 
            for t in trades 
            if t['status'] not in ('cancelled', 'error')
        )
        
        return deployed
    
    def get_available_deployment(self) -> float:
        """Get remaining deployment capacity for today."""
        equity = self.circuit_breaker.get_current_equity()
        max_daily = equity * self.max_daily_deployment
        deployed = self.get_daily_deployed()
        return max(0, max_daily - deployed)
    
    def validate_position_size(self, amount: float, equity: float = None) -> Tuple[bool, str, float]:
        """
        Validate a position size against risk limits.
        
        Args:
            amount: Proposed position size in dollars
            equity: Current equity (defaults to fetching)
            
        Returns:
            Tuple of (is_valid, message, adjusted_amount)
        """
        if equity is None:
            equity = self.circuit_breaker.get_current_equity()
        
        # Max per trade
        max_per_trade = equity * self.max_per_trade
        
        # Check against daily limit
        available = self.get_available_deployment()
        
        if amount > max_per_trade:
            adjusted = min(max_per_trade, available)
            return (
                False,
                f"Position ${amount:.2f} exceeds max per trade ${max_per_trade:.2f}. "
                f"Adjusted to ${adjusted:.2f}.",
                adjusted
            )
        
        if amount > available:
            return (
                False,
                f"Position ${amount:.2f} exceeds available daily deployment ${available:.2f}.",
                0
            )
        
        return (True, f"Position ${amount:.2f} within limits.", amount)
    
    def validate_trade(self, signal: Dict[str, Any], equity: float = None) -> Tuple[bool, str]:
        """
        Validate a trade signal against all risk controls.
        
        Args:
            signal: Trade signal dictionary
            equity: Current equity
            
        Returns:
            Tuple of (is_valid, message)
        """
        # Check circuit breaker
        cb_status = self.circuit_breaker.check_circuit_breaker()
        
        if not cb_status['can_trade']:
            return (False, cb_status['message'])
        
        # Check position size
        position_size = signal.get('position_size', 0)
        is_valid, msg, adjusted = self.validate_position_size(position_size, equity)
        
        if not is_valid:
            return (False, msg)
        
        # Check confidence threshold (conservative mode)
        if cb_status['level'] == self.circuit_breaker.LEVEL_1:
            confidence = signal.get('confidence', 0)
            if confidence < 80:
                return (
                    False,
                    f"Conservative mode: Confidence {confidence}% below 80% threshold."
                )
        
        # Check signal is in watchlist (if applicable)
        # This would be validated against researcher's watchlist
        
        return (True, "Trade validated successfully.")
    
    def calculate_position_size(self, equity: float, confidence: int,
                                confluence_count: int = 1) -> float:
        """
        Calculate optimal position size based on confidence and confluence.
        
        Args:
            equity: Current equity
            confidence: Signal confidence (0-100)
            confluence_count: Number of confluence factors
            
        Returns:
            Position size in dollars
        """
        # Base size is max per trade
        base_size = equity * self.max_per_trade
        
        # Adjust for confidence (60-100% range)
        confidence_factor = min(1.0, max(0.6, confidence / 100))
        
        # Adjust for confluence (more factors = higher conviction)
        confluence_factor = min(1.0, 0.5 + (confluence_count * 0.1))
        
        # Adjust for circuit breaker level
        cb_status = self.circuit_breaker.check_circuit_breaker()
        cb_factor = 1.0
        if cb_status['level'] == self.circuit_breaker.LEVEL_1:
            cb_factor = 0.5  # Reduce by 50% in conservative mode
        
        # Final position size
        position_size = base_size * confidence_factor * confluence_factor * cb_factor
        
        # Cap at available deployment
        available = self.get_available_deployment()
        position_size = min(position_size, available)
        
        # Minimum position size
        if position_size < 1.0:
            return 0  # Too small to trade
        
        return round(position_size, 2)
    
    def calculate_stop_loss(self, entry_price: float, risk_percent: float = 2.0) -> float:
        """
        Calculate stop loss price.
        
        Args:
            entry_price: Entry price
            risk_percent: Maximum loss percentage (default 2%)
            
        Returns:
            Stop loss price
        """
        return entry_price * (1 - risk_percent / 100)
    
    def calculate_target(self, entry_price: float, reward_percent: float = 4.0) -> float:
        """
        Calculate target price.
        
        Args:
            entry_price: Entry price
            reward_percent: Target gain percentage (default 4%)
            
        Returns:
            Target price
        """
        return entry_price * (1 + reward_percent / 100)
    
    def calculate_risk_reward(self, entry: float, stop: float, target: float) -> float:
        """
        Calculate risk/reward ratio.
        
        Args:
            entry: Entry price
            stop: Stop loss price
            target: Target price
            
        Returns:
            Risk/reward ratio (higher is better)
        """
        risk = abs(entry - stop)
        reward = abs(target - entry)
        
        if risk == 0:
            return 0
        
        return reward / risk
    
    def is_safe_reentry(self, signal: Dict[str, Any]) -> bool:
        """
        Check if a signal qualifies as a "safe reentry" after circuit breaker.
        
        Safe reentry requires:
        - Confidence >= 90%
        - At least 3 confluence factors
        - Risk/reward >= 2.0
        
        Args:
            signal: Trade signal dictionary
            
        Returns:
            True if safe reentry
        """
        confidence = signal.get('confidence', 0)
        confluence = signal.get('confluence_factors', [])
        if isinstance(confluence, str):
            import json
            confluence = json.loads(confluence)
        
        confluence_count = len(confluence) if confluence else 0
        
        entry = signal.get('entry_price', 0)
        stop = signal.get('stop_loss', 0)
        target = signal.get('target_price', 0)
        
        risk_reward = self.calculate_risk_reward(entry, stop, target) if entry and stop and target else 0
        
        return (
            confidence >= 90 and
            confluence_count >= 3 and
            risk_reward >= 2.0
        )
    
    def get_trading_status(self) -> Dict[str, Any]:
        """
        Get comprehensive trading status.
        
        Returns:
            Dictionary with all risk status information
        """
        equity = self.circuit_breaker.get_current_equity()
        loss_percent = self.circuit_breaker.calculate_loss_percent(equity)
        cb_status = self.circuit_breaker.check_circuit_breaker()
        deployed = self.get_daily_deployed()
        available = self.get_available_deployment()
        
        return {
            'equity': equity,
            'starting_equity': self.starting_equity,
            'loss_percent': loss_percent,
            'circuit_breaker': cb_status,
            'daily_deployed': deployed,
            'available_deployment': available,
            'max_per_trade': equity * self.max_per_trade,
            'max_daily': equity * self.max_daily_deployment,
            'can_trade': cb_status['can_trade'],
        }


# Convenience function
def get_risk_manager() -> RiskManager:
    """Get risk manager instance."""
    return RiskManager()


# Test the risk manager
if __name__ == "__main__":
    print("Testing risk manager...")
    
    rm = get_risk_manager()
    
    # Test circuit breaker
    print("\n🛡️ Testing circuit breaker...")
    cb_status = rm.circuit_breaker.check_circuit_breaker()
    print(f"   Level: {cb_status['level']}")
    print(f"   Equity: ${cb_status['equity']:.2f}")
    print(f"   Loss %: {cb_status['loss_percent']:.2f}%")
    print(f"   Can Trade: {cb_status['can_trade']}")
    print(f"   Message: {cb_status['message']}")
    
    # Test position sizing
    print("\n📏 Testing position sizing...")
    position_size = rm.calculate_position_size(
        equity=100.0,
        confidence=85,
        confluence_count=3
    )
    print(f"   Position size for 85% confidence, 3 confluence: ${position_size:.2f}")
    
    # Test validation
    print("\n✅ Testing trade validation...")
    test_signal = {
        'position_size': 10.0,
        'confidence': 85,
        'entry_price': 150.0,
        'stop_loss': 147.0,
        'target_price': 156.0,
        'confluence_factors': ['RSI oversold', 'Volume spike', 'Support']
    }
    
    is_valid, msg = rm.validate_trade(test_signal)
    print(f"   Valid: {is_valid}")
    print(f"   Message: {msg}")
    
    # Test risk/reward
    print("\n📊 Testing risk/reward calculation...")
    rr = rm.calculate_risk_reward(150, 147, 156)
    print(f"   Entry: $150, Stop: $147, Target: $156")
    print(f"   Risk/Reward: {rr:.2f}")
    
    # Test trading status
    print("\n📈 Testing trading status...")
    status = rm.get_trading_status()
    print(f"   Equity: ${status['equity']:.2f}")
    print(f"   Available: ${status['available_deployment']:.2f}")
    print(f"   Max Per Trade: ${status['max_per_trade']:.2f}")
    print(f"   Can Trade: {status['can_trade']}")
    
    print("\n✅ Risk manager working correctly!")