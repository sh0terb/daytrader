import json
import os
from datetime import datetime

class ExitSignalGenerator:
    def __init__(self):
        self.state_dir = "/home/sh0ter/.openclaw/workspace/daytrader/state"
        self.portfolio_file = os.path.join(self.state_dir, "portfolio.json")
        
    def load_portfolio(self):
        """Load current portfolio state"""
        try:
            with open(self.portfolio_file, 'r') as f:
                return json.load(f)
        except Exception as e:
            print(f"Error loading portfolio: {e}")
            return None
    
    def generate_exit_signals(self):
        """Generate exit signals for positions to free up capital"""
        portfolio = self.load_portfolio()
        if not portfolio:
            return None
        
        positions = portfolio.get('positions', [])
        if not positions:
            print("No positions to generate exit signals for")
            return None
        
        exit_signals = []
        timestamp = datetime.utcnow().isoformat() + 'Z'
        
        # Sort positions by priority for exit (worst performers, smallest positions first)
        positions_sorted = sorted(positions, key=lambda x: (
            x.get('unrealized_pnl', 0),  # Worst P&L first
            -x.get('position_value', 0)   # Then smallest positions (descending sort)
        ))
        
        # Target: Free up ~$500-600 for new signals
        target_exit_value = 500.0
        current_exit_value = 0.0
        
        for position in positions_sorted:
            if current_exit_value >= target_exit_value:
                break
                
            symbol = position['symbol']
            current_price = position['current_price']
            entry_price = position['entry_price']
            unrealized_pnl = position.get('unrealized_pnl', 0)
            unrealized_pnl_pct = position.get('unrealized_pnl_pct', 0)
            position_value = position.get('position_value', 0)
            
            # Skip if position is too small (<$10)
            if position_value < 10.0:
                continue
            
            # Generate exit rationale
            if unrealized_pnl_pct < -0.02:  # Down more than 2%
                rationale = f"Stop loss - Down {unrealized_pnl_pct*100:.1f}%. Cutting losses on underperforming position."
                confidence = 0.85
            elif unrealized_pnl_pct > 0.02:  # Up more than 2%
                rationale = f"Profit taking - Up {unrealized_pnl_pct*100:.1f}%. Securing gains to redeploy capital."
                confidence = 0.80
            else:  # Flat or small loss/profit
                rationale = f"Capital reallocation - Flat position ({unrealized_pnl_pct*100:.1f}%). Freeing up funds for higher conviction opportunities."
                confidence = 0.75
            
            exit_signal = {
                'symbol': symbol,
                'type': 'SELL',
                'confidence': confidence,
                'position_size': 1.0,  # Exit full position
                'current_price': current_price,
                'target_price': current_price * 0.98,  # Slight discount for quick fill
                'stop_price': current_price * 1.02,    # Stop if it goes up
                'unrealized_pnl': unrealized_pnl,
                'unrealized_pnl_pct': unrealized_pnl_pct,
                'position_value': position_value,
                'rationale': rationale,
                'timeframe': 'immediate',
                'priority': 1,
                'status': 'PENDING_EXECUTION',
                'generated_at': timestamp
            }
            
            exit_signals.append(exit_signal)
            current_exit_value += position_value
            
            print(f"Generated exit signal for {symbol}: {rationale}")
        
        # Save exit signals
        exit_data = {
            'timestamp': timestamp,
            'exit_signals': exit_signals,
            'summary': {
                'total_signals': len(exit_signals),
                'total_value_targeted': current_exit_value,
                'reason': 'Capital allocation - Free up funds for 14 pending entry signals'
            }
        }
        
        exit_file = os.path.join(self.state_dir, 'exit_signals.json')
        with open(exit_file, 'w') as f:
            json.dump(exit_data, f, indent=2)
        
        print(f"\nGenerated {len(exit_signals)} exit signals to free up ${current_exit_value:.2f}")
        return exit_data

if __name__ == "__main__":
    generator = ExitSignalGenerator()
    result = generator.generate_exit_signals()
    
    if result:
        print("\n=== EXIT SIGNALS GENERATED ===")
        for signal in result['exit_signals']:
            print(f"\n{signal['symbol']}:")
            print(f"  Action: {signal['type']}")
            print(f"  Confidence: {signal['confidence']:.2f}")
            print(f"  Current P&L: {signal['unrealized_pnl']:.2f} ({signal['unrealized_pnl_pct']*100:.1f}%)")
            print(f"  Rationale: {signal['rationale']}")
    else:
        print("Failed to generate exit signals")