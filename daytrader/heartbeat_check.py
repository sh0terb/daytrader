#!/usr/bin/env python3
"""
Lightweight heartbeat check for daytrader system
"""
import json
import sys
from datetime import datetime

def check_system_status():
    """Check key system components"""
    status = {
        'healthy': True,
        'issues': [],
        'signals_pending': 0,
        'portfolio_compliant': True,
        'circuit_breaker_ok': True
    }
    
    try:
        # Check crypto signals
        with open('state/crypto_signals.json', 'r') as f:
            crypto_signals = json.load(f)
        
        new_crypto = [s for s in crypto_signals if s.get('status') == 'NEW']
        status['signals_pending'] = len(new_crypto)
        
        if status['signals_pending'] > 0:
            print(f"⚠️  {status['signals_pending']} pending crypto signal(s):")
            for sig in new_crypto:
                print(f"   - {sig['symbol']}: {sig['side']} {sig['quantity']} ({sig['signal_type']})")
        
    except Exception as e:
        print(f"❌ Error reading crypto signals: {e}")
        status['healthy'] = False
        status['issues'].append(f"Crypto signals error: {e}")
    
    try:
        # Check portfolio
        with open('state/portfolio.json', 'r') as f:
            port = json.load(f)
        
        total_positions = len(port.get('positions', []))
        total_weight = sum(p.get('weight', 0) for p in port.get('positions', []))
        
        print(f"📊 Portfolio: {total_positions}/10 positions, {total_weight:.1f}% invested")
        print(f"💰 Cash: ${port.get('cash', 0):.2f}")
        print(f"📈 PnL: {port.get('daily_pnl_pct', 0):.2f}%")
        
        if total_positions > 10:
            status['portfolio_compliant'] = False
            status['issues'].append(f"Too many positions: {total_positions}/10")
            
    except Exception as e:
        print(f"❌ Error reading portfolio: {e}")
        status['healthy'] = False
        status['issues'].append(f"Portfolio error: {e}")
    
    try:
        # Check circuit breaker
        with open('state/circuit_breaker.json', 'r') as f:
            cb = json.load(f)
        
        cb_status = cb.get('status', 'UNKNOWN')
        print(f"🚦 Circuit breaker: {cb_status}")
        
        if cb_status != 'GREEN':
            status['circuit_breaker_ok'] = False
            status['issues'].append(f"Circuit breaker: {cb_status}")
            
    except Exception as e:
        print(f"❌ Error reading circuit breaker: {e}")
        status['healthy'] = False
        status['issues'].append(f"Circuit breaker error: {e}")
    
    # Summary
    print("\n" + "="*50)
    if status['healthy'] and not status['issues']:
        print("✅ SYSTEM HEALTHY - All checks passed")
    else:
        print("⚠️  ISSUES DETECTED:")
        for issue in status['issues']:
            print(f"   - {issue}")
    
    return status

if __name__ == '__main__':
    check_system_status()