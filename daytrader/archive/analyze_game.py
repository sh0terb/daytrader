#!/usr/bin/env python3
"""
Comprehensive game state analyzer
Saves all results to separate files for easy reading
"""

import json
import os

def read_state_file(filepath):
    """Read a JSON state file"""
    try:
        with open(filepath, 'r') as f:
            return json.load(f)
    except Exception as e:
        return {"error": str(e)}

def analyze_game():
    """Main analysis function"""
    results = {}
    
    # Read current state
    current_state = read_state_file('state/current_state.json')
    results['current_state'] = current_state
    
    # Read watchlist if exists
    if os.path.exists('active_watchlist.json'):
        watchlist = read_state_file('active_watchlist.json')
        results['watchlist'] = watchlist
    
    # Analyze current phase
    phase_info = {}
    if 'current_state' in results and 'error' not in results['current_state']:
        state = results['current_state']
        phase_info['turn'] = state.get('turn', 'unknown')
        phase_info['phase'] = state.get('phase', 'unknown')
        phase_info['season'] = state.get('season', 'unknown')
        phase_info['year'] = state.get('year', 'unknown')
        phase_info['active_player'] = state.get('active_player', 'unknown')
        phase_info['is_complete'] = state.get('is_complete', False)
    
    results['phase_info'] = phase_info
    
    return results

def main():
    # Run analysis
    analysis = analyze_game()
    
    # Save main results
    with open('analysis_results.json', 'w') as f:
        json.dump(analysis, f, indent=2)
    
    # Save phase summary as text
    with open('phase_summary.txt', 'w') as f:
        f.write("=== GAME PHASE SUMMARY ===\n\n")
        if 'phase_info' in analysis:
            pi = analysis['phase_info']
            f.write(f"Turn: {pi.get('turn', 'unknown')}\n")
            f.write(f"Phase: {pi.get('phase', 'unknown')}\n")
            f.write(f"Season: {pi.get('season', 'unknown')}\n")
            f.write(f"Year: {pi.get('year', 'unknown')}\n")
            f.write(f"Active Player: {pi.get('active_player', 'unknown')}\n")
            f.write(f"Is Complete: {pi.get('is_complete', False)}\n")
        
        # Add current state details
        if 'current_state' in analysis and 'error' not in analysis['current_state']:
            state = analysis['current_state']
            f.write("\n=== CURRENT STATE DETAILS ===\n\n")
            
            # Players
            if 'players' in state:
                f.write("Players:\n")
                for player in state['players']:
                    f.write(f"  - {player}\n")
            
            # Units
            if 'units' in state:
                f.write("\nUnits:\n")
                for player, units in state['units'].items():
                    f.write(f"  {player}: {len(units)} units\n")
                    for unit in units:
                        f.write(f"    - {unit}\n")
            
            # Supply centers
            if 'supply_centers' in state:
                f.write("\nSupply Centers:\n")
                for player, centers in state['supply_centers'].items():
                    f.write(f"  {player}: {len(centers)} centers - {centers}\n")
    
    print("Analysis complete! Results saved to:")
    print("  - analysis_results.json")
    print("  - phase_summary.txt")

if __name__ == "__main__":
    main()