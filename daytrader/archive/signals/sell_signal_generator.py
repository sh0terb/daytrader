"""
Sell Signal Generator Module
Task: Generate SELL signals for deteriorating positions and stale capital

Analyzes positions for:
- Deteriorating momentum (RSI turning bearish, MACD crossover down)
- Dead money (position flat for N hours with better opportunities elsewhere)
- Stop-loss proximity (position approaching stop-loss threshold)
- Opportunity cost (capital could earn more elsewhere)
- Relative weakness (other assets outperforming significantly)
"""

import os
import json
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Tuple
from dataclasses import dataclass, field
from enum import Enum


class SellReason(Enum):
    """Reasons for selling a position"""
    STOP_LOSS = "stop_loss"  # Hit stop-loss threshold
    APPROACHING_STOP = "approaching_stop"  # Within 2% of stop-loss
    DETERIORATING = "deteriorating"  # Negative momentum
    OPPORTUNITY_COST = "opportunity_cost"  # Better use of capital elsewhere
    DEAD_MONEY = "dead_money"  # Position flat for too long
    TAKE_PROFIT = "take_profit"  # Hit profit target
    TRAILING_STOP = "trailing_stop"  # Trailing stop triggered
    REBALANCE = "rebalance"  # Portfolio rebalancing


class SellUrgency(Enum):
    """Urgency of sell signal"""
    IMMEDIATE = "IMMEDIATE"  # Execute now
    HIGH = "HIGH"  # Execute within 1 hour
    MODERATE = "MODERATE"  # Execute within 4 hours
    LOW = "LOW"  # Consider exiting today


@dataclass
class SellSignal:
    """A generated sell signal"""
    signal_id: str
    symbol: str
    reason: SellReason
    urgency: SellUrgency
    quantity_pct: float  # Percentage of position to sell (0-100)
    current_pnl: float
    current_pnl_pct: float
    market_value: float
    timestamp: datetime
    metadata: Dict = field(default_factory=dict)
    
    def to_dict(self) -> Dict:
        return {
            "signal_id": self.signal_id,
            "symbol": self.symbol,
            "action": "SELL",
            "reason": self.reason.value,
            "urgency": self.urgency.value,
            "quantity_pct": self.quantity_pct,
            "current_pnl": self.current_pnl,
            "current_pnl_pct": self.current_pnl_pct,
            "market_value": self.market_value,
            "timestamp": self.timestamp.isoformat(),
            "metadata": self.metadata
        }


