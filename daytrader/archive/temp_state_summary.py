import json
import os
from datetime import datetime

state_file = "state/current_state.json"

if os.path.exists(state_file):
    with open(state_file, 'r') as f:
        state = json.load(f)
    
    # Get key metrics
    summary = {
        "analysis_stage": state.get("analysis_stage", "unknown"),
        "current_ticker": state.get("current_ticker", "unknown"),
        "tickers_completed": len(state.get("completed_tickers", [])),
        "tickers_remaining": len(state.get("remaining_tickers", [])),
        "total_signals": len(state.get("signals", [])),
        "has_recommendations": "portfolio_recommendations" in state or "final_recommendations" in state
    }
    
    print("=== QUANTITATIVE ANALYSIS SUMMARY ===")
    print(f"Stage: {summary['analysis_stage']}")
    print(f"Current Ticker: {summary['current_ticker']}")
    print(f"Completed: {summary['tickers_completed']} tickers")
    print(f"Remaining: {summary['tickers_remaining']} tickers")
    print(f"Total Signals Found: {summary['total_signals']}")
    print(f"Has Recommendations: {summary['has_recommendations']}")
    
    # If we have signals, show top 5
    if state.get("signals"):
        print("\n=== TOP 5 SIGNALS BY STRENGTH ===")
        sorted_signals = sorted(state["signals"], key=lambda x: x.get("strength", 0), reverse=True)[:5]
        for i, sig in enumerate(sorted_signals, 1):
            print(f"{i}. {sig.get('ticker', 'N/A')} - {sig.get('type', 'N/A')} (Strength: {sig.get('strength', 0):.2f})")
else:
    print("No state file found")