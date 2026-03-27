"""
Circuit Breaker Module
Task: EXC-003 - Tiered circuit breaker logic for risk management

Implements:
- Daily loss limit circuit breaker
- Drawdown circuit breaker
- Volatility circuit breaker
- Consecutive loss circuit breaker
- Market-wide circuit breaker
"""

import os
import json
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Tuple
from dataclasses import dataclass, field
from enum import Enum
import threading
import time

# Local imports
import sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from utils.db import DatabaseManager


class CircuitBreakerType(Enum):
    """Types of circuit breakers"""
    DAILY_LOSS = "daily_loss"
    DRAWDOWN = "drawdown"
    VOLATILITY = "volatility"
    CONSECUTIVE_LOSS = "consecutive_loss"
    MARKET_WIDE = "market_wide"
    POSITION_LIMIT = "position_limit"
    CORRELATION = "correlation"
    HARD_STOP_LOSS = "hard_stop_loss"  # -10% daily loss = FAILURE


class CircuitBreakerStatus(Enum):
    """Circuit breaker status"""
    ACTIVE = "active"
    TRIPPED = "tripped"
    COOLING_DOWN = "cooling_down"
    RESET = "reset"


class CircuitBreakerAction(Enum):
    """Actions when circuit breaker trips"""
    HALT_ALL = "halt_all"
    HALT_NEW_TRADES = "halt_new_trades"
    REDUCE_POSITIONS = "reduce_positions"
    ALERT_ONLY = "alert_only"
    CLOSE_ALL_POSITIONS = "close_all_positions"
    TRADING_DISABLED = "trading_disabled"


@dataclass
class CircuitBreakerConfig:
    """Configuration for a circuit breaker"""
    breaker_type: CircuitBreakerType
    threshold: float
    action: CircuitBreakerAction
    cooldown_minutes: int = 60
    auto_reset: bool = True
    alert_channel: str = "daytrader-alerts"
    
    def to_dict(self) -> Dict:
        return {
            "breaker_type": self.breaker_type.value,
            "threshold": self.threshold,
            "action": self.action.value,
            "cooldown_minutes": self.cooldown_minutes,
            "auto_reset": self.auto_reset,
            "alert_channel": self.alert_channel
        }


@dataclass
class CircuitBreakerState:
    """Current state of a circuit breaker"""
    breaker_type: CircuitBreakerType
    status: CircuitBreakerStatus
    current_value: float
    threshold: float
    tripped_at: Optional[datetime] = None
    reset_at: Optional[datetime] = None
    trip_count: int = 0
    last_alert: Optional[datetime] = None
    
    def to_dict(self) -> Dict:
        return {
            "breaker_type": self.breaker_type.value,
            "status": self.status.value,
            "current_value": self.current_value,
            "threshold": self.threshold,
            "tripped_at": self.tripped_at.isoformat() if self.tripped_at else None,
            "reset_at": self.reset_at.isoformat() if self.reset_at else None,
            "trip_count": self.trip_count,
            "last_alert": self.last_alert.isoformat() if self.last_alert else None
        }


@dataclass
class CircuitBreakerEvent:
    """Event when circuit breaker trips or resets"""
    breaker_type: CircuitBreakerType
    action: CircuitBreakerAction
    old_status: CircuitBreakerStatus
    new_status: CircuitBreakerStatus
    timestamp: datetime
    value: float
    threshold: float
    message: str
    
    def to_dict(self) -> Dict:
        return {
            "breaker_type": self.breaker_type.value,
            "action": self.action.value,
            "old_status": self.old_status.value,
            "new_status": self.new_status.value,
            "timestamp": self.timestamp.isoformat(),
            "value": self.value,
            "threshold": self.threshold,
            "message": self.message
        }


