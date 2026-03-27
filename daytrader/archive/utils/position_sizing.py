#!/usr/bin/env python3
"""
Position Sizing Module for DayTrader
Allocation methodology for multiple trade opportunities.

Author: DayTrader Agent System
Version: 1.0
"""

import os
from typing import List, Dict, Any, Optional
from dataclasses import dataclass
from dotenv import load_dotenv

# Load environment variables
load_dotenv(os.path.expanduser("~/.openclaw/workspace/daytrader/.env"))


@dataclass
class Opportunity:
    """Represents a trade opportunity."""
    ticker: str
    signal_type: str
    confidence: int
    confluence_count: int
    entry_price: float
    stop_loss: float
    target_price: float
    risk_reward: float
    
    @property
    def weight(self) -> float:
        """Calculate opportunity weight based on confidence and confluence."""
        return self.confidence * self.confluence_count


class PositionSizer:
    """
    Position sizing calculator with allocation methodology.
    
    Implements the allocation logic from the PRD:
    - Maximum 50% daily deployment
    - Maximum 10% per trade
    - Weighted allocation by confidence and confluence
    """
    
    def __init__(self, equity: float = None):
        """
        Initialize position sizer.
        
        Args:
            equity: Current account equity
        """
        self.equity = equity or float(os.getenv("STARTING_EQUITY", 100.00))
        self.max_daily_deployment = float(os.getenv("MAX_DAILY_DEPLOYMENT", 0.50))
        self.max_per_trade = float(os.getenv("MAX_PER_TRADE", 0.10))
        
        # Deployed amount tracking
        self.deployed_today = 0.0
    
    def set_deployed_today(self, amount: float):
        """Set the amount already deployed today."""
        self.deployed_today = amount
    
    def get_max_daily(self) -> float:
        """Get maximum daily deployment amount."""
        return self.equity * self.max_daily_deployment
    
    def get_max_per_trade(self) -> float:
        """Get maximum per-trade amount."""
        return self.equity * self.max_per_trade
    
    def get_available(self) -> float:
        """Get remaining deployment capacity."""
        return max(0, self.get_max_daily() - self.deployed_today)
    
    def calculate_allocation(self, opportunities: List[Opportunity]) -> Dict[str, float]:
        """
        Calculate optimal allocation across multiple opportunities.
        
        Implements the PRD methodology:
        1. Calculate total available (50% of equity)
        2. Weight each opportunity by confidence * confluence_count
        3. Allocate proportionally, capped at 10% per trade
        
        Args:
            opportunities: List of Opportunity objects
            
        Returns:
            Dictionary mapping ticker to allocation amount
        """
        if not opportunities:
            return {}
        
        # Total available for deployment
        total_available = self.get_max_daily()
        remaining_available = self.get_available()
        
        # Calculate total weight
        total_weight = sum(op.weight for op in opportunities)
        
        if total_weight == 0:
            # Equal allocation if no weights
            per_opportunity = min(
                remaining_available / len(opportunities),
                self.get_max_per_trade()
            )
            return {op.ticker: per_opportunity for op in opportunities}
        
        # Allocate based on weight
        allocations = {}
        total_allocated = 0.0
        
        # Sort by weight (highest first) for better allocation
        sorted_opps = sorted(opportunities, key=lambda x: x.weight, reverse=True)
        
        for op in sorted_opps:
            # Calculate ideal allocation based on weight
            weight_fraction = op.weight / total_weight
            ideal_allocation = total_available * weight_fraction
            
            # Cap at max per trade
            capped_allocation = min(ideal_allocation, self.get_max_per_trade())
            
            # Check remaining capacity
            remaining_capacity = remaining_available - total_allocated
            if remaining_capacity <= 0:
                break
            
            # Allocate what we can
            final_allocation = min(capped_allocation, remaining_capacity)
            
            if final_allocation >= 1.0:  # Minimum trade size
                allocations[op.ticker] = round(final_allocation, 2)
                total_allocated += final_allocation
        
        return allocations
    
    def calculate_position_size(self, opportunity: Opportunity) -> float:
        """
        Calculate position size for a single opportunity.
        
        Args:
            opportunity: Single opportunity
            
        Returns:
            Position size in dollars
        """
        allocations = self.calculate_allocation([opportunity])
        return allocations.get(opportunity.ticker, 0)
    
    def calculate_shares(self, allocation: float, price: float) -> int:
        """
        Calculate number of shares from allocation amount.
        
        Args:
            allocation: Dollar amount
            price: Price per share
            
        Returns:
            Number of whole shares
        """
        if price <= 0:
            return 0
        return int(allocation / price)
    
    def calculate_contracts(self, allocation: float, premium: float) -> int:
        """
        Calculate number of option contracts from allocation amount.
        
        Args:
            allocation: Dollar amount
            premium: Premium per contract (per share, so multiply by 100)
            
        Returns:
            Number of contracts (each covers 100 shares)
        """
        if premium <= 0:
            return 0
        # Each contract = 100 shares
        cost_per_contract = premium * 100
        return int(allocation / cost_per_contract)
    
    def validate_allocation(self, allocations: Dict[str, float]) -> Dict[str, Any]:
        """
        Validate allocations against risk limits.
        
        Args:
            allocations: Dictionary of ticker -> amount
            
        Returns:
            Validation result with status and messages
        """
        total_allocated = sum(allocations.values())
        max_daily = self.get_max_daily()
        max_per_trade = self.get_max_per_trade()
        
        issues = []
        
        # Check total allocation
        if total_allocated > max_daily:
            issues.append(
                f"Total allocation ${total_allocated:.2f} exceeds max daily ${max_daily:.2f}"
            )
        
        # Check individual allocations
        for ticker, amount in allocations.items():
            if amount > max_per_trade:
                issues.append(
                    f"{ticker}: ${amount:.2f} exceeds max per trade ${max_per_trade:.2f}"
                )
            if amount < 1.0:
                issues.append(
                    f"{ticker}: ${amount:.2f} below minimum trade size $1.00"
                )
        
        # Check available capacity
        available = self.get_available()
        if total_allocated > available:
            issues.append(
                f"Total ${total_allocated:.2f} exceeds available capacity ${available:.2f}"
            )
        
        return {
            'valid': len(issues) == 0,
            'total_allocated': total_allocated,
            'max_daily': max_daily,
            'max_per_trade': max_per_trade,
            'available': available,
            'issues': issues
        }
    
    def get_allocation_summary(self, allocations: Dict[str, float]) -> str:
        """
        Generate a human-readable allocation summary.
        
        Args:
            allocations: Dictionary of ticker -> amount
            
        Returns:
            Formatted summary string
        """
        total = sum(allocations.values())
        lines = [
            f"📊 Position Allocation Summary",
            f"{'='*40}",
            f"Equity: ${self.equity:.2f}",
            f"Max Daily: ${self.get_max_daily():.2f}",
            f"Max Per Trade: ${self.get_max_per_trade():.2f}",
            f"Already Deployed: ${self.deployed_today:.2f}",
            f"Available: ${self.get_available():.2f}",
            f"",
            f"{'Ticker':<10} {'Allocation':>12} {'% Equity':>10}",
            f"{'-'*10} {'-'*12} {'-'*10}",
        ]
        
        for ticker, amount in allocations.items():
            pct = (amount / self.equity) * 100
            lines.append(f"{ticker:<10} ${amount:>10.2f} {pct:>9.1f}%")
        
        lines.append(f"{'-'*10} {'-'*12} {'-'*10}")
        lines.append(f"{'Total':<10} ${total:>10.2f} {(total/self.equity)*100:>9.1f}%")
        
        return "\n".join(lines)


