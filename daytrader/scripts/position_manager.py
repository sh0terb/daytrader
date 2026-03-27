#!/home/sh0ter/.openclaw/workspace/daytrader/venv/bin/python3
"""
Position Manager - Dynamic position sizing and trailing stops
Manages positions based on parabolic momentum and trailing stops.
"""

import os
import sys
import json
from datetime import datetime, timezone
from pathlib import Path
from dotenv import load_dotenv

load_dotenv('/home/sh0ter/.openclaw/workspace/daytrader/.env')

from alpaca.trading.client import TradingClient
from alpaca.trading.requests import MarketOrderRequest, TrailingStopOrderRequest
from alpaca.trading.enums import OrderSide, TimeInForce

STATE_DIR = Path('/home/sh0ter/.openclaw/workspace/daytrader/state')

class PositionManager:
    def __init__(self):
        self.client = TradingClient(
            os.getenv('ALPACA_API_KEY'),
            os.getenv('ALPACA_SECRET_KEY'),
            paper=True
        )
        self.positions = {}
        self.equity = 0
        self.cash = 0
        self.tp_targets = {}  # Store take-profit targets from signals
        
    def load_take_profit_targets(self):
        """Load take-profit targets from signal files."""
        self.tp_targets = {}
        
        # Check quant_signals.json for TP targets
        quant_path = STATE_DIR / 'quant_signals.json'
        if quant_path.exists():
            try:
                data = json.loads(quant_path.read_text())
                signals_data = data.get('signals', {})
                # Handle nested structure
                if isinstance(signals_data, dict):
                    for category in signals_data.values():
                        if isinstance(category, list):
                            for sig in category:
                                if isinstance(sig, dict) and sig.get('instrument') and sig.get('take_profit'):
                                    symbol = sig['instrument'].replace('/', '').replace('USD', 'USD')
                                    self.tp_targets[symbol] = {
                                        'tp_price': float(sig.get('take_profit', 0)),
                                        'entry_price': float(sig.get('entry_price', 0)),
                                        'stop_loss': float(sig.get('stop_loss', 0)),
                                        'signal_id': sig.get('signal_id', ''),
                                        'status': sig.get('status', 'ACTIVE')
                                    }
                elif isinstance(signals_data, list):
                    for sig in signals_data:
                        if isinstance(sig, dict) and sig.get('instrument') and sig.get('take_profit'):
                            symbol = sig['instrument'].replace('/', '').replace('USD', 'USD')
                            self.tp_targets[symbol] = {
                                'tp_price': float(sig.get('take_profit', 0)),
                                'entry_price': float(sig.get('entry_price', 0)),
                                'stop_loss': float(sig.get('stop_loss', 0)),
                                'signal_id': sig.get('signal_id', ''),
                                'status': sig.get('status', 'ACTIVE')
                            }
            except (json.JSONDecodeError, ValueError) as e:
                print(f"Warning: Could not parse quant_signals.json: {e}")
        
        # Check crypto_signals.json for TP targets
        crypto_path = STATE_DIR / 'crypto_signals.json'
        if crypto_path.exists():
            try:
                data = json.loads(crypto_path.read_text())
                signals_list = []
                if isinstance(data, dict):
                    signals_list = data.get('signals', data.get('new_signals', []))
                elif isinstance(data, list):
                    signals_list = data
                
                for sig in signals_list:
                    if isinstance(sig, dict) and sig.get('instrument') and sig.get('take_profit'):
                        symbol = sig['instrument'].replace('/', '').replace('USD', 'USD')
                        self.tp_targets[symbol] = {
                            'tp_price': float(sig.get('take_profit', 0)),
                            'entry_price': float(sig.get('entry_price', 0)),
                            'stop_loss': float(sig.get('stop_loss', 0)),
                            'signal_id': sig.get('signal_id', ''),
                            'status': sig.get('status', 'ACTIVE')
                        }
            except (json.JSONDecodeError, ValueError) as e:
                print(f"Warning: Could not parse crypto_signals.json: {e}")
        
        return self.tp_targets
        
    def sync(self):
        """Sync positions from Alpaca."""
        account = self.client.get_account()
        self.equity = float(account.equity)
        self.cash = float(account.cash)
        
        positions = self.client.get_all_positions()
        self.positions = {}
        for pos in positions:
            symbol = pos.symbol.replace('/', '')
            self.positions[symbol] = {
                'symbol': symbol,
                'qty': float(pos.qty),
                'avg_price': float(pos.avg_entry_price),
                'current_price': float(pos.current_price),
                'market_value': float(pos.market_value),
                'unrealized_pnl': float(pos.unrealized_pl),
                'unrealized_pnl_pct': float(pos.unrealized_plpc) * 100,
                'cost_basis': float(pos.cost_basis)
            }
        return self.positions
    
    def get_position_status(self, symbol: str) -> dict:
        """Get position status with trailing stop recommendation."""
        if symbol not in self.positions:
            return {'status': 'NO_POSITION'}
        
        pos = self.positions[symbol]
        pnl_pct = pos['unrealized_pnl_pct']
        
        # Determine status
        if pnl_pct >= 20:
            status = 'PARABOLIC'
            action = 'TRAIL_STOP_10'
            stop_distance = 10
        elif pnl_pct >= 10:
            status = 'STRONG_WIN'
            action = 'TRAIL_STOP_5'
            stop_distance = 5
        elif pnl_pct >= 5:
            status = 'WINNING'
            action = 'CONSIDER_ADD'
            stop_distance = 3
        elif pnl_pct >= 3:
            status = 'SMALL_WIN'
            action = 'HOLD_OR_ADD'
            stop_distance = 2
        elif pnl_pct >= 0:
            status = 'FLAT'
            action = 'HOLD'
            stop_distance = None
        elif pnl_pct >= -3:
            status = 'SMALL_LOSS'
            action = 'MONITOR'
            stop_distance = None
        elif pnl_pct >= -5:
            status = 'LOSS'
            action = 'CONSIDER_EXIT'
            stop_distance = None
        else:
            status = 'STOP_LOSS'
            action = 'EXIT_NOW'
            stop_distance = None
        
        return {
            'status': status,
            'action': action,
            'pnl_pct': pnl_pct,
            'stop_distance': stop_distance,
            'position': pos
        }
    
    def generate_signals(self) -> list:
        """Generate position management signals based on current state."""
        signals = []
        
        for symbol, pos in self.positions.items():
            status = self.get_position_status(symbol)
            
            if status['action'] == 'EXIT_NOW':
                # Stop loss hit
                signals.append({
                    'signal_id': f"SIG-{symbol}-SL-{datetime.now().strftime('%Y%m%d%H%M%S')}",
                    'instrument': symbol,
                    'direction': 'EXIT_STOP_LOSS',
                    'confidence': 95,
                    'status': 'EXECUTE_NOW',
                    'reason': f"Stop loss hit: {pos['unrealized_pnl_pct']:.1f}% loss",
                    'position': pos
                })
            
            elif status['action'] == 'CONSIDER_EXIT':
                # Close to stop loss
                signals.append({
                    'signal_id': f"SIG-{symbol}-WARN-{datetime.now().strftime('%Y%m%d%H%M%S')}",
                    'instrument': symbol,
                    'direction': 'WARNING',
                    'confidence': 80,
                    'status': 'ALERT',
                    'reason': f"Position at {pos['unrealized_pnl_pct']:.1f}%, close to stop",
                    'position': pos
                })
            
            elif status['action'] == 'CONSIDER_ADD':
                # Winning, consider adding
                if self.cash >= 10:  # Can afford another position
                    signals.append({
                        'signal_id': f"SIG-{symbol}-ADD-{datetime.now().strftime('%Y%m%d%H%M%S')}",
                        'instrument': symbol,
                        'direction': 'ADD_TO_WINNER',
                        'confidence': 75,
                        'status': 'NEW',
                        'entry_price': pos['current_price'],
                        'stop_loss': pos['current_price'] * 0.97,
                        'take_profit': pos['current_price'] * 1.05,
                        'reason': f"Winner at +{pos['unrealized_pnl_pct']:.1f}%, scale in",
                        'position': pos
                    })
            
            elif status['action'] == 'TRAIL_STOP_5':
                # Trail stop at 5% below peak
                trailing_stop = pos['current_price'] * 0.95
                signals.append({
                    'signal_id': f"SIG-{symbol}-TRAIL-{datetime.now().strftime('%Y%m%d%H%M%S')}",
                    'instrument': symbol,
                    'direction': 'SET_TRAILING_STOP',
                    'confidence': 90,
                    'status': 'EXECUTE_NOW',
                    'stop_price': trailing_stop,
                    'reason': f"Strong winner at +{pos['unrealized_pnl_pct']:.1f}%, trail 5%",
                    'position': pos
                })
            
            elif status['action'] == 'TRAIL_STOP_10':
                # Parabolic - trail at 10%
                trailing_stop = pos['current_price'] * 0.90
                signals.append({
                    'signal_id': f"SIG-{symbol}-PARABOLIC-{datetime.now().strftime('%Y%m%d%H%M%S')}",
                    'instrument': symbol,
                    'direction': 'SET_TRAILING_STOP',
                    'confidence': 95,
                    'status': 'EXECUTE_NOW',
                    'stop_price': trailing_stop,
                    'reason': f"PARABOLIC at +{pos['unrealized_pnl_pct']:.1f}%, let it run!",
                    'position': pos
                })
        
        return signals
    
    def check_parabolic(self) -> list:
        """Check all positions for parabolic momentum."""
        parabolic_positions = []
        
        for symbol, pos in self.positions.items():
            pnl_pct = pos['unrealized_pnl_pct']
            
            if pnl_pct >= 10:
                parabolic_positions.append({
                    'symbol': symbol,
                    'pnl_pct': pnl_pct,
                    'market_value': pos['market_value'],
                    'current_price': pos['current_price'],
                    'recommendation': 'RIDE' if pnl_pct >= 20 else 'TRAIL_STOP'
                })
        
        return parabolic_positions
    
    def check_take_profit_hits(self) -> list:
        """Check if any positions have hit their take-profit targets."""
        tp_signals = []
        
        for symbol, pos in self.positions.items():
            # Check if we have a TP target for this position
            if symbol not in self.tp_targets:
                continue
            
            tp_data = self.tp_targets[symbol]
            tp_price = tp_data.get('tp_price', 0)
            entry_price = tp_data.get('entry_price', pos['avg_price'])
            current_price = pos['current_price']
            pnl_pct = pos['unrealized_pnl_pct']
            
            # Skip if TP target is not set or is 0
            if tp_price <= 0:
                continue
            
            # Calculate distance to TP
            tp_pct = ((tp_price - entry_price) / entry_price) * 100 if entry_price > 0 else 0
            distance_to_tp_pct = ((tp_price - current_price) / current_price) * 100 if current_price > 0 else 0
            
            # Check if position has hit or exceeded TP
            # TP is hit when current_price >= tp_price for LONG, or current_price <= tp_price for SHORT
            if current_price >= tp_price:
                # TAKE PROFIT HIT!
                tp_signals.append({
                    'signal_id': f"SIG-{symbol}-TP1-{datetime.now().strftime('%Y%m%d%H%M%S')}",
                    'instrument': symbol,
                    'direction': 'TAKE_PROFIT_HIT',
                    'confidence': 95,
                    'status': 'EXECUTE_NOW',
                    'current_price': current_price,
                    'tp_target': tp_price,
                    'pnl_pct': pnl_pct,
                    'position': pos,
                    'reason': f"TAKE PROFIT HIT! {symbol} at ${current_price:.4f}, TP target ${tp_price:.4f} (entry ${entry_price:.4f}). P&L: +{pnl_pct:.2f}%",
                    'action': f"SELL 50% at ${current_price:.4f}, move stop to breakeven",
                    'original_signal_id': tp_data.get('signal_id', '')
                })
            elif distance_to_tp_pct <= 2 and pnl_pct >= 3:
                # Within 2% of TP target - ALERT
                tp_signals.append({
                    'signal_id': f"SIG-{symbol}-TP-NEAR-{datetime.now().strftime('%Y%m%d%H%M%S')}",
                    'instrument': symbol,
                    'direction': 'TP_APPROACHING',
                    'confidence': 85,
                    'status': 'ALERT',
                    'current_price': current_price,
                    'tp_target': tp_price,
                    'distance_to_tp': distance_to_tp_pct,
                    'pnl_pct': pnl_pct,
                    'position': pos,
                    'reason': f"{symbol} within {distance_to_tp_pct:.2f}% of TP target ${tp_price:.4f}. Current: ${current_price:.4f}, P&L: +{pnl_pct:.2f}%",
                    'action': "Prepare for partial exit at TP hit"
                })
        
        return tp_signals