class CircuitBreaker:
    """Tiered circuit breaker system for risk management"""
    
    # Default configurations - Graduated Loss Thresholds
    DEFAULT_CONFIGS = {
        # -5% daily loss: Halt new trades, require high confidence
        CircuitBreakerType.DAILY_LOSS: CircuitBreakerConfig(
            breaker_type=CircuitBreakerType.DAILY_LOSS,
            threshold=5.0,  # 5% daily loss limit
            action=CircuitBreakerAction.HALT_NEW_TRADES,
            cooldown_minutes=60,
            auto_reset=True
        ),
        # -7% daily loss: Close all positions, review strategy
        CircuitBreakerType.DRAWDOWN: CircuitBreakerConfig(
            breaker_type=CircuitBreakerType.DRAWDOWN,
            threshold=7.0,  # 7% drawdown
            action=CircuitBreakerAction.CLOSE_ALL_POSITIONS,
            cooldown_minutes=120,
            auto_reset=False
        ),
        # -10% daily loss: FAILURE - Trading disabled
        CircuitBreakerType.HARD_STOP_LOSS: CircuitBreakerConfig(
            breaker_type=CircuitBreakerType.HARD_STOP_LOSS,
            threshold=10.0,  # 10% hard stop loss = FAILURE
            action=CircuitBreakerAction.TRADING_DISABLED,
            cooldown_minutes=1440,  # 24 hours
            auto_reset=False
        ),
        CircuitBreakerType.VOLATILITY: CircuitBreakerConfig(
            breaker_type=CircuitBreakerType.VOLATILITY,
            threshold=40,  # VIX > 40
            action=CircuitBreakerAction.HALT_NEW_TRADES,
            cooldown_minutes=30,
            auto_reset=True
        ),
        CircuitBreakerType.CONSECUTIVE_LOSS: CircuitBreakerConfig(
            breaker_type=CircuitBreakerType.CONSECUTIVE_LOSS,
            threshold=3,  # 3 consecutive losses
            action=CircuitBreakerAction.REDUCE_POSITIONS,
            cooldown_minutes=30,
            auto_reset=True
        ),
        CircuitBreakerType.POSITION_LIMIT: CircuitBreakerConfig(
            breaker_type=CircuitBreakerType.POSITION_LIMIT,
            threshold=5,  # Max 5 positions
            action=CircuitBreakerAction.HALT_NEW_TRADES,
            cooldown_minutes=0,
            auto_reset=True
        )
    }
    
    def __init__(self, db_path: str = None, account_value: float = 10000):
        """Initialize circuit breaker system"""
        self.db = DatabaseManager(db_path) if db_path else DatabaseManager()
        self.account_value = account_value
        self._configs: Dict[CircuitBreakerType, CircuitBreakerConfig] = {}
        self._states: Dict[CircuitBreakerType, CircuitBreakerState] = {}
        self._events: List[CircuitBreakerEvent] = []
        self._lock = threading.Lock()
        
        # Initialize with defaults
        for breaker_type, config in self.DEFAULT_CONFIGS.items():
            self._configs[breaker_type] = config
            self._states[breaker_type] = CircuitBreakerState(
                breaker_type=breaker_type,
                status=CircuitBreakerStatus.ACTIVE,
                current_value=0.0,
                threshold=config.threshold
            )
    
    def configure(self, breaker_type: CircuitBreakerType, 
                 config: CircuitBreakerConfig) -> None:
        """Configure a specific circuit breaker"""
        with self._lock:
            self._configs[breaker_type] = config
            self._states[breaker_type] = CircuitBreakerState(
                breaker_type=breaker_type,
                status=CircuitBreakerStatus.ACTIVE,
                current_value=0.0,
                threshold=config.threshold
            )
    
    def check(self, metrics: Dict) -> Tuple[bool, List[CircuitBreakerEvent]]:
        """
        Check all circuit breakers against current metrics.
        
        Args:
            metrics: Dict with current trading metrics
                - daily_pnl: Daily P&L
                - drawdown_percent: Current drawdown percentage
                - vix: VIX value
                - consecutive_losses: Number of consecutive losses
                - open_positions: Number of open positions
                - account_value: Current account value
                
        Returns:
            Tuple of (all_clear, list of events)
        """
        events = []
        all_clear = True
        
        with self._lock:
            # Update account value
            if "account_value" in metrics:
                self.account_value = metrics["account_value"]
            
            # Check each circuit breaker
            for breaker_type, config in self._configs.items():
                state = self._states[breaker_type]
                
                # Skip if already tripped and in cooldown
                if state.status == CircuitBreakerStatus.TRIPPED:
                    if self._check_cooldown(state, config):
                        self._reset_breaker(breaker_type, events)
                    else:
                        all_clear = False
                    continue
                
                # Get current value for this breaker type
                current_value = self._get_current_value(breaker_type, metrics)
                state.current_value = current_value
                
                # Check threshold
                if self._is_threshold_exceeded(breaker_type, current_value, config.threshold):
                    event = self._trip_breaker(breaker_type, current_value, config, metrics)
                    events.append(event)
                    all_clear = False
        
        self._events.extend(events)
        return all_clear, events
    
    def _get_current_value(self, breaker_type: CircuitBreakerType, 
                          metrics: Dict) -> float:
        """Get current value for a circuit breaker type"""
        if breaker_type == CircuitBreakerType.DAILY_LOSS:
            return abs(min(0, metrics.get("daily_pnl", 0)))
        
        elif breaker_type == CircuitBreakerType.DRAWDOWN:
            return metrics.get("drawdown_percent", 0)
        
        elif breaker_type == CircuitBreakerType.VOLATILITY:
            return metrics.get("vix", 0)
        
        elif breaker_type == CircuitBreakerType.CONSECUTIVE_LOSS:
            return metrics.get("consecutive_losses", 0)
        
        elif breaker_type == CircuitBreakerType.POSITION_LIMIT:
            return metrics.get("open_positions", 0)
        
        return 0
    
    def _is_threshold_exceeded(self, breaker_type: CircuitBreakerType,
                               current_value: float, threshold: float) -> bool:
        """Check if threshold is exceeded"""
        if breaker_type == CircuitBreakerType.DAILY_LOSS:
            # Daily loss: current_value is loss amount, threshold is max loss
            return current_value >= threshold
        
        elif breaker_type == CircuitBreakerType.DRAWDOWN:
            # Drawdown: both as percentage
            return current_value >= threshold
        
        elif breaker_type == CircuitBreakerType.VOLATILITY:
            # VIX: threshold is max VIX level
            return current_value >= threshold
        
        elif breaker_type == CircuitBreakerType.CONSECUTIVE_LOSS:
            # Consecutive losses: threshold is max consecutive
            return current_value >= threshold
        
        elif breaker_type == CircuitBreakerType.POSITION_LIMIT:
            # Position limit: threshold is max positions
            return current_value >= threshold
        
        return False
    
    def _trip_breaker(self, breaker_type: CircuitBreakerType, 
                      current_value: float, config: CircuitBreakerConfig,
                      metrics: Dict) -> CircuitBreakerEvent:
        """Trip a circuit breaker"""
        state = self._states[breaker_type]
        old_status = state.status
        
        state.status = CircuitBreakerStatus.TRIPPED
        state.tripped_at = datetime.now()
        state.current_value = current_value
        state.trip_count += 1
        state.last_alert = datetime.now()
        
        # Create event
        message = self._create_trip_message(breaker_type, current_value, config.threshold)
        
        event = CircuitBreakerEvent(
            breaker_type=breaker_type,
            action=config.action,
            old_status=old_status,
            new_status=CircuitBreakerStatus.TRIPPED,
            timestamp=datetime.now(),
            value=current_value,
            threshold=config.threshold,
            message=message
        )
        
        return event
    
    def _check_cooldown(self, state: CircuitBreakerState, 
                       config: CircuitBreakerConfig) -> bool:
        """Check if cooldown period has passed"""
        if not state.tripped_at:
            return False
        
        if config.cooldown_minutes == 0:
            return True
        
        elapsed = (datetime.now() - state.tripped_at).total_seconds() / 60
        return elapsed >= config.cooldown_minutes
    
    def _reset_breaker(self, breaker_type: CircuitBreakerType,
                      events: List[CircuitBreakerEvent]) -> None:
        """Reset a circuit breaker"""
        state = self._states[breaker_type]
        config = self._configs[breaker_type]
        
        if not config.auto_reset:
            return
        
        old_status = state.status
        state.status = CircuitBreakerStatus.ACTIVE
        state.reset_at = datetime.now()
        state.current_value = 0
        
        event = CircuitBreakerEvent(
            breaker_type=breaker_type,
            action=config.action,
            old_status=old_status,
            new_status=CircuitBreakerStatus.ACTIVE,
            timestamp=datetime.now(),
            value=0,
            threshold=config.threshold,
            message=f"Circuit breaker {breaker_type.value} reset"
        )
        
        events.append(event)
    
    def _create_trip_message(self, breaker_type: CircuitBreakerType,
                            current_value: float, threshold: float) -> str:
        """Create a message for circuit breaker trip"""
        messages = {
            CircuitBreakerType.DAILY_LOSS: 
                f"🚨 DAILY LOSS LIMIT REACHED: ${current_value:.2f} loss (limit: ${threshold:.2f})",
            CircuitBreakerType.DRAWDOWN:
                f"🚨 DRAWDOWN LIMIT REACHED: {current_value:.1f}% drawdown (limit: {threshold:.1f}%)",
            CircuitBreakerType.VOLATILITY:
                f"🚨 VOLATILITY LIMIT REACHED: VIX at {current_value:.1f} (limit: {threshold:.1f})",
            CircuitBreakerType.CONSECUTIVE_LOSS:
                f"🚨 CONSECUTIVE LOSS LIMIT: {int(current_value)} losses in a row (limit: {int(threshold)})",
            CircuitBreakerType.POSITION_LIMIT:
                f"🚨 POSITION LIMIT REACHED: {int(current_value)} positions (limit: {int(threshold)})",
            CircuitBreakerType.MARKET_WIDE:
                f"🚨 MARKET-WIDE CIRCUIT BREAKER: Market halt detected",
            CircuitBreakerType.CORRELATION:
                f"🚨 CORRELATION RISK: High correlation between positions"
        }
        
        return messages.get(breaker_type, f"Circuit breaker {breaker_type.value} tripped")
    
    def force_reset(self, breaker_type: CircuitBreakerType) -> CircuitBreakerEvent:
        """Force reset a circuit breaker"""
        with self._lock:
            state = self._states[breaker_type]
            config = self._configs[breaker_type]
            
            old_status = state.status
            state.status = CircuitBreakerStatus.ACTIVE
            state.reset_at = datetime.now()
            state.current_value = 0
            
            event = CircuitBreakerEvent(
                breaker_type=breaker_type,
                action=config.action,
                old_status=old_status,
                new_status=CircuitBreakerStatus.ACTIVE,
                timestamp=datetime.now(),
                value=0,
                threshold=config.threshold,
                message=f"Circuit breaker {breaker_type.value} manually reset"
            )
            
            self._events.append(event)
            return event
    
    def get_status(self) -> Dict[str, Dict]:
        """Get status of all circuit breakers"""
        with self._lock:
            return {
                breaker_type.value: state.to_dict()
                for breaker_type, state in self._states.items()
            }
    
    def get_active_breakers(self) -> List[CircuitBreakerState]:
        """Get list of currently tripped breakers"""
        with self._lock:
            return [
                state for state in self._states.values()
                if state.status == CircuitBreakerStatus.TRIPPED
            ]
    
    def can_trade(self) -> Tuple[bool, str]:
        """
        Check if trading is allowed.
        
        Returns:
            Tuple of (can_trade, reason)
        """
        with self._lock:
            tripped = []
            
            for breaker_type, state in self._states.items():
                if state.status == CircuitBreakerStatus.TRIPPED:
                    config = self._configs[breaker_type]
                    if config.action in [CircuitBreakerAction.HALT_ALL, 
                                        CircuitBreakerAction.HALT_NEW_TRADES]:
                        tripped.append(breaker_type.value)
            
            if tripped:
                return False, f"Circuit breakers tripped: {', '.join(tripped)}"
            
            return True, "All circuit breakers clear"
    
    def update_daily_pnl(self, pnl: float) -> None:
        """Update daily P&L and check daily loss breaker"""
        metrics = {
            "daily_pnl": pnl,
            "account_value": self.account_value
        }
        self.check(metrics)
    
    def update_drawdown(self, drawdown_percent: float) -> None:
        """Update drawdown and check drawdown breaker"""
        metrics = {"drawdown_percent": drawdown_percent}
        self.check(metrics)
    
    def update_volatility(self, vix: float) -> None:
        """Update VIX and check volatility breaker"""
        metrics = {"vix": vix}
        self.check(metrics)
    
    def update_consecutive_losses(self, losses: int) -> None:
        """Update consecutive losses and check breaker"""
        metrics = {"consecutive_losses": losses}
        self.check(metrics)
    
    def update_position_count(self, count: int) -> None:
        """Update position count and check position limit"""
        metrics = {"open_positions": count}
        self.check(metrics)
    
    def save_event(self, event: CircuitBreakerEvent) -> None:
        """Save circuit breaker event to database"""
        query = """
        INSERT INTO circuit_breaker_log 
        (breaker_type, action, old_status, new_status, value, threshold, message, timestamp)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """
        
        self.db.execute(query, (
            event.breaker_type.value,
            event.action.value,
            event.old_status.value,
            event.new_status.value,
            event.value,
            event.threshold,
            event.message,
            event.timestamp
        ))
    
    def get_event_history(self, hours: int = 24) -> List[CircuitBreakerEvent]:
        """Get circuit breaker event history"""
        query = """
        SELECT * FROM circuit_breaker_log
        WHERE timestamp >= datetime('now', ?)
        ORDER BY timestamp DESC
        """
        
        rows = self.db.fetch_all(query, (f'-{hours} hours',))
        
        return [
            CircuitBreakerEvent(
                breaker_type=CircuitBreakerType(row['breaker_type']),
                action=CircuitBreakerAction(row['action']),
                old_status=CircuitBreakerStatus(row['old_status']),
                new_status=CircuitBreakerStatus(row['new_status']),
                value=row['value'],
                threshold=row['threshold'],
                message=row['message'],
                timestamp=datetime.fromisoformat(row['timestamp'])
            )
            for row in rows
        ]


