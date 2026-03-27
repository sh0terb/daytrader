#!/usr/bin/env python3
"""
DayTrader Executor - Pre-execution Validation Pipeline

Implements the 6-step validation process for all trading signals.
"""

import sys
import os
from datetime import datetime, time
from typing import Dict, List, Any, Tuple, Optional

# Add parent directory to path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from utils.alpaca_client import AlpacaClient
from utils.risk_manager import RiskManager
from utils.db import TradeDatabase
from utils.position_sizing import PositionSizer
from utils.discord_notifier import DiscordNotifier

class ValidationPipeline:
    """6-step validation pipeline for trade execution."""
    
    def __init__(self, alpaca_client: AlpacaClient, risk_manager: RiskManager, 
                 db: TradeDatabase, position_sizer: PositionSizer):
        """Initialize the validation pipeline."""
        self.alpaca = alpaca_client
        self.risk_manager = risk_manager
        self.db = db
        self.position_sizer = position_sizer
        
        # Market hours
        self.market_open = time(9, 30)
        self.market_close = time(16, 0)
        
        # Validation rules
        self.min_confluence_factors = 3
        self.min_confidence = 70
        self.min_risk_reward = 2.0
        self.min_liquidity = 1_000_000  # 1M shares average daily volume
        self.max_spread_percent = 1.0  # 1% of price
        self.max_entry_deviation = 0.5  # 0.5% from current price
        
    def run_full_validation(self, signal: Dict[str, Any], current_state: Dict[str, Any]) -> Tuple[bool, List[str]]:
        """
        Run all 6 validation steps.
        
        Args:
            signal: The trading signal to validate
            current_state: Current system state (allocation, positions, etc.)
            
        Returns:
            Tuple of (is_valid, list_of_error_messages)
        """
        errors = []
        
        # Step 1: Risk limit verification
        valid, step_errors = self.validate_risk_limits(signal, current_state)
        if not valid:
            errors.extend([f"Step 1 (Risk Limits): {err}" for err in step_errors])
        
        # Step 2: Signal completeness check
        valid, step_errors = self.validate_signal_completeness(signal)
        if not valid:
            errors.extend([f"Step 2 (Completeness): {err}" for err in step_errors])
        
        # Step 3: Market condition validation
        valid, step_errors = self.validate_market_conditions(signal)
        if not valid:
            errors.extend([f"Step 3 (Market Conditions): {err}" for err in step_errors])
        
        # Step 4: Technical validation
        valid, step_errors = self.validate_technical_levels(signal)
        if not valid:
            errors.extend([f"Step 4 (Technical): {err}" for err in step_errors])
        
        # Step 5: Options chain check (if applicable)
        valid, step_errors = self.validate_options_chain(signal)
        if not valid:
            errors.extend([f"Step 5 (Options): {err}" for err in step_errors])
        
        # Step 6: Duplicate check
        valid, step_errors = self.validate_no_duplicates(signal, current_state)
        if not valid:
            errors.extend([f"Step 6 (Duplicates): {err}" for err in step_errors])
        
        is_valid = len(errors) == 0
        return is_valid, errors
    
    def validate_risk_limits(self, signal: Dict[str, Any], current_state: Dict[str, Any]) -> Tuple[bool, List[str]]:
        """Step 1: Verify signal respects all risk limits."""
        errors = []
        
        try:
            # Get proposed position size from signal
            proposed_size = signal.get('position_sizing', {}).get('equity_percent', 0)
            
            # Check daily allocation
            current_allocation = current_state.get('used_allocation', 0)
            if current_allocation + proposed_size > 50.0:
                errors.append(f"Daily allocation exceeded: {current_allocation + proposed_size:.1f}% > 50%")
            
            # Check per-trade limit
            if proposed_size > 10.0:
                errors.append(f"Per-trade limit exceeded: {proposed_size:.1f}% > 10%")
            
            # Check circuit breaker tier
            circuit_breaker = current_state.get('circuit_breaker_tier', 'green')
            if circuit_breaker != 'green':
                errors.append(f"Circuit breaker not green: {circuit_breaker}")
            
            # Verify we have sufficient buying power
            buying_power = current_state.get('buying_power', 0)
            dollar_amount = signal.get('position_sizing', {}).get('dollar_amount', 0)
            if dollar_amount > buying_power:
                errors.append(f"Insufficient buying power: ${dollar_amount:.2f} > ${buying_power:.2f}")
        
        except Exception as e:
            errors.append(f"Error in risk limit validation: {str(e)}")
        
        return len(errors) == 0, errors
    
    def validate_signal_completeness(self, signal: Dict[str, Any]) -> Tuple[bool, List[str]]:
        """Step 2: Verify all required fields present."""
        errors = []
        
        try:
            # Check required fields
            required_fields = ['ticker', 'direction', 'entry', 'stop_loss', 'take_profit', 'confluence_factors', 'confidence']
            missing = [field for field in required_fields if field not in signal]
            
            if missing:
                errors.append(f"Missing required fields: {missing}")
            
            # Check confluence factors count
            confluence_factors = signal.get('confluence_factors', [])
            if len(confluence_factors) < self.min_confluence_factors:
                errors.append(f"Insufficient confluence factors: {len(confluence_factors)} < {self.min_confluence_factors}")
            
            # Check confidence
            confidence = signal.get('confidence', 0)
            if confidence < self.min_confidence:
                errors.append(f"Confidence too low: {confidence}% < {self.min_confidence}%")
            
            # Check risk/reward ratio
            entry_price = signal.get('entry', {}).get('price', 0)
            stop_price = signal.get('stop_loss', {}).get('price', 0)
            tp_price = signal.get('take_profit', {}).get('price', 0)
            
            if entry_price and stop_price and tp_price:
                risk = abs(entry_price - stop_price)
                reward = abs(tp_price - entry_price)
                
                if risk > 0:
                    risk_reward = reward / risk
                    if risk_reward < self.min_risk_reward:
                        errors.append(f"Risk/reward insufficient: {risk_reward:.2f} < {self.min_risk_reward}")
                else:
                    errors.append("Invalid risk calculation: stop price equals entry price")
            else:
                errors.append("Missing price levels for risk/reward calculation")
        
        except Exception as e:
            errors.append(f"Error in completeness validation: {str(e)}")
        
        return len(errors) == 0, errors
    
    def validate_market_conditions(self, signal: Dict[str, Any]) -> Tuple[bool, List[str]]:
        """Step 3: Verify market is favorable for trade."""
        errors = []
        
        try:
            # Check market hours
            from datetime import datetime
            current_time = datetime.now().time()
            
            if not (self.market_open <= current_time <= self.market_close):
                errors.append(f"Outside market hours: {current_time}")
            
            # Check if ticker is halted or in volatility pause
            ticker = signal.get('ticker', '')
            if self.is_ticker_halted(ticker):
                errors.append(f"Ticker {ticker} is currently halted")
            
            if self.is_in_volatility_pause(ticker):
                errors.append(f"Ticker {ticker} is in volatility pause")
            
            # Check liquidity
            avg_volume = self.get_average_daily_volume(ticker)
            if avg_volume < self.min_liquidity:
                errors.append(f"Insufficient liquidity: {avg_volume:,} < {self.min_liquidity:,} average daily volume")
            
            # Check bid-ask spread
            spread = self.get_bid_ask_spread(ticker)
            current_price = signal.get('entry', {}).get('price', 0)
            if current_price > 0:
                spread_percent = (spread / current_price) * 100
                if spread_percent > self.max_spread_percent:
                    errors.append(f"Bid-ask spread too wide: {spread_percent:.2f}% > {self.max_spread_percent}%")
        
        except Exception as e:
            errors.append(f"Error in market condition validation: {str(e)}")
        
        return len(errors) == 0, errors
    
    def validate_technical_levels(self, signal: Dict[str, Any]) -> Tuple[bool, List[str]]:
        """Step 4: Verify technical levels are valid."""
        errors = []
        
        try:
            ticker = signal.get('ticker', '')
            entry_price = signal.get('entry', {}).get('price', 0)
            current_price = self.get_current_price(ticker)
            
            if current_price > 0 and entry_price > 0:
                # Check entry price deviation
                deviation = abs(entry_price - current_price) / current_price * 100
                if deviation > self.max_entry_deviation:
                    errors.append(f"Entry price deviation too large: {deviation:.2f}% > {self.max_entry_deviation}%")
            
            # Validate stop-loss level
            stop_price = signal.get('stop_loss', {}).get('price', 0)
            if stop_price > 0:
                if signal.get('direction') == 'long' and stop_price >= entry_price:
                    errors.append(f"Invalid stop-loss for long: {stop_price} >= entry {entry_price}")
                elif signal.get('direction') == 'short' and stop_price <= entry_price:
                    errors.append(f"Invalid stop-loss for short: {stop_price} <= entry {entry_price}")
            
            # Validate take-profit level
            tp_price = signal.get('take_profit', {}).get('price', 0)
            if tp_price > 0:
                if signal.get('direction') == 'long' and tp_price <= entry_price:
                    errors.append(f"Invalid take-profit for long: {tp_price} <= entry {entry_price}")
                elif signal.get('direction') == 'short' and tp_price >= entry_price:
                    errors.append(f"Invalid take-profit for short: {tp_price} >= entry {entry_price}")
            
            # Check for earnings within 3 days
            if self.has_earnings_soon(ticker, days=3):
                errors.append(f"Earnings within 3 days for {ticker}")
        
        except Exception as e:
            errors.append(f"Error in technical validation: {str(e)}")
        
        return len(errors) == 0, errors
    
    def validate_options_chain(self, signal: Dict[str, Any]) -> Tuple[bool, List[str]]:
        """Step 5: Validate options chain if applicable."""
        errors = []
        
        try:
            # Check if signal includes options analysis
            options_analysis = signal.get('options_analysis')
            if options_analysis:
                # Verify implied volatility is not excessively high
                iv = options_analysis.get('implied_volatility', 0)
                if iv > 100:
                    errors.append(f"Implied volatility too high: {iv}% > 100%")
                
                # Check put/call ratio aligns with direction
                pcr = options_analysis.get('put_call_ratio', 1.0)
                if signal.get('direction') == 'long' and pcr > 1.5:
                    errors.append(f"Bearish put/call ratio for long: {pcr:.2f}")
                elif signal.get('direction') == 'short' and pcr < 0.5:
                    errors.append(f"Bullish put/call ratio for short: {pcr:.2f}")
                
                # Check for unusual activity
                if options_analysis.get('unusual_activity'):
                    errors.append("Unusual options activity detected (warning)")
        
        except Exception as e:
            errors.append(f"Error in options validation: {str(e)}")
        
        return len(errors) == 0, errors
    
    def validate_no_duplicates(self, signal: Dict[str, Any], current_state: Dict[str, Any]) -> Tuple[bool, List[str]]:
        """Step 6: Check for duplicate or conflicting positions."""
        errors = []
        
        try:
            ticker = signal.get('ticker', '')
            
            # Check for existing position in same ticker
            open_positions = current_state.get('open_positions', [])
            for position in open_positions:
                if position.get('ticker', '').upper() == ticker.upper():
                    errors.append(f"Existing position in {ticker}")
                    break
            
            # Check for similar signal in last 15 minutes
            recent_signals = current_state.get('recent_signals', [])
            cutoff_time = datetime.now().timestamp() - (15 * 60)  # 15 minutes ago
            
            for recent in recent_signals:
                if recent.get('ticker', '').upper() == ticker.upper() and recent.get('timestamp', 0) > cutoff_time:
                    errors.append(f"Similar signal for {ticker} within last 15 minutes")
                    break
        
        except Exception as e:
            errors.append(f"Error in duplicate validation: {str(e)}")
        
        return len(errors) == 0, errors
    
    # Helper methods (would be implemented with actual data sources)
    
    def is_ticker_halted(self, ticker: str) -> bool:
        """Check if ticker is halted."""
        # Mock implementation - would query real-time market data
        return False
    
    def is_in_volatility_pause(self, ticker: str) -> bool:
        """Check if ticker is in volatility pause."""
        # Mock implementation - would query real-time market data
        return False
    
    def get_current_price(self, ticker: str) -> float:
        """Get current market price."""
        # Mock implementation - would query real-time market data
        return 100.0
    
    def get_average_daily_volume(self, ticker: str) -> int:
        """Get average daily volume."""
        # Mock implementation - would query historical data
        return 2_000_000
    
    def get_bid_ask_spread(self, ticker: str) -> float:
        """Get current bid-ask spread."""
        # Mock implementation - would query real-time market data
        return 0.50
    
    def has_earnings_soon(self, ticker: str, days: int = 3) -> bool:
        """Check if earnings within specified days."""
        # Mock implementation - would query earnings calendar
        return False


