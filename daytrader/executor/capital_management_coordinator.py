import json
import os
from datetime import datetime

class CapitalManagementCoordinator:
    def __init__(self):
        self.state_dir = "/home/sh0ter/.openclaw/workspace/daytrader/state"
        self.portfolio_file = os.path.join(self.state_dir, "portfolio.json")
        self.crypto_signals_file = os.path.join(self.state_dir, "crypto_signals.json")
        self.stock_signals_file = os.path.join(self.state_dir, "stock_signals.json")
        self.exit_signals_file = os.path.join(self.state_dir, "exit_signals.json")
        
    def load_json(self, filepath):
        """Safely load JSON file"""
        try:
            with open(filepath, 'r') as f:
                return json.load(f)
        except Exception as e:
            print(f"Error loading {filepath}: {e}")
            return None
    
    def save_json(self, data, filepath):
        """Safely save JSON file"""
        try:
            with open(filepath, 'w') as f:
                json.dump(data, f, indent=2)
            return True
        except Exception as e:
            print(f"Error saving {filepath}: {e}")
            return False
    
    def update_pending_signals(self):
        """Update pending signals to reflect capital constraints"""
        
        # Load all data
        portfolio = self.load_json(self.portfolio_file)
        crypto_signals = self.load_json(self.crypto_signals_file)
        stock_signals = self.load_json(self.stock_signals_file)
        exit_signals = self.load_json(self.exit_signals_file)
        
        if not all([portfolio, crypto_signals, stock_signals, exit_signals]):
            print("ERROR: Could not load all required files")
            return False
        
        cash_available = portfolio.get('cash', 0)
        positions = portfolio.get('positions', [])
        
        # Calculate capital that will be freed up
        exit_value = exit_signals['summary']['total_value_targeted']
        projected_cash = cash_available + exit_value
        
        print(f"Current cash: ${cash_available:.2f}")
        print(f"Projected cash after exits: ${projected_cash:.2f}")
        print(f"Exit signals targeting: ${exit_value:.2f}")
        
        # Combine all pending entry signals
        all_entry_signals = []
        
        # Process crypto signals
        if 'signals' in crypto_signals:
            for signal in crypto_signals['signals']:
                if signal.get('status') == 'PENDING_EXECUTION':
                    signal['asset_class'] = 'crypto'
                    all_entry_signals.append(signal)
        
        # Process stock signals  
        if 'signals' in stock_signals:
            for signal in stock_signals['signals']:
                if signal.get('status') == 'PENDING_EXECUTION':
                    signal['asset_class'] = 'stock'
                    all_entry_signals.append(signal)
        
        # Sort by confidence (highest first)
        all_entry_signals.sort(key=lambda x: x.get('confidence', 0), reverse=True)
        
        print(f"\nTotal pending entry signals: {len(all_entry_signals)}")
        
        # Calculate position sizing for each signal
        max_positions = 10
        current_position_count = len(positions)
        available_slots = max_positions - current_position_count
        
        # Conservative capital allocation: use only 80% of projected cash
        investable_capital = projected_cash * 0.80
        
        print(f"Current positions: {current_position_count}")
        print(f"Available position slots: {available_slots}")
        print(f"Investable capital (80% of projected): ${investable_capital:.2f}")
        
        # Update signal statuses and calculate position sizes
        signals_to_execute = []
        signals_awaiting_capital = []
        capital_allocated = 0
        
        for signal in all_entry_signals:
            # Skip if no more position slots
            if len(signals_to_execute) >= available_slots:
                signal['status'] = 'AWAITING_SLOT'
                signal['reason'] = 'Position limit reached'
                signals_awaiting_capital.append(signal)
                continue
            
            # Calculate position size (max 15% of investable capital per position)
            max_per_position = investable_capital * 0.15
            
            # For crypto, use smaller position sizes (more volatile)
            if signal['asset_class'] == 'crypto':
                position_size = min(max_per_position * 0.7, investable_capital * 0.10)
            else:  # stocks
                position_size = min(max_per_position, investable_capital * 0.12)
            
            # Check if we have enough capital
            if capital_allocated + position_size <= investable_capital:
                signal['status'] = 'READY_FOR_EXECUTION'
                signal['allocated_capital'] = position_size
                signal['priority'] = len(signals_to_execute) + 1
                signals_to_execute.append(signal)
                capital_allocated += position_size
            else:
                signal['status'] = 'AWAITING_CAPITAL'
                signal['reason'] = 'Insufficient capital'
                signals_awaiting_capital.append(signal)
        
        # Update the original signal files
        self._update_signal_file(crypto_signals, signals_to_execute, signals_awaiting_capital, 'crypto')
        self._update_signal_file(stock_signals, signals_to_execute, signals_awaiting_capital, 'stock')
        
        # Generate capital management report
        report = self._generate_capital_report(
            cash_available, exit_value, projected_cash, investable_capital,
            all_entry_signals, signals_to_execute, signals_awaiting_capital,
            current_position_count, available_slots
        )
        
        # Save report
        report_file = os.path.join(self.state_dir, 'capital_management_report.json')
        self.save_json(report, report_file)
        
        print(f"\n=== CAPITAL MANAGEMENT SUMMARY ===")
        print(f"Signals ready for execution: {len(signals_to_execute)}")
        print(f"Signals awaiting capital/slots: {len(signals_awaiting_capital)}")
        print(f"Total capital allocated: ${capital_allocated:.2f}")
        print(f"Capital management report saved to: {report_file}")
        
        return True
    
    def _update_signal_file(self, original_data, signals_to_execute, signals_awaiting_capital, asset_class):
        """Update signal file with new statuses"""
        if 'signals' not in original_data:
            return
        
        # Create lookup for updated signals
        updated_signals = {s['symbol']: s for s in signals_to_execute + signals_awaiting_capital}
        
        # Update original signals
        for signal in original_data['signals']:
            symbol = signal['symbol']
            if symbol in updated_signals:
                updated_signal = updated_signals[symbol]
                signal['status'] = updated_signal['status']
                if 'allocated_capital' in updated_signal:
                    signal['allocated_capital'] = updated_signal['allocated_capital']
                if 'priority' in updated_signal:
                    signal['priority'] = updated_signal['priority']
                if 'reason' in updated_signal:
                    signal['reason'] = updated_signal['reason']
        
        # Update metadata
        original_data['metadata']['last_updated'] = datetime.utcnow().isoformat() + 'Z'
        
        # Save updated file
        filename = self.crypto_signals_file if asset_class == 'crypto' else self.stock_signals_file
        self.save_json(original_data, filename)
    
    def _generate_capital_report(self, cash_available, exit_value, projected_cash, 
                                 investable_capital, all_signals, signals_to_execute, 
                                 signals_awaiting, position_count, available_slots):
        """Generate comprehensive capital management report"""
        
        report = {
            'timestamp': datetime.utcnow().isoformat() + 'Z',
            'summary': {
                'current_cash': cash_available,
                'exit_value_targeted': exit_value,
                'projected_cash': projected_cash,
                'investable_capital': investable_capital,
                'current_positions': position_count,
                'available_slots': available_slots,
                'total_pending_signals': len(all_signals),
                'signals_ready': len(signals_to_execute),
                'signals_awaiting': len(signals_awaiting),
                'capital_allocation_rate': (investable_capital / projected_cash * 100) if projected_cash > 0 else 0
            },
            'execution_plan': {
                'phase_1': {
                    'name': 'Exit Positions',
                    'action': 'Execute 4 exit signals to free up $572.32',
                    'priority': 'IMMEDIATE',
                    'expected_cash': projected_cash
                },
                'phase_2': {
                    'name': 'Enter New Positions',
                    'action': f'Execute {len(signals_to_execute)} highest-confidence signals',
                    'priority': 'AFTER_EXITS',
                    'capital_allocated': sum(s.get('allocated_capital', 0) for s in signals_to_execute)
                }
            },
            'signals_ready_for_execution': [
                {
                    'symbol': s['symbol'],
                    'asset_class': s['asset_class'],
                    'confidence': s['confidence'],
                    'allocated_capital': s.get('allocated_capital', 0),
                    'priority': s.get('priority', 0),
                    'type': s['type']
                } for s in signals_to_execute
            ],
            'signals_awaiting_capital': [
                {
                    'symbol': s['symbol'],
                    'asset_class': s['asset_class'],
                    'confidence': s['confidence'],
                    'status': s['status'],
                    'reason': s.get('reason', 'N/A')
                } for s in signals_awaiting
            ],
            'recommendations': [
                'Execute exit signals immediately to free up capital',
                f'Prioritize top {len(signals_to_execute)} signals by confidence score',
                'Consider increasing position limits if performance warrants',
                'Monitor execution of exit signals before entering new positions',
                'Set stop-losses at -2% for new positions to protect capital'
            ]
        }
        
        return report

if __name__ == "__main__":
    coordinator = CapitalManagementCoordinator()
    success = coordinator.update_pending_signals()
    
    if success:
        print("\nCapital management coordination completed successfully!")
    else:
        print("\nCapital management coordination failed!")