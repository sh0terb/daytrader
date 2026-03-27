#!/usr/bin/env python3
"""
Execution Coordinator - Final Trade Execution
Coordinates the actual execution of trades based on capital management decisions
"""

import json
import os
import sys
import time
from datetime import datetime
from typing import Dict, List, Any

# Add executor directory to path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from order_manager import OrderManager
from risk_manager import RiskManager
from trade_logger import TradeLogger

class ExecutionCoordinator:
    def __init__(self):
        self.state_dir = "/home/sh0ter/.openclaw/workspace/daytrader/state"
        self.portfolio_file = os.path.join(self.state_dir, "portfolio.json")
        self.capital_report_file = os.path.join(self.state_dir, "capital_management_report.json")
        self.exit_signals_file = os.path.join(self.state_dir, "exit_signals.json")
        
        # Initialize managers
        self.order_manager = OrderManager()
        self.risk_manager = RiskManager()
        self.trade_logger = TradeLogger()
        
        # Execution tracking
        self.execution_log = []
        self.failed_trades = []
        
    def load_json(self, filepath: str) -> Dict:
        """Load JSON file with error handling"""
        try:
            if os.path.exists(filepath):
                with open(filepath, 'r') as f:
                    return json.load(f)
            return {}
        except Exception as e:
            print(f"Error loading {filepath}: {e}")
            return {}
    
    def save_json(self, data: Dict, filepath: str):
        """Save data to JSON file"""
        try:
            with open(filepath, 'w') as f:
                json.dump(data, f, indent=2)
            print(f"Saved: {filepath}")
        except Exception as e:
            print(f"Error saving {filepath}: {e}")
    
    def execute_exit_signals(self) -> bool:
        """Execute all pending exit signals"""
        print("\n=== PHASE 1: EXECUTING EXIT SIGNALS ===")
        
        exit_signals = self.load_json(self.exit_signals_file)
        if not exit_signals:
            print("No exit signals found")
            return True
        
        portfolio = self.load_json(self.portfolio_file)
        if not portfolio:
            print("No portfolio found")
            return False
        
        executed_exits = 0
        failed_exits = 0
        
        for signal in exit_signals:
            symbol = signal.get('symbol')
            action = signal.get('action')  # SELL or COVER
            quantity = signal.get('quantity', 0)
            reason = signal.get('reason', '')
            
            if not symbol or not action or quantity <= 0:
                print(f"Invalid exit signal: {signal}")
                failed_exits += 1
                continue
            
            # Find position in portfolio
            position = None
            for pos in portfolio.get('positions', []):
                if pos.get('symbol') == symbol:
                    position = pos
                    break
            
            if not position:
                print(f"No position found for {symbol}")
                failed_exits += 1
                continue
            
            # Validate exit action matches position
            position_type = position.get('type', 'LONG')
            if action == 'SELL' and position_type != 'LONG':
                print(f"Mismatch: {symbol} is {position_type}, cannot SELL")
                failed_exits += 1
                continue
            elif action == 'COVER' and position_type != 'SHORT':
                print(f"Mismatch: {symbol} is {position_type}, cannot COVER")
                failed_exits += 1
                continue
            
            print(f"\nExecuting exit: {action} {quantity} {symbol} - {reason}")
            
            # Execute the exit
            success = self.order_manager.execute_trade(
                symbol=symbol,
                action=action,
                quantity=quantity,
                order_type='MARKET'
            )
            
            if success:
                executed_exits += 1
                log_entry = {
                    'timestamp': datetime.now().isoformat(),
                    'symbol': symbol,
                    'action': action,
                    'quantity': quantity,
                    'reason': reason,
                    'status': 'EXECUTED'
                }
                self.execution_log.append(log_entry)
                self.trade_logger.log_exit(position, reason)
                print(f"✓ Exit executed: {symbol}")
            else:
                failed_exits += 1
                log_entry = {
                    'timestamp': datetime.now().isoformat(),
                    'symbol': symbol,
                    'action': action,
                    'quantity': quantity,
                    'reason': reason,
                    'status': 'FAILED'
                }
                self.failed_trades.append(log_entry)
                print(f"✗ Exit failed: {symbol}")
            
            # Brief pause between trades
            time.sleep(1)
        
        print(f"\nExit Summary: {executed_exits} executed, {failed_exits} failed")
        return failed_exits == 0
    
    def execute_entry_signals(self) -> bool:
        """Execute entry signals based on capital management report"""
        print("\n=== PHASE 2: EXECUTING ENTRY SIGNALS ===")
        
        capital_report = self.load_json(self.capital_report_file)
        if not capital_report:
            print("No capital management report found")
            return False
        
        signals_ready = capital_report.get('signals_ready_for_execution', [])
        if not signals_ready:
            print("No signals ready for execution")
            return True
        
        executed_entries = 0
        failed_entries = 0
        
        for signal in signals_ready:
            symbol = signal.get('symbol')
            asset_class = signal.get('asset_class')
            signal_type = signal.get('type', 'BUY')
            allocated_capital = signal.get('allocated_capital', 0)
            confidence = signal.get('confidence', 0)
            
            if not symbol or allocated_capital <= 0:
                print(f"Invalid entry signal: {signal}")
                failed_entries += 1
                continue
            
            # Apply risk management checks
            if not self.risk_manager.check_position_limit(symbol):
                print(f"Position limit exceeded for {symbol}")
                failed_entries += 1
                continue
            
            if not self.risk_manager.check_daily_loss_limit(allocated_capital):
                print(f"Daily loss limit would be exceeded by {symbol}")
                failed_entries += 1
                continue
            
            # Calculate position size
            position_size = self.risk_manager.calculate_position_size(
                symbol=symbol,
                capital=allocated_capital,
                confidence=confidence
            )
            
            if position_size <= 0:
                print(f"Invalid position size for {symbol}")
                failed_entries += 1
                continue
            
            print(f"\nExecuting entry: {signal_type} {symbol}")
            print(f"  Capital: ${allocated_capital:.2f}")
            print(f"  Position size: {position_size}")
            print(f"  Confidence: {confidence}")
            print(f"  Asset class: {asset_class}")
            
            # Execute the entry
            success = self.order_manager.execute_trade(
                symbol=symbol,
                action=signal_type,
                quantity=position_size,
                order_type='MARKET'
            )
            
            if success:
                executed_entries += 1
                log_entry = {
                    'timestamp': datetime.now().isoformat(),
                    'symbol': symbol,
                    'action': signal_type,
                    'quantity': position_size,
                    'capital': allocated_capital,
                    'confidence': confidence,
                    'asset_class': asset_class,
                    'status': 'EXECUTED'
                }
                self.execution_log.append(log_entry)
                
                # Log the new position
                new_position = {
                    'symbol': symbol,
                    'quantity': position_size,
                    'type': 'LONG' if signal_type == 'BUY' else 'SHORT',
                    'entry_price': self.order_manager.get_last_price(symbol),
                    'capital_allocated': allocated_capital,
                    'confidence': confidence
                }
                self.trade_logger.log_entry(new_position)
                
                print(f"✓ Entry executed: {symbol}")
            else:
                failed_entries += 1
                log_entry = {
                    'timestamp': datetime.now().isoformat(),
                    'symbol': symbol,
                    'action': signal_type,
                    'quantity': position_size,
                    'capital': allocated_capital,
                    'confidence': confidence,
                    'asset_class': asset_class,
                    'status': 'FAILED'
                }
                self.failed_trades.append(log_entry)
                print(f"✗ Entry failed: {symbol}")
            
            # Brief pause between trades
            time.sleep(1)
        
        print(f"\nEntry Summary: {executed_entries} executed, {failed_entries} failed")
        return failed_entries == 0
    
    def generate_execution_report(self):
        """Generate comprehensive execution report"""
        print("\n=== GENERATING EXECUTION REPORT ===")
        
        report = {
            'timestamp': datetime.now().isoformat(),
            'summary': {
                'total_trades_attempted': len(self.execution_log) + len(self.failed_trades),
                'trades_executed': len(self.execution_log),
                'trades_failed': len(self.failed_trades),
                'success_rate': len(self.execution_log) / max(len(self.execution_log) + len(self.failed_trades), 1)
            },
            'executed_trades': self.execution_log,
            'failed_trades': self.failed_trades,
            'recommendations': []
        }
        
        # Add recommendations based on results
        if len(self.failed_trades) > 0:
            report['recommendations'].append("Review failed trades and retry if appropriate")
        
        if len(self.execution_log) > 0:
            report['recommendations'].append("Monitor executed positions and set stop-losses")
            report['recommendations'].append("Update portfolio state with new positions")
        
        # Save report
        report_file = os.path.join(self.state_dir, 'execution_report.json')
        self.save_json(report, report_file)
        
        # Print summary
        print(f"\nExecution Summary:")
        print(f"  Total trades: {report['summary']['total_trades_attempted']}")
        print(f"  Executed: {report['summary']['trades_executed']}")
        print(f"  Failed: {report['summary']['trades_failed']}")
        print(f"  Success rate: {report['summary']['success_rate']:.1%}")
        
        return report
    
    def run(self):
        """Main execution workflow"""
        print("🚀 Starting Execution Coordinator")
        print("=" * 50)
        
        # Phase 1: Execute exits
        exits_success = self.execute_exit_signals()
        
        # Brief pause before entries
        if exits_success and len(self.execution_log) > 0:
            print("\nWaiting 5 seconds for exit settlements...")
            time.sleep(5)
        
        # Phase 2: Execute entries
        entries_success = self.execute_entry_signals()
        
        # Generate final report
        report = self.generate_execution_report()
        
        # Final status
        print("\n" + "=" * 50)
        if exits_success and entries_success:
            print("✅ Execution completed successfully")
            return True
        else:
            print("⚠️  Execution completed with some failures")
            return False

if __name__ == "__main__":
    coordinator = ExecutionCoordinator()
    success = coordinator.run()
    sys.exit(0 if success else 1)