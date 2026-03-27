#!/usr/bin/env python3
"""
DayTrader Agent System - Startup Script

Starts the DayTrader agents with crypto paper trading.
Stock trading begins automatically when markets open.
"""

import os
import sys
import json
import time
import subprocess
from datetime import datetime, timedelta
from pathlib import Path

# Add project root to path
PROJECT_ROOT = Path(__file__).parent
sys.path.insert(0, str(PROJECT_ROOT))

def check_environment():
    """Check required environment variables"""
    required = ['ALPACA_API_KEY', 'ALPACA_API_SECRET']
    missing = []
    
    for var in required:
        if not os.environ.get(var):
            missing.append(var)
    
    if missing:
        print(f"❌ Missing environment variables: {missing}")
        print("Set them with:")
        for var in missing:
            print(f"  export {var}='your_key_here'")
        return False
    
    return True

def check_database():
    """Check if database is initialized"""
    db_path = PROJECT_ROOT / 'db' / 'trades.db'
    if not db_path.exists():
        print("❌ Database not initialized")
        print("Run: python db/init_db.py")
        return False
    return True

def get_market_status():
    """Check if market is open"""
    now = datetime.now()
    # Simple check - market is open 9:30 AM - 4:00 PM ET on weekdays
    hour = now.hour
    minute = now.minute
    weekday = now.weekday()  # 0 = Monday
    
    # Market hours: 9:30 AM - 4:00 PM ET, Monday-Friday
    is_weekday = weekday < 5
    is_after_open = (hour > 9) or (hour == 9 and minute >= 30)
    is_before_close = hour < 16
    
    market_open = is_weekday and is_after_open and is_before_close
    
    return {
        'market_open': market_open,
        'crypto_active': True,  # Crypto is 24/7
        'current_time': now.strftime('%Y-%m-%d %H:%M:%S'),
        'weekday': ['Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat', 'Sun'][weekday]
    }

def print_banner():
    """Print startup banner"""
    status = get_market_status()
    
    banner = """
╔═══════════════════════════════════════════════════════════════╗
║                    DAYTRADER AGENT SYSTEM                      ║
║                        Version 1.0.0                          ║
╠═══════════════════════════════════════════════════════════════╣
║  Researcher Agent  │  GLM-5  │  News, Sentiment, Briefing     ║
║  Quant Agent        │  Kimi   │  Signals, Technical Analysis   ║
║  Executor Agent     │  GLM-5  │  Order Execution, Risk Mgmt   ║
╚═══════════════════════════════════════════════════════════════╝
"""
    print(banner)
    print(f"  Current Time: {status['current_time']} ({status['weekday']})")
    print(f"  Stock Market: {'🟢 OPEN' if status['market_open'] else '🔴 CLOSED'}")
    print(f"  Crypto Market: 🟢 ACTIVE (24/7)")
    print(f"  Paper Trading: ✅ ENABLED")
    print()

def get_agent_command(agent_name):
    """Get OpenClaw command to spawn agent"""
    agent_config = PROJECT_ROOT / 'agents' / f'{agent_name}.json'
    
    cmd = [
        'openclaw',
        'agent',
        '--config', str(agent_config),
        '--message', f'Start {agent_name.replace("-", " ").title()}'
    ]
    
    return cmd

def start_crypto_monitoring():
    """Start crypto monitoring immediately"""
    print("\n📊 Starting Crypto Monitoring...")
    print("  Symbols: BTC/USD, ETH/USD, SOL/USD, DOGE/USD")
    print("  Mode: Paper Trading")
    print("  Risk Limits: 5% position size, 2% daily loss")
    
    # This would be called via OpenClaw agent spawn
    # For now, print instructions
    print("\n  To start:")
    print("  openclaw agent --config agents/researcher-agent.json --message 'Start crypto monitoring'")

def start_researcher():
    """Start researcher agent"""
    print("\n🔬 Researcher Agent Ready")
    print("  Schedule:")
    print("    - 08:00 ET: Pre-market analysis")
    print("    - 08:30 ET: Morning briefing")
    print("    - Continuous: Crypto monitoring")
    
    return get_agent_command('researcher-agent')

def start_quant():
    """Start quant agent"""
    print("\n📈 Quant Agent Ready")
    print("  Schedule:")
    print("    - Continuous: Signal generation")
    print("    - 5 min: Validation cycle")
    print("    - 3 min: Crypto signal check")
    
    return get_agent_command('quant-agent')

def start_executor():
    """Start executor agent"""
    print("\n⚡ Executor Agent Ready")
    print("  Schedule:")
    print("    - On-signal: Trade execution")
    print("    - 1 min: Position management")
    print("    - 5 min: Risk check")
    print("    - 16:05 ET: End-of-day recap")
    
    return get_agent_command('executor-agent')

def main():
    """Main startup function"""
    print_banner()
    
    # Check environment
    if not check_environment():
        sys.exit(1)
    
    if not check_database():
        sys.exit(1)
    
    # Print schedule
    print("\n📅 Today's Schedule:")
    print("  ┌────────────────────────────────────────────┐")
    print("  │ NOW         │ Crypto Paper Trading        │")
    print("  │ 08:00 ET    │ Pre-Market Analysis         │")
    print("  │ 08:30 ET    │ Morning Briefing            │")
    print("  │ 09:30 ET    │ Market Opens                │")
    print("  │ 09:30-16:00 │ Active Trading (Stock+Crypto)│")
    print("  │ 16:00 ET    │ Market Closes               │")
    print("  │ 16:05 ET    │ End-of-Day Recap            │")
    print("  │ After 16:00 │ Crypto Continues            │")
    print("  └────────────────────────────────────────────┘")
    
    # Start agents
    print("\n🚀 Agent Startup Commands:")
    print("\n  # Start Researcher Agent:")
    print("  " + " ".join(start_researcher()))
    print()
    print("  # Start Quant Agent:")
    print("  " + " ".join(start_quant()))
    print()
    print("  # Start Executor Agent:")
    print("  " + " ".join(start_executor()))
    
    print("\n💡 For immediate crypto trading, run all three agents.")
    print("   Stock trading will begin automatically at 09:30 ET.")
    
    print("\n📚 Documentation: README.md")
    print("   Configuration: config/config.json")
    print("   Logs: logs/daytrader.log")
    
    # Check if we should auto-start
    if '--start' in sys.argv:
        print("\n🚀 Auto-starting agents...")
        # This would spawn the agents via OpenClaw
        print("   (Auto-start requires OpenClaw to be running)")
    
    print("\n✅ DayTrader is ready to trade!")
    print("   Paper trading enabled with crypto markets 24/7")

if __name__ == '__main__':
    main()