def main():
    pm = PositionManager()
    pm.sync()
    pm.load_take_profit_targets()  # Load TP targets from signal files
    
    print(f"\n=== POSITION STATUS ===")
    print(f"Equity: ${pm.equity:.2f}")
    print(f"Cash: ${pm.cash:.2f}")
    print(f"Deployed: ${pm.equity - pm.cash:.2f}")
    print()
    
    # Show TP targets if available
    if pm.tp_targets:
        print("=== TAKE-PROFIT TARGETS ===")
        for symbol, tp_data in pm.tp_targets.items():
            if symbol in pm.positions:
                pos = pm.positions[symbol]
                current = pos['current_price']
                tp = tp_data['tp_price']
                distance = ((tp - current) / current) * 100 if current > 0 else 0
                print(f"{symbol}: TP ${tp:.4f} | Current ${current:.4f} | Distance: {distance:+.2f}%")
        print()
    
    for symbol, pos in pm.positions.items():
        status = pm.get_position_status(symbol)
        print(f"{symbol}: {status['status']} | +{pos['unrealized_pnl_pct']:.2f}% | ${pos['market_value']:.2f}")
        print(f"  Action: {status['action']}")
        if status.get('stop_distance'):
            print(f"  Trailing Stop: {status['stop_distance']}% below peak")
        print()
    
    # Check for parabolic
    parabolic = pm.check_parabolic()
    if parabolic:
        print("=== PARABOLIC POSITIONS ===")
        for p in parabolic:
            print(f"🚀 {p['symbol']}: +{p['pnl_pct']:.2f}% | ${p['market_value']:.2f} | {p['recommendation']}")
        print()
    
    # Check for take-profit hits
    tp_hits = pm.check_take_profit_hits()
    if tp_hits:
        print("=== TAKE-PROFIT SIGNALS ===")
        for sig in tp_hits:
            print(f"🎯 {sig['signal_id']}: {sig['direction']} {sig['instrument']}")
            print(f"   Reason: {sig['reason']}")
            print(f"   Action: {sig['action']}")
        print()
    
    # Generate signals
    signals = pm.generate_signals()
    
    # Add TP signals to the output
    all_signals = signals + tp_hits
    
    if all_signals:
        print("=== SIGNALS ===")
        for sig in all_signals:
            print(f"{sig['signal_id']}: {sig['direction']} {sig['instrument']} ({sig['confidence']}%)")
            print(f"  Reason: {sig['reason']}")
        print()
        
        # Write signals to state file
        state = {
            'timestamp': datetime.now(timezone.utc).isoformat(),
            'signals': all_signals,
            'tp_targets': pm.tp_targets,
            'positions': {s: pm.get_position_status(s) for s in pm.positions}
        }
        
        state_file = STATE_DIR / 'position_signals.json'
        state_file.write_text(json.dumps(state, indent=2, default=str))
        print(f"Signals written to {state_file}")


if __name__ == '__main__':
    main()