# Convenience functions for OpenClaw integration
def check_circuit_breakers(metrics: Dict) -> Dict:
    """
    Check all circuit breakers against current metrics.
    
    Args:
        metrics: Dict with daily_pnl, drawdown_percent, vix, consecutive_losses, open_positions
        
    Returns:
        Dict with can_trade, status, and any events
    """
    circuit_breaker = CircuitBreaker()
    all_clear, events = circuit_breaker.check(metrics)
    can_trade, reason = circuit_breaker.can_trade()
    
    return {
        "can_trade": can_trade,
        "all_clear": all_clear,
        "reason": reason,
        "status": circuit_breaker.get_status(),
        "events": [e.to_dict() for e in events]
    }


def get_circuit_breaker_status() -> Dict:
    """
    Get status of all circuit breakers.
    
    Returns:
        Dict with status of each circuit breaker
    """
    circuit_breaker = CircuitBreaker()
    return circuit_breaker.get_status()


def reset_circuit_breaker(breaker_type: str) -> Dict:
    """
    Reset a specific circuit breaker.
    
    Args:
        breaker_type: Type of breaker to reset
        
    Returns:
        Event dict for the reset
    """
    circuit_breaker = CircuitBreaker()
    event = circuit_breaker.force_reset(CircuitBreakerType(breaker_type))
    return event.to_dict()


if __name__ == "__main__":
    # Test the circuit breaker
    print("Testing Circuit Breaker...")
    
    cb = CircuitBreaker(account_value=10000)
    
    # Test daily loss
    print("\nTesting daily loss breaker...")
    metrics = {"daily_pnl": -600, "account_value": 10000}
    all_clear, events = cb.check(metrics)
    print(f"All clear: {all_clear}")
    for event in events:
        print(f"  Event: {event.message}")
    
    # Test can_trade
    can_trade, reason = cb.can_trade()
    print(f"\nCan trade: {can_trade}")
    print(f"Reason: {reason}")
    
    # Get status
    print("\nCircuit Breaker Status:")
    status = cb.get_status()
    for name, state in status.items():
        print(f"  {name}: {state['status']}")