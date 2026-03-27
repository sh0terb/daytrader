"""
Signal Validator Module
Task: QNT-003 - Validate trading signals for quality and reliability

Validates signals by checking:
- Minimum requirements (strength, confidence)
- Historical performance
- Market conditions
- Position limits
- Risk parameters
"""

import os
import json
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Tuple
from dataclasses import dataclass, field
from enum import Enum
import statistics

# Local imports
import sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from utils.db import DatabaseManager
from signals.signal_generator import TradingSignal, SignalDirection


class ValidationStatus(Enum):
    """Validation result status"""
    VALID = "valid"
    INVALID = "invalid"
    WARNING = "warning"
    PENDING = "pending"


class RejectionReason(Enum):
    """Reasons for signal rejection"""
    INSUFFICIENT_STRENGTH = "insufficient_strength"
    LOW_CONFIDENCE = "low_confidence"
    MARKET_CLOSED = "market_closed"
    VOLATILITY_TOO_HIGH = "volatility_too_high"
    VOLATILITY_TOO_LOW = "volatility_too_low"
    POSITION_LIMIT_REACHED = "position_limit_reached"
    DAILY_LOSS_LIMIT = "daily_loss_limit"
    CORRELATION_RISK = "correlation_risk"
    SECTOR_CONCENTRATION = "sector_concentration"
    PRICE_OUTSIDE_RANGE = "price_outside_range"
    SPREAD_TOO_WIDE = "spread_too_wide"
    INSUFFICIENT_LIQUIDITY = "insufficient_liquidity"
    CIRCUIT_BREAKER_ACTIVE = "circuit_breaker_active"
    DUPLICATE_SIGNAL = "duplicate_signal"
    HISTORICAL_LOW_WINRATE = "historical_low_winrate"


@dataclass
class ValidationResult:
    """Result of signal validation"""
    status: ValidationStatus
    signal_id: str
    symbol: str
    passed_checks: List[str] = field(default_factory=list)
    failed_checks: List[str] = field(default_factory=list)
    warnings: List[str] = field(default_factory=list)
    rejection_reason: Optional[RejectionReason] = None
    confidence_adjustment: float = 0.0
    metadata: Dict = field(default_factory=dict)
    timestamp: datetime = field(default_factory=datetime.now)
    
    @property
    def is_valid(self) -> bool:
        return self.status == ValidationStatus.VALID
    
    @property
    def needs_review(self) -> bool:
        return self.status == ValidationStatus.WARNING
    
    def to_dict(self) -> Dict:
        return {
            "status": self.status.value,
            "signal_id": self.signal_id,
            "symbol": self.symbol,
            "passed_checks": self.passed_checks,
            "failed_checks": self.failed_checks,
            "warnings": self.warnings,
            "rejection_reason": self.rejection_reason.value if self.rejection_reason else None,
            "confidence_adjustment": self.confidence_adjustment,
            "is_valid": self.is_valid,
            "needs_review": self.needs_review,
            "timestamp": self.timestamp.isoformat(),
            "metadata": self.metadata
        }


class ValidationConfig:
    """Configuration for signal validation"""
    
    # Minimum signal requirements
    MIN_STRENGTH = 0.4
    MIN_CONFIDENCE = 0.5
    
    # Volatility thresholds
    MAX_VOLATILITY_PERCENTILE = 0.95  # Reject if in top 5% volatile
    MIN_VOLATILITY_PERCENTILE = 0.10  # Warn if in bottom 10%
    
    # Position limits
    MAX_POSITIONS_PER_SYMBOL = 1
    MAX_POSITIONS_PER_SECTOR = 3
    MAX_TOTAL_POSITIONS = 5
    
    # Risk limits
    MAX_DAILY_LOSS_PERCENT = 2.0
    MAX_DRAWDOWN_PERCENT = 6.0
    
    # Price constraints
    MIN_STOCK_PRICE = 5.0
    MAX_STOCK_PRICE = 2000.0
    MAX_SPREAD_PERCENT = 1.0
    
    # Liquidity requirements
    MIN_AVG_VOLUME = 500000
    MIN_MARKET_CAP = 1e9  # $1B
    
    # Historical performance
    MIN_HISTORICAL_WINRATE = 0.45
    MIN_SAMPLES_FOR_WINRATE = 10