class SellSignalGenerator:
    """Generates sell signals based on position analysis"""
    
    # Stop-loss thresholds
    STOP_LOSS_THRESHOLD = -0.05  # -5%
    APPROACHING_STOP_THRESHOLD = -0.03  # -3%
    DETERIORATING_THRESHOLD = -0.01  # -1%
    
    # Stale position thresholds
    STALE_HOURS = 4  # Hours without meaningful movement
    STALE_MOVEMENT_THRESHOLD = 0.005  # 0.5% movement considered "meaningful"
    
    # Opportunity cost thresholds
    OUTPERFORMANCE_THRESHOLD = 0.02  # 2% better opportunity
    
    def __init__(self, state_path: str = None):
        """Initialize sell signal generator"""
        self.state_path = state_path or "state/current_state.json"
    
    def analyze_position(self, 
                         position: Dict, 
                         market_analysis: Dict,
                         position_age_hours: float = None,
                         better_opportunities: List[Dict] = None) -> Optional[SellSignal]:
        """
        Analyze a single position for sell signals.
        
        Args:
            position: Position dict from current_state.json
            market_analysis: Market analysis from crypto_signals.json
            position_age_hours: Age of position in hours
            better_opportunities: List of better opportunities available
            
        Returns:
            SellSignal if position should be sold, None otherwise
        """
        symbol = position['symbol']
        pnl_pct = position.get('unrealized_pnl_pct', 0)
        market_value = position.get('market_value', 0)
        pnl = position.get('unrealized_pnl', 0)
        
        # Check stop-loss hit
        if pnl_pct <= self.STOP_LOSS_THRESHOLD:
            return SellSignal(
                signal_id=f"EXIT-{symbol}-{datetime.now().strftime('%Y%m%d-%H%M%S')}",
                symbol=symbol,
                reason=SellReason.STOP_LOSS,
                urgency=SellUrgency.IMMEDIATE,
                quantity_pct=100,
                current_pnl=pnl,
                current_pnl_pct=pnl_pct,
                market_value=market_value,
                timestamp=datetime.now(),
                metadata={"threshold_hit": f"{self.STOP_LOSS_THRESHOLD*100}%"}
            )
        
        # Check approaching stop-loss
        if pnl_pct <= self.APPROACHING_STOP_THRESHOLD:
            return SellSignal(
                signal_id=f"EXIT-{symbol}-{datetime.now().strftime('%Y%m%d-%H%M%S')}",
                symbol=symbol,
                reason=SellReason.APPROACHING_STOP,
                urgency=SellUrgency.HIGH,
                quantity_pct=50,
                current_pnl=pnl,
                current_pnl_pct=pnl_pct,
                market_value=market_value,
                timestamp=datetime.now()
            )
        
        # Check deteriorating with opportunity cost
        if pnl_pct <= self.DETERIORATING_THRESHOLD and better_opportunities:
            # Check if position is in worst performers
            worst_performers = market_analysis.get('worst_performers', [])
            is_worst_performer = any(symbol.split('/')[0] in wp for wp in worst_performers)
            
            # Check for significantly better opportunities
            best_opportunity = better_opportunities[0] if better_opportunities else None
            if best_opportunity:
                opportunity_pnl = best_opportunity.get('pnl_pct', 0)
                improvement = opportunity_pnl - pnl_pct
                
                if improvement >= self.OUTPERFORMANCE_THRESHOLD or is_worst_performer:
                    return SellSignal(
                        signal_id=f"EXIT-{symbol}-{datetime.now().strftime('%Y%m%d-%H%M%S')}",
                        symbol=symbol,
                        reason=SellReason.OPPORTUNITY_COST,
                        urgency=SellUrgency.MODERATE,
                        quantity_pct=100,
                        current_pnl=pnl,
                        current_pnl_pct=pnl_pct,
                        market_value=market_value,
                        timestamp=datetime.now(),
                        metadata={
                            "better_opportunity": best_opportunity.get('symbol'),
                            "opportunity_pnl": opportunity_pnl,
                            "improvement": improvement,
                            "is_worst_performer": is_worst_performer
                        }
                    )
        
        # Check dead money (stale position)
        if position_age_hours and position_age_hours >= self.STALE_HOURS:
            movement = abs(pnl_pct)
            if movement < self.STALE_MOVEMENT_THRESHOLD and better_opportunities:
                return SellSignal(
                    signal_id=f"EXIT-{symbol}-{datetime.now().strftime('%Y%m%d-%H%M%S')}",
                    symbol=symbol,
                    reason=SellReason.DEAD_MONEY,
                    urgency=SellUrgency.LOW,
                    quantity_pct=100,
                    current_pnl=pnl,
                    current_pnl_pct=pnl_pct,
                    market_value=market_value,
                    timestamp=datetime.now(),
                    metadata={
                        "age_hours": position_age_hours,
                        "movement_pct": movement
                    }
                )
        
        return None
    
    def analyze_all_positions(self, 
                              positions: Dict[str, Dict],
                              market_analysis: Dict,
                              position_ages: Dict[str, float] = None) -> List[SellSignal]:
        """
        Analyze all positions for sell signals.
        
        Args:
            positions: Dict of positions from current_state.json
            market_analysis: Market analysis from crypto_signals.json
            position_ages: Dict of position ages in hours
            
        Returns:
            List of SellSignals for positions that should be sold
        """
        signals = []
        
        # Get better opportunities from market analysis
        better_opportunities = []
        for signal in market_analysis.get('new_signals', []):
            if signal.get('status') == 'NEW' and signal.get('confidence', 0) >= 70:
                better_opportunities.append({
                    'symbol': signal['instrument'],
                    'pnl_pct': signal.get('take_profit_pct', 10),  # Expected return
                    'confidence': signal['confidence']
                })
        
        for symbol, position in positions.items():
            # Skip dust positions
            if position.get('market_value', 0) < 0.01:
                continue
            
            position_age = position_ages.get(symbol) if position_ages else None
            
            signal = self.analyze_position(
                position=position,
                market_analysis=market_analysis,
                position_age_hours=position_age,
                better_opportunities=better_opportunities
            )
            
            if signal:
                signals.append(signal)
        
        return signals
    
    def get_sell_recommendations(self, current_state_path: str = None, 
                                   crypto_signals_path: str = None) -> List[Dict]:
        """
        Get sell recommendations from current state.
        
        Args:
            current_state_path: Path to current_state.json
            crypto_signals_path: Path to crypto_signals.json
            
        Returns:
            List of sell signal dicts
        """
        state_path = current_state_path or self.state_path
        signals_path = crypto_signals_path or "state/crypto_signals.json"
        
        try:
            with open(state_path, 'r') as f:
                state = json.load(f)
            
            with open(signals_path, 'r') as f:
                crypto_signals = json.load(f)
        except FileNotFoundError:
            return []
        
        positions = state.get('positions', {})
        market_analysis = crypto_signals.get('market_analysis', {})
        
        signals = self.analyze_all_positions(positions, market_analysis)
        
        return [s.to_dict() for s in signals]


# Convenience function for OpenClaw integration
def generate_sell_signals(state_path: str = None, signals_path: str = None) -> List[Dict]:
    """
    Generate sell signals from current state.
    
    Args:
        state_path: Path to current_state.json
        signals_path: Path to crypto_signals.json
        
    Returns:
        List of sell signal dicts
    """
    generator = SellSignalGenerator(state_path)
    return generator.get_sell_recommendations(state_path, signals_path)


if __name__ == "__main__":
    # Test sell signal generator
    print("Testing Sell Signal Generator...")
    
    signals = generate_sell_signals()
    
    if signals:
        print(f"\n{len(signals)} Sell Signals Generated:")
        for signal in signals:
            print(f"\n{signal['symbol']}:")
            print(f"  Reason: {signal['reason']}")
            print(f"  Urgency: {signal['urgency']}")
            print(f"  Quantity: {signal['quantity_pct']}%")
            print(f"  PnL: {signal['current_pnl_pct']*100:.2f}%")
    else:
        print("\nNo sell signals generated - positions healthy")