#!/usr/bin/env python3
"""Final consolidated state report generator"""

import json
import os
from datetime import datetime

# Configuration
STATE_FILE = "current_state.json"
WATCHLIST_FILE = "active_watchlist.json"
NEWS_FILE = "news_feed.json"
OUTPUT_FILE = "final_report.md"

def load_json(filepath, default=None):
    """Load JSON file safely"""
    try:
        if os.path.exists(filepath):
            with open(filepath, 'r') as f:
                return json.load(f)
    except Exception as e:
        print(f"Error loading {filepath}: {e}")
    return default or {}

def generate_report():
    """Generate the final report"""
    
    # Load all state files
    current_state = load_json(STATE_FILE, {})
    watchlist = load_json(WATCHLIST_FILE, {"watchlist": []})
    news_feed = load_json(NEWS_FILE, {"articles": [], "last_updated": None})
    
    # Build report
    report = []
    report.append("# Final State Report")
    report.append(f"\n**Report Time:** {datetime.now().isoformat()}\n")
    
    # Add current state
    report.append("\n## Current State")
    report.append(f"```json\n{json.dumps(current_state, indent=2)}\n```\n")
    
    # Add watchlist info
    report.append("\n## Active Watchlist")
    watchlist_items = watchlist.get("watchlist", [])
    report.append(f"**Total Items:** {len(watchlist_items)}\n")
    
    if watchlist_items:
        report.append("| ID | Type | Name | Status | Notes |")
        report.append("|-----|------|------|--------|-------|")
        for item in watchlist_items:
            report.append(f"| {item.get('id', 'N/A')} | {item.get('type', 'N/A')} | {item.get('name', 'N/A')} | {item.get('status', 'N/A')} | {item.get('notes', 'N/A')} |")
    
    # Add news feed info
    report.append("\n## News Feed")
    articles = news_feed.get("articles", [])
    report.append(f"**Total Articles:** {len(articles)}")
    report.append(f"**Last Updated:** {news_feed.get('last_updated', 'Never')}\n")
    
    # Add article details if any
    if articles:
        report.append("### Recent Articles\n")
        for i, article in enumerate(articles[:5], 1):  # Show first 5
            report.append(f"{i}. **{article.get('title', 'Unknown')}**")
            report.append(f"   - Source: {article.get('source', 'Unknown')}")
            report.append(f"   - Date: {article.get('date', 'Unknown')}")
            report.append(f"   - Relevance: {article.get('relevance', 'Unknown')}")
            report.append(f"   - Sentiment: {article.get('sentiment', 'Unknown')}")
            if article.get('summary'):
                report.append(f"   - Summary: {article.get('summary')}")
            report.append("")
    
    # Add watchlist summary
    report.append("\n## Watchlist Summary")
    report.append(f"```json\n{json.dumps(watchlist, indent=2)}\n```\n")
    
    # Add news feed summary
    report.append("\n## News Feed Summary")
    report.append(f"```json\n{json.dumps(news_feed, indent=2)}\n```\n")
    
    # Write report
    report_content = "\n".join(report)
    with open(OUTPUT_FILE, 'w') as f:
        f.write(report_content)
    
    print(f"Report written to {OUTPUT_FILE}")
    print("\n" + report_content)
    return report_content

if __name__ == "__main__":
    generate_report()