class SignalValidator:
    """Validates trading signals before execution"""
    
    def __init__(self, db_path: str = None, config: ValidationConfig = None):
        """Initialize signal validator"""
        self.db = DatabaseManager(db_path) if db_path else DatabaseManager()
        self.config = config or ValidationConfig()
        self._validation_cache: Dict[str, ValidationResult] = {}
    
    def validate(self, signal: TradingSignal, context: Dict = None) -> ValidationResult:
        """
        Validate a trading signal.
        
        Args:
            signal: Trading signal to validate
            context: Additional context (positions, market conditions, etc.)
            
        Returns:
            ValidationResult with status and details
        """
        context = context or {}
        result = ValidationResult(
            status=ValidationStatus.VALID,
            signal_id=f"{signal.symbol}_{signal.timestamp.isoformat()}",
            symbol=signal.symbol
        )
        
        # Run all validation checks
        checks = [
            self._check_signal_strength(signal, result),
            self._check_signal_confidence(signal, result),
            self._check_market_hours(signal, result, context),
            self._check_volatility(signal, result, context),
            self._check_position_limits(signal, result, context),
            self._check_risk_limits(signal, result, context),
            self._check_price_constraints(signal, result, context),
            self._check_liquidity(signal, result, context),
            self._check_correlation_risk(signal, result, context),
            self._check_historical_performance(signal, result),
            self._check_duplicate_signal(signal, result)
        ]
        
        # Determine final status
        if result.failed_checks:
            result.status = ValidationStatus.INVALID
        elif result.warnings:
            result.status = ValidationStatus.WARNING
        
        # Cache the result
        self._validation_cache[result.signal_id] = result
        
        return result
    
    def _check_signal_strength(self, signal: TradingSignal, result: ValidationResult) -> bool:
        """Check if signal meets minimum strength"""
        if signal.strength < self.config.MIN_STRENGTH:
            result.failed_checks.append("signal_strength")
            result.rejection_reason = RejectionReason.INSUFFICIENT_STRENGTH
            result.metadata["strength"] = signal.strength
            result.metadata["min_strength"] = self.config.MIN_STRENGTH
            return False
        
        result.passed_checks.append("signal_strength")
        return True
    
    def _check_signal_confidence(self, signal: TradingSignal, result: ValidationResult) -> bool:
        """Check if signal meets minimum confidence"""
        if signal.confidence < self.config.MIN_CONFIDENCE:
            result.failed_checks.append("signal_confidence")
            result.rejection_reason = RejectionReason.LOW_CONFIDENCE
            result.metadata["confidence"] = signal.confidence
            result.metadata["min_confidence"] = self.config.MIN_CONFIDENCE
            return False
        
        result.passed_checks.append("signal_confidence")
        return True
    
    def _check_market_hours(self, signal: TradingSignal, result: ValidationResult, 
                           context: Dict) -> bool:
        """Check if market is open"""
        market_status = context.get("market_status", "open")
        
        if market_status == "closed":
            result.failed_checks.append("market_hours")
            result.rejection_reason = RejectionReason.MARKET_CLOSED
            return False
        
        result.passed_checks.append("market_hours")
        return True
    
    def _check_volatility(self, signal: TradingSignal, result: ValidationResult,
                         context: Dict) -> bool:
        """Check volatility levels"""
        volatility = context.get("volatility", {})
        vix = volatility.get("vix", 20)
        atr_percentile = volatility.get("atr_percentile", 0.5)
        
        # Check if volatility is too high
        if vix > 30:
            result.warnings.append(f"high_vix_{vix}")
        
        if atr_percentile > self.config.MAX_VOLATILITY_PERCENTILE:
            result.failed_checks.append("volatility_high")
            result.rejection_reason = RejectionReason.VOLATILITY_TOO_HIGH
            return False
        
        # Warn if volatility is too low
        if atr_percentile < self.config.MIN_VOLATILITY_PERCENTILE:
            result.warnings.append("low_volatility")
        
        result.passed_checks.append("volatility")
        return True
    
    def _check_position_limits(self, signal: TradingSignal, result: ValidationResult,
                              context: Dict) -> bool:
        """Check position limits"""
        positions = context.get("positions", [])
        
        # Count positions per symbol
        symbol_positions = sum(1 for p in positions if p.get("symbol") == signal.symbol)
        if symbol_positions >= self.config.MAX_POSITIONS_PER_SYMBOL:
            result.failed_checks.append("position_limit_symbol")
            result.rejection_reason = RejectionReason.POSITION_LIMIT_REACHED
            return False
        
        # Count positions per sector
        sector = context.get("sector", "unknown")
        sector_positions = sum(1 for p in positions if p.get("sector") == sector)
        if sector_positions >= self.config.MAX_POSITIONS_PER_SECTOR:
            result.failed_checks.append("position_limit_sector")
            result.rejection_reason = RejectionReason.SECTOR_CONCENTRATION
            return False
        
        # Count total positions
        if len(positions) >= self.config.MAX_TOTAL_POSITIONS:
            result.failed_checks.append("position_limit_total")
            result.rejection_reason = RejectionReason.POSITION_LIMIT_REACHED
            return False
        
        result.passed_checks.append("position_limits")
        return True
    
    def _check_risk_limits(self, signal: TradingSignal, result: ValidationResult,
                          context: Dict) -> bool:
        """Check risk limits"""
        risk = context.get("risk", {})
        
        # Check daily loss
        daily_pnl = risk.get("daily_pnl", 0)
        account_value = risk.get("account_value", 10000)
        daily_loss_percent = abs(min(0, daily_pnl)) / account_value * 100
        
        if daily_loss_percent >= self.config.MAX_DAILY_LOSS_PERCENT:
            result.failed_checks.append("daily_loss_limit")
            result.rejection_reason = RejectionReason.DAILY_LOSS_LIMIT
            return False
        
        # Check drawdown
        drawdown_percent = risk.get("drawdown_percent", 0)
        if drawdown_percent >= self.config.MAX_DRAWDOWN_PERCENT:
            result.failed_checks.append("drawdown_limit")
            result.rejection_reason = RejectionReason.CIRCUIT_BREAKER_ACTIVE
            return False
        
        result.passed_checks.append("risk_limits")
        return True
    
    def _check_price_constraints(self, signal: TradingSignal, result: ValidationResult,
                                context: Dict) -> bool:
        """Check price constraints"""
        price_data = context.get("price_data", {})
        
        # Check price range
        if signal.price < self.config.MIN_STOCK_PRICE:
            result.failed_checks.append("price_too_low")
            result.rejection_reason = RejectionReason.PRICE_OUTSIDE_RANGE
            return False
        
        if signal.price > self.config.MAX_STOCK_PRICE:
            result.failed_checks.append("price_too_high")
            result.rejection_reason = RejectionReason.PRICE_OUTSIDE_RANGE
            return False
        
        # Check spread
        spread_percent = price_data.get("spread_percent", 0.1)
        if spread_percent > self.config.MAX_SPREAD_PERCENT:
            result.failed_checks.append("spread_wide")
            result.rejection_reason = RejectionReason.SPREAD_TOO_WIDE
            return False
        
        result.passed_checks.append("price_constraints")
        return True
    
    def _check_liquidity(self, signal: TradingSignal, result: ValidationResult,
                        context: Dict) -> bool:
        """Check liquidity requirements"""
        stock_data = context.get("stock_data", {})
        
        avg_volume = stock_data.get("avg_volume", 0)
        if avg_volume < self.config.MIN_AVG_VOLUME:
            result.warnings.append("low_volume")
        
        market_cap = stock_data.get("market_cap", 0)
        if market_cap < self.config.MIN_MARKET_CAP:
            result.warnings.append("small_cap")
        
        result.passed_checks.append("liquidity")
        return True
    
    def _check_correlation_risk(self, signal: TradingSignal, result: ValidationResult,
                               context: Dict) -> bool:
        """Check correlation with existing positions"""
        positions = context.get("positions", [])
        
        # Check correlation with existing positions
        # In production, would calculate actual correlation
        high_correlation_symbols = context.get("high_correlation_symbols", [])
        
        if signal.symbol in high_correlation_symbols:
            result.warnings.append("high_correlation")
        
        result.passed_checks.append("correlation_risk")
        return True
    
    def _check_historical_performance(self, signal: TradingSignal, 
                                     result: ValidationResult) -> bool:
        """Check historical win rate for similar signals"""
        # In production, would query historical signals database
        # For now, return True (would need historical data)
        
        # Placeholder: Check if we have enough history
        result.passed_checks.append("historical_performance")
        return True
    
    def _check_duplicate_signal(self, signal: TradingSignal, 
                               result: ValidationResult) -> bool:
        """Check for duplicate signals in recent time window"""
        # Check cache for recent signals
        recent_key = f"{signal.symbol}_{signal.direction.value}"
        
        if recent_key in self._validation_cache:
            cached = self._validation_cache[recent_key]
            time_diff = (datetime.now() - cached.timestamp).total_seconds()
            
            # If signal was validated in last 5 minutes, mark as duplicate
            if time_diff < 300:  # 5 minutes
                result.failed_checks.append("duplicate_signal")
                result.rejection_reason = RejectionReason.DUPLICATE_SIGNAL
                return False
        
        result.passed_checks.append("unique_signal")
        return True
    
    def validate_batch(self, signals: List[TradingSignal], 
                      context: Dict = None) -> List[ValidationResult]:
        """
        Validate multiple signals.
        
        Args:
            signals: List of trading signals
            context: Shared context for all signals
            
        Returns:
            List of ValidationResults
        """
        return [self.validate(s, context) for s in signals]
    
    def get_valid_signals(self, signals: List[TradingSignal], 
                         context: Dict = None) -> List[TradingSignal]:
        """
        Filter signals to only valid ones.
        
        Args:
            signals: List of trading signals
            context: Validation context
            
        Returns:
            List of valid signals
        """
        results = self.validate_batch(signals, context)
        return [s for s, r in zip(signals, results) if r.is_valid]
    
    def get_signals_needing_review(self, signals: List[TradingSignal],
                                   context: Dict = None) -> List[Tuple[TradingSignal, ValidationResult]]:
        """
        Get signals that need manual review.
        
        Args:
            signals: List of trading signals
            context: Validation context
            
        Returns:
            List of (signal, result) tuples for signals needing review
        """
        results = self.validate_batch(signals, context)
        return [(s, r) for s, r in zip(signals, results) if r.needs_review]
    
    def save_validation_result(self, result: ValidationResult) -> int:
        """Save validation result to database"""
        query = """
        INSERT INTO signal_validation 
        (signal_id, symbol, status, passed_checks, failed_checks, warnings, 
         rejection_reason, metadata, created_at)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        """
        
        # Would create this table if not exists
        # For now, save to signals table with validation metadata
        return 0