def main():
    """Example usage of validation pipeline."""
    from utils.alpaca_client import AlpacaClient
    from utils.risk_manager import RiskManager
    from utils.db import TradeDatabase
    from utils.position_sizing import PositionSizer
    
    # Initialize components (would use real instances in production)
    alpaca = AlpacaClient()
    risk_manager = RiskManager()
    db = TradeDatabase()
    position_sizer = PositionSizer()
    
    # Create validation pipeline
    validator = ValidationPipeline(alpaca, risk_manager, db, position_sizer)
    
    # Example signal
    signal = {
        'ticker': 'AAPL',
        'direction': 'long',
        'entry': {'price': 175.75},
        'stop_loss': {'price': 174.20},
        'take_profit': {'price': 178.50},
        'confluence_factors': [
            {'factor': 'rsi_oversold', 'value': 28},
            {'factor': 'vwap_bounce', 'value': 175.50},
            {'factor': 'volume_spike', 'value': 2.5}
        ],
        'confidence': 85,
        'position_sizing': {
            'equity_percent': 7.5,
            'dollar_amount': 7.50
        }
    }
    
    # Example current state
    current_state = {
        'used_allocation': 15.0,
        'open_positions': [],
        'circuit_breaker_tier': 'green',
        'buying_power': 8500.0,
        'recent_signals': []
    }
    
    # Run validation
    is_valid, errors = validator.run_full_validation(signal, current_state)
    
    print(f"Validation result: {'PASSED' if is_valid else 'FAILED'}")
    if errors:
        print("\nErrors found:")
        for error in errors:
            print(f"  - {error}")


if __name__ == "__main__":
    main()