#!/bin/bash
# DayTrader Watcher Startup Script
# Generated: 2026-03-21T05:35:17

echo "=== Starting DayTrader Watcher ==="
echo "Time: $(date)"
echo "Circuit Breaker: GREEN (volatility: 0.45)"
echo "Market Status: OVERNIGHT"
echo ""

# Navigate to daytrader directory
cd /home/sh0ter/.openclaw/workspace/daytrader

# Start the watcher in background with logging
echo "Starting watcher.py..."
nohup python3 watcher.py > logs/watcher_$(date +%Y%m%d_%H%M%S).log 2>&1 &

WATCHER_PID=$!
echo "Watcher started with PID: $WATCHER_PID"
echo "Log file: logs/watcher_$(date +%Y%m%d_%H%M%S).log"
echo ""
echo "To check status: tail -f logs/watcher_$(date +%Y%m%d_%H%M%S).log"
echo "To stop watcher: kill $WATCHER_PID"
echo ""
echo "=== Watcher Startup Complete ==="