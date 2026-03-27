#!/usr/bin/env python3
"""
Stock/ETF Signal Generator for March 23, 2026
Based on morning briefing and portfolio analysis
"""

import json
import sys
import os
from datetime import datetime

# Add parent directory to path for imports
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from utils.timezone import get_est_now, format_est_timestamp, is_market_open, get_market_session

class SignalGenerator:
    def __init__(self):
        self.signals = []
        est_now = get_est_now()
        self.timestamp = format_est_timestamp(est_now)
        self.market_session = get_market_session(est_now)
        
    def add_signal(self, symbol, signal_type, strength, rationale, risk_level, position_size=None):
        """Add a trading signal"""
        signal = {
            "symbol": symbol,
            "signal": signal_type,  # LONG, SHORT, HOLD, EXIT
            "strength": strength,   # Strong, Moderate, Weak
            "rationale": rationale,
            "risk_level": risk_level,  # High, Medium, Low
            "position_size": position_size,
            "timestamp": self.timestamp
        }
        self.signals.append(signal)
        
    def generate_signals(self):
        """Generate signals based on market conditions"""
        
        print("=== STOCK/ETF SIGNALS FOR MARCH 23, 2026 ===")
        print(f"Generated: {self.timestamp}")
        print(f"Market Session: {get_market_session()}")
        print("Market Context: Cautious due to Iran geopolitical situation")
        print("Cash Available: ~$64 (83% of portfolio)")
        print("=" * 50)
        
        # MSFT Analysis - Currently at -4% loss, holding through volatility
        self.add_signal(
            symbol="MSFT",
            signal_type="HOLD",
            strength="Moderate",
            rationale="Currently showing -4% unrealized loss. Tech showing resilience but market-wide risk-off sentiment. Hold existing position, avoid adding until geopolitical clarity.",
            risk_level="Medium",
            position_size="0 (Hold existing)"
        )
        
        # NFLX Analysis - Streaming, potential defensive play
        self.add_signal(
            symbol="NFLX",
            signal_type="LONG",
            strength="Weak",
            rationale="Streaming services may see increased engagement during uncertainty. However, consumer discretionary at risk if situation escalates. Small position only.",
            risk_level="Medium",
            position_size="$10-15"
        )
        
        # QQQ Analysis - Tech-heavy ETF, high volatility
        self.add_signal(
            symbol="QQQ",
            signal_type="SHORT",
            strength="Moderate",
            rationale="Tech stocks vulnerable to risk-off sentiment. Inverse exposure could hedge portfolio. Consider SQQQ for 3x inverse if seeking aggressive hedge.",
            risk_level="High",
            position_size="$15-20"
        )
        
        # SPY Analysis - Broad market proxy
        self.add_signal(
            symbol="SPY",
            signal_type="SHORT",
            strength="Strong",
            rationale="Broad market exposure to geopolitical risk. VIX elevated. Short SPY or buy puts for portfolio protection. Consider 1-2 month duration puts.",
            risk_level="Medium",
            position_size="$20-25"
        )
        
        # IWM (Russell 2000) - Small caps vulnerable
        self.add_signal(
            symbol="IWM",
            signal_type="SHORT",
            strength="Moderate",
            rationale="Small cap stocks typically underperform during uncertainty. Higher volatility than large caps. Good hedge against existing long positions.",
            risk_level="High",
            position_size="$10-15"
        )
        
        # GLD (Gold) - Safe haven play
        self.add_signal(
            symbol="GLD",
            signal_type="LONG",
            strength="Strong",
            rationale="Gold traditional safe haven during geopolitical tension. Iran situation drives oil and gold higher. Strong momentum expected.",
            risk_level="Low",
            position_size="$15-20"
        )
        
        # TLT (Treasury bonds) - Flight to safety
        self.add_signal(
            symbol="TLT",
            signal_type="LONG",
            strength="Moderate",
            rationale="Long-term treasuries benefit from flight to safety. Rates may drop if situation escalates. Moderate position for balance.",
            risk_level="Medium",
            position_size="$10-15"
        )
        
        # VIX (Volatility) - Direct volatility play
        self.add_signal(
            symbol="VIX",
            signal_type="LONG",
            strength="Strong",
            rationale="VIX elevated due to Iran situation. Direct play on continued uncertainty. Consider VIX calls or VXX ETF.",
            risk_level="High",
            position_size="$5-10"
        )
        
        # XLE (Energy) - Oil price beneficiary
        self.add_signal(
            symbol="XLE",
            signal_type="LONG",
            strength="Strong",
            rationale="Energy sector benefits from oil price spike due to Middle East tension. Iran situation directly supportive of oil prices.",
            risk_level="Medium",
            position_size="$15-20"
        )
        
        # F (Ford) - Mentioned in briefing with options play
        self.add_signal(
            symbol="F",
            signal_type="HOLD",
            strength="Weak",
            rationale="Mentioned in briefing but avoid new positions per morning guidance. Existing exposure sufficient.",
            risk_level="Medium",
            position_size="0 (Hold existing)"
        )
        
        return self.signals
    
    def print_signals(self):
        """Print formatted signals"""
        signals = self.generate_signals()
        
        for i, signal in enumerate(signals, 1):
            print(f"\n{i}. {signal['symbol']}")
            print(f"   Signal: {signal['signal']} ({signal['strength']} strength)")
            print(f"   Position Size: {signal['position_size']}")
            print(f"   Risk Level: {signal['risk_level']}")
            print(f"   Rationale: {signal['rationale']}")
            print("-" * 60)
        
        # Summary
        print(f"\n=== SIGNAL SUMMARY ===")
        long_signals = [s for s in signals if s['signal'] == 'LONG']
        short_signals = [s for s in signals if s['signal'] == 'SHORT']
        hold_signals = [s for s in signals if s['signal'] == 'HOLD']
        
        print(f"LONG signals: {len(long_signals)}")
        print(f"SHORT signals: {len(short_signals)}")
        print(f"HOLD signals: {len(hold_signals)}")
        
        # Recommended allocation
        total_cash = 64
        conservative_alloc = total_cash * 0.6  # 60% for safer plays
        aggressive_alloc = total_cash * 0.4   # 40% for hedges
        
        print(f"\nRecommended Allocation:")
        print(f"- Safe Haven (GLD, TLT): ${conservative_alloc * 0.6:.2f}")
        print(f"- Energy (XLE): ${conservative_alloc * 0.4:.2f}")
        print(f"- Hedges (QQQ, SPY, IWM shorts): ${aggressive_alloc:.2f}")
        print(f"- Volatility Play (VIX): $5-10")
        
        return signals

if __name__ == "__main__":
    generator = SignalGenerator()
    signals = generator.print_signals()
    
    # Save to JSON
    with open("stock_signals_march23.json", "w") as f:
        json.dump(signals, f, indent=2)
    
    print(f"\n✓ Signals saved to stock_signals_march23.json")