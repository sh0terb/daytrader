#!/usr/bin/env python3
"""
Trading System Monitor - Dashboard and Performance Tracker
Provides real-time monitoring and analysis of the daytrader system
"""

import os
import sys
import json
import time
import pandas as pd
from datetime import datetime, timedelta
from typing import Dict, List, Optional
import plotly.graph_objects as go
import plotly.express as px
from plotly.subplots import make_subplots

# Add parent directory to path for imports
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

class TradingMonitor:
    def __init__(self, workspace_path="/home/sh0ter/.openclaw/workspace/daytrader"):
        self.workspace = workspace_path
        self.data_dir = os.path.join(workspace_path, "data")
        self.state_dir = os.path.join(workspace_path, "state")
        self.logs_dir = os.path.join(workspace_path, "logs")
        
        # Performance tracking
        self.performance_cache = {}
        self.alerts = []
        
        print(f"Trading Monitor initialized for {workspace_path}")
    
    def generate_dashboard(self):
        """Generate comprehensive dashboard"""
        print("Generating trading dashboard...")
        
        dashboard = {
            "timestamp": datetime.now().isoformat(),
            "system_status": self.get_system_status(),
            "portfolio_summary": self.get_portfolio_summary(),
            "position_analysis": self.analyze_positions(),
            "signal_analysis": self.analyze_signals(),
            "performance_metrics": self.calculate_performance(),
            "risk_metrics": self.calculate_risk_metrics(),
            "alerts": self.check_alerts()
        }
        
        # Save dashboard
        self.save_dashboard(dashboard)
        
        # Generate visualizations
        self.generate_visualizations(dashboard)
        
        return dashboard
    
    def get_system_status(self):
        """Get status of all agents"""
        status = {
            "executor": "UNKNOWN",
            "research": "UNKNOWN",
            "quant": "UNKNOWN",
            "last_updates": {}
        }
        
        # Check executor state
        executor_state_path = os.path.join(self.state_dir, "executor_state.json")
        if os.path.exists(executor_state_path):
            try:
                with open(executor_state_path, 'r') as f:
                    state = json.load(f)
                    status["executor"] = state.get("trading_state", "UNKNOWN")
                    status["last_updates"]["executor"] = state.get("last_update")
            except:
                pass
        
        # Check research status
        research_status_path = os.path.join(self.data_dir, "research_status.json")
        if os.path.exists(research_status_path):
            try:
                with open(research_status_path, 'r') as f:
                    state = json.load(f)
                    status["research"] = "ACTIVE"
                    status["last_updates"]["research"] = state.get("timestamp")
            except:
                pass
        
        # Check quant status
        quant_status_path = os.path.join(self.data_dir, "quant_status.json")
        if os.path.exists(quant_status_path):
            try:
                with open(quant_status_path, 'r') as f:
                    state = json.load(f)
                    status["quant"] = "ACTIVE"
                    status["last_updates"]["quant"] = state.get("timestamp")
            except:
                pass
        
        return status
    
    def get_portfolio_summary(self):
        """Get portfolio summary"""
        summary = {
            "total_value": 0,
            "cash": 0,
            "positions_value": 0,
            "daily_pnl": 0,
            "daily_pnl_pct": 0,
            "total_pnl": 0,
            "total_pnl_pct": 0,
            "position_count": 0
        }
        
        # Load executor state
        executor_state_path = os.path.join(self.state_dir, "executor_state.json")
        if os.path.exists(executor_state_path):
            try:
                with open(executor_state_path, 'r') as f:
                    state = json.load(f)
                    summary["total_value"] = state.get("portfolio_value", 0)
                    summary["cash"] = state.get("cash", 0)
                    summary["daily_pnl"] = state.get("daily_pnl", 0)
                    summary["daily_pnl_pct"] = state.get("daily_pnl_percent", 0)
                    summary["position_count"] = len(state.get("positions", []))
                    
                    # Calculate positions value
                    positions = state.get("positions", [])
                    positions_value = sum(pos.get("market_value", 0) for pos in positions)
                    summary["positions_value"] = positions_value
                    
                    # Calculate total P&L if available
                    if positions:
                        total_cost = sum(pos.get("cost_basis", 0) * pos.get("qty", 0) for pos in positions)
                        total_market_value = sum(pos.get("market_value", 0) for pos in positions)
                        summary["total_pnl"] = total_market_value - total_cost
                        summary["total_pnl_pct"] = (summary["total_pnl"] / total_cost * 100) if total_cost > 0 else 0
            except Exception as e:
                print(f"Error loading portfolio data: {e}")
        
        return summary
    
    def analyze_positions(self):
        """Analyze current positions"""
        analysis = {
            "positions": [],
            "by_asset_class": {},
            "concentration_risk": {},
            "exposure_analysis": {}
        }
        
        # Load executor state
        executor_state_path = os.path.join(self.state_dir, "executor_state.json")
        if os.path.exists(executor_state_path):
            try:
                with open(executor_state_path, 'r') as f:
                    state = json.load(f)
                    positions = state.get("positions", [])
                    
                    for pos in positions:
                        symbol = pos.get("symbol")
                        qty = pos.get("qty", 0)
                        market_value = pos.get("market_value", 0)
                        cost_basis = pos.get("cost_basis", 0)
                        unrealized_pl = pos.get("unrealized_pl", 0)
                        asset_class = pos.get("asset_class", "unknown")
                        
                        position_data = {
                            "symbol": symbol,
                            "qty": qty,
                            "market_value": market_value,
                            "cost_basis": cost_basis,
                            "unrealized_pl": unrealized_pl,
                            "unrealized_pl_pct": (unrealized_pl / (cost_basis * qty) * 100) if cost_basis * qty > 0 else 0,
                            "asset_class": asset_class,
                            "weight": 0
                        }
                        
                        analysis["positions"].append(position_data)
                        
                        # Group by asset class
                        if asset_class not in analysis["by_asset_class"]:
                            analysis["by_asset_class"][asset_class] = {
                                "count": 0,
                                "total_value": 0,
                                "symbols": []
                            }
                        
                        analysis["by_asset_class"][asset_class]["count"] += 1
                        analysis["by_asset_class"][asset_class]["total_value"] += market_value
                        analysis["by_asset_class"][asset_class]["symbols"].append(symbol)
                    
                    # Calculate weights
                    total_value = state.get("portfolio_value", 1)
                    for pos in analysis["positions"]:
                        pos["weight"] = pos["market_value"] / total_value * 100
                    
                    for asset_class in analysis["by_asset_class"]:
                        analysis["by_asset_class"][asset_class]["weight"] = (
                            analysis["by_asset_class"][asset_class]["total_value"] / total_value * 100
                        )
                    
                    # Check concentration
                    if analysis["positions"]:
                        max_weight = max(pos["weight"] for pos in analysis["positions"])
                        analysis["concentration_risk"]["max_position_weight"] = max_weight
                        analysis["concentration_risk"]["is_concentrated"] = max_weight > 30
                        
                        # Top 3 concentration
                        sorted_positions = sorted(analysis["positions"], key=lambda x: x["weight"], reverse=True)
                        top_3_weight = sum(pos["weight"] for pos in sorted_positions[:3])
                        analysis["concentration_risk"]["top_3_weight"] = top_3_weight
                        analysis["concentration_risk"]["is_top_heavy"] = top_3_weight > 60
                        
            except Exception as e:
                print(f"Error analyzing positions: {e}")
        
        return analysis
    
    def analyze_signals(self):
        """Analyze pending and historical signals"""
        analysis = {
            "pending_signals": [],
            "signals_summary": {
                "total_pending": 0,
                "total_capital_required": 0,
                "can_execute": False
            },
            "signal_performance": {}
        }
        
        # Load pending signals
        signals_path = os.path.join(self.state_dir, "signals.json")
        if os.path.exists(signals_path):
            try:
                with open(signals_path, 'r') as f:
                    signals_data = json.load(f)
                    analysis["pending_signals"] = signals_data.get("signals", [])
                    analysis["signals_summary"]["total_pending"] = len(analysis["pending_signals"])
                    
                    # Calculate capital required
                    total_capital = sum(sig.get("position_size_usd", 0) for sig in analysis["pending_signals"])
                    analysis["signals_summary"]["total_capital_required"] = total_capital
                    
                    # Check if we can execute
                    executor_state_path = os.path.join(self.state_dir, "executor_state.json")
                    if os.path.exists(executor_state_path):
                        with open(executor_state_path, 'r') as f:
                            state = json.load(f)
                            available_cash = state.get("cash", 0)
                            position_count = len(state.get("positions", []))
                            max_positions = state.get("config", {}).get("max_positions", 10)
                            
                            analysis["signals_summary"]["can_execute"] = (
                                available_cash >= total_capital and 
                                position_count + len(analysis["pending_signals"]) <= max_positions
                            )
                            analysis["signals_summary"]["available_cash"] = available_cash
                            analysis["signals_summary"]["max_positions"] = max_positions
                            analysis["signals_summary"]["current_positions"] = position_count
                            
            except Exception as e:
                print(f"Error analyzing signals: {e}")
        
        return analysis
    
    def calculate_performance(self):
        """Calculate performance metrics"""
        performance = {
            "win_rate": 0,
            "profit_factor": 0,
            "sharpe_ratio": 0,
            "avg_win": 0,
            "avg_loss": 0,
            "largest_win": 0,
            "largest_loss": 0,
            "total_trades": 0,
            "profitable_trades": 0,
            "losing_trades": 0
        }
        
        # Load trade history if available
        trade_history_path = os.path.join(self.data_dir, "trade_history.json")
        if os.path.exists(trade_history_path):
            try:
                with open(trade_history_path, 'r') as f:
                    trade_history = json.load(f)
                    trades = trade_history.get("trades", [])
                    
                    if trades:
                        performance["total_trades"] = len(trades)
                        
                        wins = [t for t in trades if t.get("realized_pl", 0) > 0]
                        losses = [t for t in trades if t.get("realized_pl", 0) < 0]
                        
                        performance["profitable_trades"] = len(wins)
                        performance["losing_trades"] = len(losses)
                        performance["win_rate"] = len(wins) / len(trades) * 100 if trades else 0
                        
                        if wins:
                            performance["avg_win"] = sum(t["realized_pl"] for t in wins) / len(wins)
                            performance["largest_win"] = max(t["realized_pl"] for t in wins)
                        
                        if losses:
                            performance["avg_loss"] = sum(t["realized_pl"] for t in losses) / len(losses)
                            performance["largest_loss"] = min(t["realized_pl"] for t in losses)
                        
                        total_gains = sum(t["realized_pl"] for t in wins)
                        total_losses = abs(sum(t["realized_pl"] for t in losses))
                        performance["profit_factor"] = total_gains / max(total_losses, 1)
                        
            except Exception as e:
                print(f"Error calculating performance: {e}")
        
        return performance
    
    def calculate_risk_metrics(self):
        """Calculate risk metrics"""
        risk = {
            "var_95": 0,
            "max_drawdown": 0,
            "current_drawdown": 0,
            "volatility": 0,
            "risk_adjusted_return": 0
        }
        
        # This would calculate more sophisticated risk metrics
        # For now, return basic metrics based on current positions
        
        executor_state_path = os.path.join(self.state_dir, "executor_state.json")
        if os.path.exists(executor_state_path):
            try:
                with open(executor_state_path, 'r') as f:
                    state = json.load(f)
                    daily_pnl_pct = state.get("daily_pnl_percent", 0)
                    
                    # Simple risk metrics
                    risk["current_drawdown"] = daily_pnl_pct if daily_pnl_pct < 0 else 0
                    risk["risk_adjusted_return"] = daily_pnl_pct / 2 if daily_pnl_pct > 0 else 0  # Simplified
                    
            except Exception as e:
                print(f"Error calculating risk metrics: {e}")
        
        return risk
    
    def check_alerts(self):
        """Check for alerts and warnings"""
        alerts = []
        
        # Check system status
        system_status = self.get_system_status()
        for agent, status in system_status.items():
            if agent != "last_updates" and status == "UNKNOWN":
                alerts.append({
                    "level": "WARNING",
                    "category": "SYSTEM",
                    "message": f"{agent} agent status unknown"
                })
        
        # Check portfolio alerts
        portfolio = self.get_portfolio_summary()
        if portfolio["daily_pnl_pct"] < -2:
            alerts.append({
                "level": "WARNING",
                "category": "PERFORMANCE",
                "message": f"Daily loss exceeds 2%: {portfolio['daily_pnl_pct']:.2f}%"
            })
        
        if portfolio["cash"] < 50:
            alerts.append({
                "level": "INFO",
                "category": "CAPITAL",
                "message": f"Low cash balance: ${portfolio['cash']:.2f}"
            })
        
        # Check position alerts
        positions = self.analyze_positions()
        if positions["concentration_risk"].get("is_concentrated"):
            max_weight = positions["concentration_risk"].get("max_position_weight", 0)
            alerts.append({
                "level": "WARNING",
                "category": "RISK",
                "message": f"High concentration risk: {max_weight:.1f}% in single position"
            })
        
        # Check signal alerts
        signals = self.analyze_signals()
        if not signals["signals_summary"]["can_execute"] and signals["pending_signals"]:
            alerts.append({
                "level": "INFO",
                "category": "EXECUTION",
                "message": "Insufficient capital or position slots for pending signals"
            })
        
        return alerts
    
    def save_dashboard(self, dashboard):
        """Save dashboard to file"""
        try:
            dashboard_path = os.path.join(self.data_dir, "trading_dashboard.json")
            with open(dashboard_path, 'w') as f:
                json.dump(dashboard, f, indent=2)
            print(f"Dashboard saved to {dashboard_path}")
        except Exception as e:
            print(f"Error saving dashboard: {e}")
    
    def generate_visualizations(self, dashboard):
        """Generate visualizations"""
        try:
            # Portfolio allocation pie chart
            self.create_portfolio_pie_chart(dashboard["position_analysis"])
            
            # Performance bar chart
            self.create_performance_chart(dashboard["performance_metrics"])
            
            # Risk metrics gauge
            self.create_risk_gauge(dashboard["risk_metrics"])
            
            print("Visualizations generated")
        except Exception as e:
            print(f"Error generating visualizations: {e}")
    
    def create_portfolio_pie_chart(self, position_analysis):
        """Create portfolio allocation pie chart"""
        try:
            asset_classes = position_analysis.get("by_asset_class", {})
            if not asset_classes:
                return
            
            labels = []
            values = []
            
            for asset_class, data in asset_classes.items():
                labels.append(asset_class.upper())
                values.append(data.get("total_value", 0))
            
            fig = go.Figure(data=[go.Pie(labels=labels, values=values, hole=0.3)])
            fig.update_layout(
                title="Portfolio Allocation by Asset Class",
                font=dict(size=12)
            )
            
            # Save as HTML
            chart_path = os.path.join(self.data_dir, "portfolio_allocation.html")
            fig.write_html(chart_path)
            
        except Exception as e:
            print(f"Error creating pie chart: {e}")
    
    def create_performance_chart(self, performance_metrics):
        """Create performance metrics bar chart"""
        try:
            metrics = ["win_rate", "profit_factor", "avg_win", "avg_loss"]
            values = [performance_metrics.get(m, 0) for m in metrics]
            
            fig = go.Figure(data=[
                go.Bar(x=metrics, y=values, text=[f"{v:.2f}" for v in values], textposition="auto")
            ])
            
            fig.update_layout(
                title="Trading Performance Metrics",
                xaxis_title="Metrics",
                yaxis_title="Values"
            )
            
            # Save as HTML
            chart_path = os.path.join(self.data_dir, "performance_metrics.html")
            fig.write_html(chart_path)
            
        except Exception as e:
            print(f"Error creating performance chart: {e}")
    
    def create_risk_gauge(self, risk_metrics):
        """Create risk gauge chart"""
        try:
            current_dd = abs(risk_metrics.get("current_drawdown", 0))
            
            fig = go.Figure(go.Indicator(
                mode = "gauge+number",
                value = current_dd,
                domain = {'x': [0, 1], 'y': [0, 1]},
                title = {'text': "Current Drawdown (%)"},
                gauge = {
                    'axis': {'range': [None, 10]},
                    'bar': {'color': "darkred"},
                    'steps': [
                        {'range': [0, 2], 'color': "lightgreen"},
                        {'range': [2, 5], 'color': "yellow"},
                        {'range': [5, 10], 'color': "lightcoral"}
                    ],
                    'threshold': {
                        'line': {'color': "red", 'width': 4},
                        'thickness': 0.75,
                        'value': 5
                    }
                }
            ))
            
            # Save as HTML
            chart_path = os.path.join(self.data_dir, "risk_gauge.html")
            fig.write_html(chart_path)
            
        except Exception as e:
            print(f"Error creating risk gauge: {e}")
    
    def print_summary(self, dashboard):
        """Print dashboard summary to console"""
        print("\n" + "="*60)
        print("TRADING SYSTEM DASHBOARD")
        print("="*60)
        print(f"Generated at: {dashboard['timestamp']}")
        
        # System Status
        print("\n--- SYSTEM STATUS ---")
        for agent, status in dashboard['system_status'].items():
            if agent != 'last_updates':
                print(f"{agent.upper():12} : {status}")
        
        # Portfolio Summary
        print("\n--- PORTFOLIO SUMMARY ---")
        portfolio = dashboard['portfolio_summary']
        print(f"Total Value:     ${portfolio['total_value']:>10.2f}")
        print(f"Cash:            ${portfolio['cash']:>10.2f}")
        print(f"Positions Value: ${portfolio['positions_value']:>10.2f}")
        print(f"Daily P&L:       ${portfolio['daily_pnl']:>10.2f} ({portfolio['daily_pnl_pct']:.2f}%)")
        print(f"Total P&L:       ${portfolio['total_pnl']:>10.2f} ({portfolio['total_pnl_pct']:.2f}%)")
        print(f"Positions:       {portfolio['position_count']:>10d}")
        
        # Position Analysis
        print("\n--- POSITION ANALYSIS ---")
        positions = dashboard['position_analysis']
        for asset_class, data in positions.get('by_asset_class', {}).items():
            print(f"{asset_class.upper():10}: ${data['total_value']:>10.2f} ({data['weight']:.1f}%) - {data['count']} positions")
        
        # Signal Analysis
        print("\n--- SIGNAL ANALYSIS ---")
        signals = dashboard['signal_analysis']
        summary = signals['signals_summary']
        print(f"Pending Signals: {summary['total_pending']}")
        print(f"Capital Needed:  ${summary['total_capital_required']:.2f}")
        print(f"Available Cash:  ${summary.get('available_cash', 0):.2f}")
        print(f"Can Execute:     {summary['can_execute']}")
        
        # Performance Metrics
        print("\n--- PERFORMANCE METRICS ---")
        perf = dashboard['performance_metrics']
        print(f"Total Trades:    {perf['total_trades']}")
        print(f"Win Rate:        {perf['win_rate']:.1f}%")
        print(f"Profit Factor:   {perf['profit_factor']:.2f}")
        print(f"Avg Win:         ${perf['avg_win']:.2f}")
        print(f"Avg Loss:        ${perf['avg_loss']:.2f}")
        
        # Alerts
        print("\n--- ALERTS ---")
        if dashboard['alerts']:
            for alert in dashboard['alerts']:
                print(f"[{alert['level']}] {alert['category']}: {alert['message']}")
        else:
            print("No alerts")
        
        print("\n" + "="*60)

def main():
    """Main entry point"""
    try:
        monitor = TradingMonitor()
        dashboard = monitor.generate_dashboard()
        monitor.print_summary(dashboard)
        
        # Run continuously if requested
        if len(sys.argv) > 1 and sys.argv[1] == "--watch":
            print("\nStarting watch mode (refresh every 60 seconds)...")
            while True:
                time.sleep(60)
                dashboard = monitor.generate_dashboard()
                monitor.print_summary(dashboard)
        
    except Exception as e:
        print(f"Error: {e}")
        sys.exit(1)

if __name__ == "__main__":
    main()