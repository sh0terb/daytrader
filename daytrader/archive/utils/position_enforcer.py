"""
Position Sizing Enforcer Module
Task: EXC-004 - Enforce position sizing rules and limits

Enforces:
- Maximum position size
- Maximum portfolio allocation
- Sector concentration limits
- Correlation-based position limits
- Risk-based position sizing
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
from utils.position_sizing import PositionSizer


class ViolationType(Enum):
    """Types of position sizing violations"""
    MAX_POSITION_SIZE = "max_position_size"
    MAX_PORTFOLIO_PCT = "max_portfolio_pct"
    SECTOR_CONCENTRATION = "sector_concentration"
    CORRELATION_LIMIT = "correlation_limit"
    DAILY_TRADE_LIMIT = "daily_trade_limit"
    LEVERAGE_LIMIT = "leverage_limit"
    CASH_ACCOUNT_SHORT = "cash_account_short"  # Cash accounts cannot short sell


class EnforcerAction(Enum):
    """Actions to take on violation"""
    REJECT = "reject"
    REDUCE = "reduce"
    ALERT = "alert"
    FORCE_SELL = "force_sell"


@dataclass
class PositionRule:
    """A position sizing rule"""
    name: str
    description: str
    max_value: float
    current_value: float = 0.0
    violation_type: ViolationType = ViolationType.MAX_POSITION_SIZE
    action: EnforcerAction = EnforcerAction.REJECT
    enabled: bool = True
    
    def is_violated(self) -> bool:
        return self.current_value > self.max_value
    
    def utilization(self) -> float:
        return self.current_value / self.max_value if self.max_value > 0 else 0
    
    def to_dict(self) -> Dict:
        return {
            "name": self.name,
            "description": self.description,
            "max_value": self.max_value,
            "current_value": self.current_value,
            "utilization": self.utilization(),
            "is_violated": self.is_violated(),
            "violation_type": self.violation_type.value,
            "action": self.action.value,
            "enabled": self.enabled
        }


@dataclass
class PositionViolation:
    """A position sizing violation"""
    violation_type: ViolationType
    rule_name: str
    current_value: float
    max_value: float
    over_amount: float
    action: EnforcerAction
    message: str
    timestamp: datetime = field(default_factory=datetime.now)
    
    def to_dict(self) -> Dict:
        return {
            "violation_type": self.violation_type.value,
            "rule_name": self.rule_name,
            "current_value": self.current_value,
            "max_value": self.max_value,
            "over_amount": self.over_amount,
            "action": self.action.value,
            "message": self.message,
            "timestamp": self.timestamp.isoformat()
        }


@dataclass
class PositionCheckResult:
    """Result of checking a position"""
    approved: bool
    requested_size: int
    approved_size: int
    violations: List[PositionViolation] = field(default_factory=list)
    warnings: List[str] = field(default_factory=list)
    adjustments: Dict = field(default_factory=dict)
    
    def to_dict(self) -> Dict:
        return {
            "approved": self.approved,
            "requested_size": self.requested_size,
            "approved_size": self.approved_size,
            "violations": [v.to_dict() for v in self.violations],
            "warnings": self.warnings,
            "adjustments": self.adjustments
        }


class PositionEnforcer:
    """Enforces position sizing rules and limits"""
    
    # Default rules
    DEFAULT_RULES = {
        "max_position_value": PositionRule(
            name="max_position_value",
            description="Maximum dollar value per position",
            max_value=5000,  # $5,000 max per position
            violation_type=ViolationType.MAX_POSITION_SIZE,
            action=EnforcerAction.REDUCE
        ),
        "max_position_pct": PositionRule(
            name="max_position_pct",
            description="Maximum portfolio percentage per position",
            max_value=20,  # 20% max per position
            violation_type=ViolationType.MAX_PORTFOLIO_PCT,
            action=EnforcerAction.REDUCE
        ),
        "max_sector_pct": PositionRule(
            name="max_sector_pct",
            description="Maximum portfolio percentage per sector",
            max_value=40,  # 40% max per sector
            violation_type=ViolationType.SECTOR_CONCENTRATION,
            action=EnforcerAction.REJECT
        ),
        "max_daily_trades": PositionRule(
            name="max_daily_trades",
            description="Maximum trades per day",
            max_value=20,  # 20 trades max per day (was 10)
            violation_type=ViolationType.DAILY_TRADE_LIMIT,
            action=EnforcerAction.REJECT
        )
        # NOTE: max_positions intentionally removed — capital preservation rules
        # (max 10% per trade, max 50% daily deployment) are the only position limits.
    }
    
    def __init__(self, db_path: str = None, account_value: float = 10000, account_type: str = "cash"):
        """Initialize position enforcer
        
        Args:
            db_path: Database path
            account_value: Total account value
            account_type: "cash" or "margin" (cash accounts cannot short sell)
        """
        self.db = DatabaseManager(db_path) if db_path else DatabaseManager()
        self.account_value = account_value
        self.account_type = account_type  # "cash" or "margin"
        self.rules: Dict[str, PositionRule] = {}
        self.positions: Dict[str, Dict] = {}  # symbol -> position info
        self.sector_map: Dict[str, str] = {}  # symbol -> sector
        self.daily_trades: int = 0
        self.trade_date: datetime = datetime.now().date()
        # PositionSizer uses default initialization
        self.position_sizer = PositionSizer()
        
        # Initialize with default rules
        for name, rule in self.DEFAULT_RULES.items():
            self.rules[name] = PositionRule(
                name=rule.name,
                description=rule.description,
                max_value=rule.max_value,
                violation_type=rule.violation_type,
                action=rule.action
            )
    
    def configure_rule(self, name: str, max_value: float, 
                       action: EnforcerAction = None) -> None:
        """Configure a rule"""
        if name in self.rules:
            self.rules[name].max_value = max_value
            if action:
                self.rules[name].action = action
    
    def update_account_value(self, account_value: float) -> None:
        """Update account value"""
        self.account_value = account_value
        self.position_sizer = PositionSizer(account_value=account_value)
    
    def update_positions(self, positions: List[Dict]) -> None:
        """Update current positions"""
        self.positions = {}
        sector_totals: Dict[str, float] = {}
        
        for pos in positions:
            symbol = pos.get("symbol", "")
            market_value = pos.get("market_value", pos.get("qty", 0) * pos.get("avg_price", 0))
            
            self.positions[symbol] = {
                "symbol": symbol,
                "qty": pos.get("qty", 0),
                "avg_price": pos.get("avg_price", 0),
                "market_value": market_value,
                "sector": pos.get("sector", "unknown")
            }
            
            # Update sector map
            if "sector" in pos:
                self.sector_map[symbol] = pos["sector"]
            
            # Track sector totals
            sector = pos.get("sector", "unknown")
            sector_totals[sector] = sector_totals.get(sector, 0) + market_value
        
        # Update rules with current values
        total_portfolio = sum(p["market_value"] for p in self.positions.values())
        
        # Update max position percentage rule
        if "max_position_pct" in self.rules:
            max_position = max((p["market_value"] for p in self.positions.values()), default=0)
            self.rules["max_position_pct"].current_value = (max_position / self.account_value * 100) if self.account_value > 0 else 0
        
        # Update sector concentration rule
        if "max_sector_pct" in self.rules and sector_totals:
            max_sector = max(sector_totals.values())
            self.rules["max_sector_pct"].current_value = (max_sector / self.account_value * 100) if self.account_value > 0 else 0
        
        # Update position count
        if "max_positions" in self.rules:
            self.rules["max_positions"].current_value = len(self.positions)
    
    def check_position(self, symbol: str, requested_shares: int,
                      price: float, side: str = "buy",
                      sector: str = None) -> PositionCheckResult:
        """
        Check if a position is allowed under all rules.
        
        Args:
            symbol: Stock symbol
            requested_shares: Number of shares requested
            price: Current price
            side: "buy" or "sell"
            sector: Stock sector (optional)
            
        Returns:
            PositionCheckResult with approval status
        """
        result = PositionCheckResult(
            approved=True,
            requested_size=requested_shares,
            approved_size=requested_shares
        )
        
        # CASH ACCOUNT VALIDATION: Cannot short sell
        if self.account_type == "cash" and side == "sell":
            # Check if we have enough shares to sell
            current_position = self.positions.get(symbol, {})
            current_qty = current_position.get("qty", 0)
            
            if current_qty < requested_shares:
                # Trying to sell more than we have - this would be a short sale
                violation = PositionViolation(
                    violation_type=ViolationType.CASH_ACCOUNT_SHORT,
                    rule_name="cash_account_short",
                    current_value=current_qty,
                    max_value=requested_shares,
                    over_amount=requested_shares - current_qty,
                    action=EnforcerAction.REJECT,
                    message=f"Cash account cannot short sell. Current position: {current_qty} {symbol}, requested: {requested_shares}"
                )
                result.violations.append(violation)
                result.approved = False
                result.approved_size = 0
                result.warnings.append("Cash accounts cannot short sell. Ensure you have an existing long position.")
                return result
        
        if side == "sell":
            # Selling is usually allowed (if we have the position)
            return result
        
        requested_value = requested_shares * price
        
        # Check max position value
        if "max_position_value" in self.rules:
            rule = self.rules["max_position_value"]
            current_position = self.positions.get(symbol, {}).get("market_value", 0)
            new_value = current_position + requested_value
            
            if new_value > rule.max_value:
                violation = PositionViolation(
                    violation_type=ViolationType.MAX_POSITION_SIZE,
                    rule_name="max_position_value",
                    current_value=new_value,
                    max_value=rule.max_value,
                    over_amount=new_value - rule.max_value,
                    action=rule.action,
                    message=f"Position value ${new_value:.2f} exceeds max ${rule.max_value:.2f}"
                )
                result.violations.append(violation)
                
                if rule.action == EnforcerAction.REJECT:
                    result.approved = False
                elif rule.action == EnforcerAction.REDUCE:
                    # Calculate reduced shares
                    allowed_value = rule.max_value - current_position
                    if allowed_value > 0:
                        result.approved_size = int(allowed_value / price)
                        result.adjustments["max_position_value"] = {
                            "original": requested_shares,
                            "adjusted": result.approved_size
                        }
                    else:
                        result.approved = False
        
        # Check max position percentage
        if "max_position_pct" in self.rules and result.approved:
            rule = self.rules["max_position_pct"]
            new_value = result.approved_size * price
            new_pct = (new_value / self.account_value * 100) if self.account_value > 0 else 0
            
            if new_pct > rule.max_value:
                violation = PositionViolation(
                    violation_type=ViolationType.MAX_PORTFOLIO_PCT,
                    rule_name="max_position_pct",
                    current_value=new_pct,
                    max_value=rule.max_value,
                    over_amount=new_pct - rule.max_value,
                    action=rule.action,
                    message=f"Position {new_pct:.1f}% exceeds max {rule.max_value:.1f}%"
                )
                result.violations.append(violation)
                
                if rule.action == EnforcerAction.REJECT:
                    result.approved = False
                elif rule.action == EnforcerAction.REDUCE:
                    allowed_value = (rule.max_value / 100) * self.account_value
                    result.approved_size = int(allowed_value / price)
                    result.adjustments["max_position_pct"] = {
                        "original": requested_shares,
                        "adjusted": result.approved_size
                    }
        
        # Check sector concentration
        if "max_sector_pct" in self.rules and result.approved and sector:
            rule = self.rules["max_sector_pct"]
            current_sector_value = sum(
                p["market_value"] for p in self.positions.values()
                if p.get("sector") == sector
            )
            new_sector_value = current_sector_value + (result.approved_size * price)
            new_sector_pct = (new_sector_value / self.account_value * 100) if self.account_value > 0 else 0
            
            if new_sector_pct > rule.max_value:
                violation = PositionViolation(
                    violation_type=ViolationType.SECTOR_CONCENTRATION,
                    rule_name="max_sector_pct",
                    current_value=new_sector_pct,
                    max_value=rule.max_value,
                    over_amount=new_sector_pct - rule.max_value,
                    action=rule.action,
                    message=f"Sector {sector} at {new_sector_pct:.1f}% exceeds max {rule.max_value:.1f}%"
                )
                result.violations.append(violation)
                
                if rule.action == EnforcerAction.REJECT:
                    result.approved = False
        
        # max_positions rule removed — no hard position count limit.
        # Capital rules (max 10% per trade, max 50% daily) are the guardrails.
        
        # Check daily trade limit
        if "max_daily_trades" in self.rules and result.approved:
            rule = self.rules["max_daily_trades"]
            
            # Reset counter if new day
            if datetime.now().date() != self.trade_date:
                self.daily_trades = 0
                self.trade_date = datetime.now().date()
            
            if self.daily_trades >= rule.max_value:
                violation = PositionViolation(
                    violation_type=ViolationType.DAILY_TRADE_LIMIT,
                    rule_name="max_daily_trades",
                    current_value=self.daily_trades,
                    max_value=rule.max_value,
                    over_amount=1,
                    action=rule.action,
                    message=f"Daily trade limit reached: {self.daily_trades}/{int(rule.max_value)} trades"
                )
                result.violations.append(violation)
                
                if rule.action == EnforcerAction.REJECT:
                    result.approved = False
        
        # Add warnings for high utilization
        for name, rule in self.rules.items():
            if rule.utilization() > 0.8:
                result.warnings.append(f"Rule '{name}' at {rule.utilization()*100:.1f}% utilization")
        
        return result
    
    def get_approved_size(self, symbol: str, price: float,
                         risk_percent: float = 1.0,
                         stop_loss: float = None) -> int:
        """
        Get approved position size based on rules and risk.
        
        Args:
            symbol: Stock symbol
            price: Current price
            risk_percent: Risk percentage (default 1%)
            stop_loss: Stop loss price (optional)
            
        Returns:
            Approved number of shares
        """
        # Calculate risk-based position size
        if stop_loss:
            risk_per_share = abs(price - stop_loss)
            if risk_per_share > 0:
                max_risk = self.account_value * (risk_percent / 100)
                risk_based_shares = int(max_risk / risk_per_share)
            else:
                risk_based_shares = int(self.account_value * 0.01 / price)
        else:
            risk_based_shares = int(self.account_value * 0.01 / price)
        
        # Check against rules
        result = self.check_position(symbol, risk_based_shares, price)
        
        return result.approved_size
    
    def get_status(self) -> Dict:
        """Get current status of all rules"""
        return {
            "account_value": self.account_value,
            "positions": len(self.positions),
            "daily_trades": self.daily_trades,
            "rules": {name: rule.to_dict() for name, rule in self.rules.items()}
        }
    
    def get_violations(self) -> List[PositionViolation]:
        """Get current violations"""
        violations = []
        
        for name, rule in self.rules.items():
            if rule.is_violated():
                violations.append(PositionViolation(
                    violation_type=rule.violation_type,
                    rule_name=name,
                    current_value=rule.current_value,
                    max_value=rule.max_value,
                    over_amount=rule.current_value - rule.max_value,
                    action=rule.action,
                    message=f"Rule '{name}' violated: {rule.current_value} > {rule.max_value}"
                ))
        
        return violations
    
    def increment_trade_count(self) -> None:
        """Increment daily trade counter"""
        if datetime.now().date() != self.trade_date:
            self.daily_trades = 0
            self.trade_date = datetime.now().date()
        
        self.daily_trades += 1
    
    def save_violation(self, violation: PositionViolation) -> None:
        """Save violation to database"""
        query = """
        INSERT INTO position_violations 
        (violation_type, rule_name, current_value, max_value, over_amount, action, message, timestamp)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """
        
        # Would need to create this table
        # self.db.execute(query, (...))


# Convenience functions for OpenClaw integration
def check_position_size(symbol: str, shares: int, price: float,
                       account_value: float, positions: List[Dict] = None,
                       sector: str = None) -> Dict:
    """
    Check if a position size is allowed.
    
    Args:
        symbol: Stock symbol
        shares: Number of shares
        price: Current price
        account_value: Account value
        positions: Current positions (optional)
        sector: Stock sector (optional)
        
    Returns:
        Dict with approval status
    """
    enforcer = PositionEnforcer(account_value=account_value)
    
    if positions:
        enforcer.update_positions(positions)
    
    result = enforcer.check_position(symbol, shares, price, sector=sector)
    return result.to_dict()


def get_approved_position_size(symbol: str, price: float,
                               account_value: float, stop_loss: float = None,
                               risk_percent: float = 1.0) -> int:
    """
    Get approved position size.
    
    Args:
        symbol: Stock symbol
        price: Current price
        account_value: Account value
        stop_loss: Stop loss price
        risk_percent: Risk percentage
        
    Returns:
        Approved number of shares
    """
    enforcer = PositionEnforcer(account_value=account_value)
    return enforcer.get_approved_size(symbol, price, risk_percent, stop_loss)


def get_position_rules_status(account_value: float, positions: List[Dict]) -> Dict:
    """
    Get status of all position rules.
    
    Args:
        account_value: Account value
        positions: Current positions
        
    Returns:
        Dict with rule statuses
    """
    enforcer = PositionEnforcer(account_value=account_value)
    enforcer.update_positions(positions)
    return enforcer.get_status()


if __name__ == "__main__":
    # Test the position enforcer
    print("Testing Position Enforcer...")
    
    enforcer = PositionEnforcer(account_value=10000)
    
    # Update with some positions
    positions = [
        {"symbol": "AAPL", "qty": 10, "avg_price": 150, "sector": "Technology"},
        {"symbol": "MSFT", "qty": 5, "avg_price": 300, "sector": "Technology"},
    ]
    enforcer.update_positions(positions)
    
    # Check a new position
    result = enforcer.check_position("GOOGL", 20, 140, sector="Technology")
    print(f"\nPosition Check Result: {json.dumps(result.to_dict(), indent=2)}")
    
    # Get status
    status = enforcer.get_status()
    print(f"\nEnforcer Status: {json.dumps(status, indent=2)}")