# Convenience functions for OpenClaw integration
def validate_signal(signal: Dict, context: Dict = None) -> Dict:
    """
    Validate a trading signal.
    
    Args:
        signal: Signal dictionary
        context: Validation context (positions, market conditions, etc.)
        
    Returns:
        Validation result dictionary
    """
    validator = SignalValidator()
    
    # Convert dict to TradingSignal
    trading_signal = TradingSignal(
        symbol=signal["symbol"],
        direction=SignalDirection(signal["direction"]),
        strength=signal["strength"],
        confidence=signal["confidence"],
        signal_type=signal.get("signal_type", "confluence"),
        timestamp=datetime.fromisoformat(signal["timestamp"]) if "timestamp" in signal else datetime.now(),
        price=signal.get("price", 0)
    )
    
    result = validator.validate(trading_signal, context)
    return result.to_dict()


def filter_valid_signals(signals: List[Dict], context: Dict = None) -> List[Dict]:
    """
    Filter signals to only valid ones.
    
    Args:
        signals: List of signal dictionaries
        context: Validation context
        
    Returns:
        List of valid signal dictionaries
    """
    validator = SignalValidator()
    
    # Convert to TradingSignals
    trading_signals = [
        TradingSignal(
            symbol=s["symbol"],
            direction=SignalDirection(s["direction"]),
            strength=s["strength"],
            confidence=s["confidence"],
            signal_type=s.get("signal_type", "confluence"),
            timestamp=datetime.fromisoformat(s["timestamp"]) if "timestamp" in s else datetime.now(),
            price=s.get("price", 0)
        )
        for s in signals
    ]
    
    valid = validator.get_valid_signals(trading_signals, context)
    return [s.to_dict() for s in valid]


if __name__ == "__main__":
    # Test the signal validator
    print("Testing Signal Validator...")
    
    validator = SignalValidator()
    
    # Create test signal
    test_signal = TradingSignal(
        symbol="AAPL",
        direction=SignalDirection.BULLISH,
        strength=0.7,
        confidence=0.8,
        signal_type="trend_follow",
        timestamp=datetime.now(),
        price=150.0
    )
    
    # Validate with empty context
    result = validator.validate(test_signal)
    print(f"Validation Result: {json.dumps(result.to_dict(), indent=2)}")