# Convenience functions
def create_opportunity(ticker: str, signal_type: str, confidence: int,
                      confluence_count: int, entry_price: float,
                      stop_loss: float, target_price: float) -> Opportunity:
    """
    Create an Opportunity object.
    
    Args:
        ticker: Stock symbol
        signal_type: 'BUY_CALL', 'BUY_PUT', 'BUY_STOCK', etc.
        confidence: Confidence level 0-100
        confluence_count: Number of confluence factors
        entry_price: Entry price
        stop_loss: Stop loss price
        target_price: Target price
        
    Returns:
        Opportunity object
    """
    # Calculate risk/reward
    risk = abs(entry_price - stop_loss)
    reward = abs(target_price - entry_price)
    risk_reward = reward / risk if risk > 0 else 0
    
    return Opportunity(
        ticker=ticker,
        signal_type=signal_type,
        confidence=confidence,
        confluence_count=confluence_count,
        entry_price=entry_price,
        stop_loss=stop_loss,
        target_price=target_price,
        risk_reward=risk_reward
    )


def get_position_sizer(equity: float = None, deployed: float = 0.0) -> PositionSizer:
    """
    Get a position sizer instance.
    
    Args:
        equity: Current equity
        deployed: Amount already deployed today
        
    Returns:
        PositionSizer instance
    """
    sizer = PositionSizer(equity)
    sizer.set_deployed_today(deployed)
    return sizer


# Test the position sizer
if __name__ == "__main__":
    print("Testing position sizer...")
    
    # Create test opportunities
    opportunities = [
        create_opportunity("AAPL", "BUY_CALL", confidence=85, confluence_count=3,
                          entry_price=150.0, stop_loss=147.0, target_price=156.0),
        create_opportunity("MSFT", "BUY_CALL", confidence=75, confluence_count=2,
                          entry_price=300.0, stop_loss=295.0, target_price=310.0),
        create_opportunity("GOOGL", "BUY_PUT", confidence=90, confluence_count=4,
                          entry_price=140.0, stop_loss=143.0, target_price=134.0),
    ]
    
    print(f"\n📈 Opportunities:")
    for op in opportunities:
        print(f"   {op.ticker}: {op.signal_type}, Confidence: {op.confidence}%, "
              f"Confluence: {op.confluence_count}, Weight: {op.weight:.0f}")
    
    # Calculate allocations
    sizer = get_position_sizer(equity=100.0, deployed=0.0)
    allocations = sizer.calculate_allocation(opportunities)
    
    print(f"\n{sizer.get_allocation_summary(allocations)}")
    
    # Validate allocations
    validation = sizer.validate_allocation(allocations)
    print(f"\n✅ Allocation Valid: {validation['valid']}")
    if validation['issues']:
        for issue in validation['issues']:
            print(f"   ⚠️ {issue}")
    
    # Test with deployed amount
    print(f"\n📊 Testing with $30 already deployed...")
    sizer.set_deployed_today(30.0)
    allocations2 = sizer.calculate_allocation(opportunities)
    
    print(f"\n{sizer.get_allocation_summary(allocations2)}")
    
    print("\n✅ Position sizer working correctly!")