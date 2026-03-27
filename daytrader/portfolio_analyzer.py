#!/usr/bin/env python3
"""
Portfolio Analysis Tool
A comprehensive script to analyze portfolio performance, risk metrics, and generate insights.
"""

import json
import os
from datetime import datetime, timedelta
from typing import Dict, List, Any, Tuple
import statistics
import math

class PortfolioAnalyzer:
    def __init__(self, portfolio_dir: str = "portfolio"):
        self.portfolio_dir = portfolio_dir
        self.data = {}
        self.load_all_data()
    
    def load_all_data(self):
        """Load all JSON files from the portfolio directory"""
        json_files = [
            "positions.json",
            "holdings.json", 
            "portfolio_summary.json",
            "portfolio.json",
            "performance.json",
            "allocations.json",
            "trades.json",
            "transactions.json",
            "signal_actions.json",
            "portfolio_tracker.json",
            "portfolio_state.json"
        ]
        
        for file_name in json_files:
            file_path = os.path.join(self.portfolio_dir, file_name)
            try:
                with open(file_path, 'r') as f:
                    key = file_name.replace('.json', '')
                    self.data[key] = json.load(f)
                print(f"✓ Loaded {file_name}")
            except FileNotFoundError:
                print(f"✗ {file_name} not found")
            except json.JSONDecodeError:
                print(f"✗ Error parsing {file_name}")
    
    def calculate_portfolio_metrics(self) -> Dict[str, Any]:
        """Calculate comprehensive portfolio metrics"""
        metrics = {}
        
        # Basic portfolio info
        summary = self.data.get('portfolio_summary', {})
        metrics['total_value'] = summary.get('total_value', 0)
        metrics['total_cost'] = summary.get('total_cost', 0)
        metrics['total_gain_loss'] = summary.get('total_gain_loss', 0)
        metrics['total_gain_loss_percent'] = summary.get('total_gain_loss_percent', 0)
        
        # Performance metrics
        perf = self.data.get('performance', {})
        metrics['ytd_return'] = perf.get('ytd_return', 0)
        metrics['sharpe_ratio'] = perf.get('sharpe_ratio', 0)
        metrics['max_drawdown'] = perf.get('max_drawdown', 0)
        metrics['win_rate'] = perf.get('win_rate', 0)
        metrics['profit_factor'] = perf.get('profit_factor', 0)
        
        # Risk metrics from positions data
        positions_data = self.data.get('positions', {})
        positions = positions_data.get('positions', []) if isinstance(positions_data, dict) else positions_data
        
        if positions:
            total_value = metrics['total_value'] or sum(pos.get('market_value', 0) for pos in positions)
            weights = [(pos.get('market_value', 0) / total_value * 100) if total_value > 0 else 0 for pos in positions]
            
            metrics['num_positions'] = len(positions)
            metrics['largest_position'] = max(weights) if weights else 0
            metrics['avg_position_size'] = statistics.mean(weights) if weights else 0
            metrics['position_std'] = statistics.stdev(weights) if len(weights) > 1 else 0
        else:
            metrics['num_positions'] = 0
            metrics['largest_position'] = 0
            metrics['avg_position_size'] = 0
            metrics['position_std'] = 0
        
        return metrics
    
    def analyze_sector_allocation(self) -> Tuple[Dict[str, float], List[str]]:
        """Analyze sector allocation and identify overweight/underweight sectors"""
        allocations = self.data.get('allocations', {})
        sector_data = allocations.get('by_sector', {})
        
        sector_percents = {}
        insights = []
        
        # Common sector benchmarks (approximate)
        benchmarks = {
            'technology': 0.25,  # 25% in tech-heavy portfolio
            'consumer_discretionary': 0.12,
            'communication_services': 0.08,
            'healthcare': 0.13,
            'financials': 0.11,
            'industrials': 0.09,
            'consumer_staples': 0.06,
            'energy': 0.05,
            'utilities': 0.03,
            'materials': 0.03,
            'real_estate': 0.03,
            'cash': 0.02
        }
        
        for sector, data in sector_data.items():
            percent = data.get('percentage', 0) / 100  # Convert to decimal
            sector_percents[sector] = percent
            
            benchmark = benchmarks.get(sector, 0.05)  # Default 5% if unknown
            diff = percent - benchmark
            
            if abs(diff) > 0.10:  # More than 10% difference
                if diff > 0:
                    insights.append(f"⚠️  OVERWEIGHT: {sector.replace('_', ' ').title()} is {percent*100:.1f}% vs {benchmark*100:.1f}% benchmark")
                else:
                    insights.append(f"ℹ️  UNDERWEIGHT: {sector.replace('_', ' ').title()} is {percent*100:.1f}% vs {benchmark*100:.1f}% benchmark")
        
        return sector_percents, insights
    
    def analyze_position_concentration(self) -> Tuple[float, List[str]]:
        """Analyze position concentration risk"""
        positions = self.data.get('positions', [])
        allocations = self.data.get('allocations', {})
        
        insights = []
        
        # Get largest position
        largest = allocations.get('concentration', {}).get('largest_position', {})
        largest_pct = largest.get('percentage', 0)
        largest_symbol = largest.get('symbol', '')
        
        if largest_pct > 25:
            insights.append(f"🚨 HIGH CONCENTRATION: {largest_symbol} represents {largest_pct:.1f}% of portfolio")
        elif largest_pct > 15:
            insights.append(f"⚠️  MODERATE CONCENTRATION: {largest_symbol} represents {largest_pct:.1f}% of portfolio")
        
        # Check number of positions
        num_pos = len(positions)
        if num_pos < 10:
            insights.append(f"ℹ️  CONCENTRATED: Only {num_pos} positions in portfolio")
        elif num_pos > 50:
            insights.append(f"ℹ️  DIVERSIFIED: {num_pos} positions may be difficult to track")
        else:
            insights.append(f"✓ BALANCED: {num_pos} positions provide good diversification")
        
        # Top 5 concentration
        top_5 = allocations.get('concentration', {}).get('top_5_concentration', 0)
        if top_5 > 70:
            insights.append(f"⚠️  TOP HEAVY: Top 5 positions represent {top_5:.1f}% of portfolio")
        
        return largest_pct, insights
    
    def analyze_performance_vs_benchmark(self) -> List[str]:
        """Compare performance to common benchmarks"""
        perf = self.data.get('performance', {})
        insights = []
        
        # Approximate benchmark returns for 2024
        benchmark_returns = {
            'SPY': 8.5,      # S&P 500
            'QQQ': 12.3,     # NASDAQ 100
            'IWM': 2.1,      # Russell 2000
            'VTI': 8.8       # Total Stock Market
        }
        
        ytd_return = perf.get('ytd_return', 0)
        
        for benchmark, return_pct in benchmark_returns.items():
            diff = ytd_return - return_pct
            if diff > 5:
                insights.append(f"🎯 OUTPERFORMING: {ytd_return:.2f}% vs {benchmark} {return_pct:.2f}% (+{diff:.2f}%)")
            elif diff < -5:
                insights.append(f"⚠️  UNDERPERFORMING: {ytd_return:.2f}% vs {benchmark} {return_pct:.2f}% ({diff:.2f}%)")
            else:
                insights.append(f"✓ TRACKING: {ytd_return:.2f}% vs {benchmark} {return_pct:.2f}%")
        
        return insights
    
    def analyze_risk_metrics(self) -> Tuple[Dict[str, float], List[str]]:
        """Analyze risk metrics and generate insights"""
        perf = self.data.get('performance', {})
        insights = []
        risk_metrics = {}
        
        sharpe = perf.get('sharpe_ratio', 0)
        max_dd = perf.get('max_drawdown', 0)
        volatility = perf.get('annualized_volatility', 0)
        
        risk_metrics['sharpe_ratio'] = sharpe
        risk_metrics['max_drawdown'] = max_dd
        risk_metrics['volatility'] = volatility
        
        # Sharpe ratio analysis
        if sharpe > 1.5:
            insights.append(f"🎯 EXCELLENT RISK-ADJUSTED RETURNS: Sharpe ratio {sharpe:.2f}")
        elif sharpe > 1.0:
            insights.append(f"✓ GOOD RISK-ADJUSTED RETURNS: Sharpe ratio {sharpe:.2f}")
        elif sharpe > 0.5:
            insights.append(f"⚠️  MODERATE RISK-ADJUSTED RETURNS: Sharpe ratio {sharpe:.2f}")
        else:
            insights.append(f"❌ POOR RISK-ADJUSTED RETURNS: Sharpe ratio {sharpe:.2f}")
        
        # Max drawdown analysis
        if max_dd < -20:
            insights.append(f"🚨 HIGH DRAWDOWN RISK: Max drawdown {max_dd:.1f}%")
        elif max_dd < -15:
            insights.append(f"⚠️  MODERATE DRAWDOWN RISK: Max drawdown {max_dd:.1f}%")
        elif max_dd < -10:
            insights.append(f"ℹ️  ACCEPTABLE DRAWDOWN: Max drawdown {max_dd:.1f}%")
        else:
            insights.append(f"✓ LOW DRAWDOWN: Max drawdown {max_dd:.1f}%")
        
        # Volatility analysis
        if volatility > 30:
            insights.append(f"🚨 HIGH VOLATILITY: {volatility:.1f}% annualized")
        elif volatility > 20:
            insights.append(f"⚠️  MODERATE-HIGH VOLATILITY: {volatility:.1f}% annualized")
        elif volatility > 15:
            insights.append(f"ℹ️  MODERATE VOLATILITY: {volatility:.1f}% annualized")
        else:
            insights.append(f"✓ LOW VOLATILITY: {volatility:.1f}% annualized")
        
        return risk_metrics, insights
    
    def analyze_recent_trades(self) -> Tuple[List[Dict], List[str]]:
        """Analyze recent trading activity"""
        trades_data = self.data.get('trades', {})
        trades = trades_data.get('recent_trades', [])
        
        insights = []
        
        if not trades:
            insights.append("ℹ️  No recent trade data available")
            return trades, insights
        
        # Count buys vs sells
        buys = [t for t in trades if t.get('type') == 'buy']
        sells = [t for t in trades if t.get('type') == 'sell']
        
        buy_value = sum(t.get('value', 0) for t in buys)
        sell_value = sum(t.get('value', 0) for t in sells)
        
        if len(buys) > len(sells) * 2:
            insights.append(f"🛒 ACCUMULATION MODE: {len(buys)} buys vs {len(sells)} sells")
        elif len(sells) > len(buys) * 2:
            insights.append(f"💰 DISTRIBUTION MODE: {len(sells)} sells vs {len(buys)} buys")
        else:
            insights.append(f"⚖️  BALANCED ACTIVITY: {len(buys)} buys, {len(sells)} sells")
        
        # Net cash flow
        net_flow = sell_value - buy_value
        if net_flow > 5000:
            insights.append(f"💵 NET SELLING: ${net_flow:.0f} net outflow")
        elif net_flow < -5000:
            insights.append(f"💳 NET BUYING: ${abs(net_flow):.0f} net inflow")
        
        return trades, insights
    
    def generate_comprehensive_report(self) -> str:
        """Generate a comprehensive portfolio analysis report"""
        report = []
        report.append("=" * 80)
        report.append("PORTFOLIO ANALYSIS REPORT")
        report.append("=" * 80)
        report.append("")
        
        # Portfolio Summary
        metrics = self.calculate_portfolio_metrics()
        report.append("📊 PORTFOLIO OVERVIEW")
        report.append("-" * 40)
        report.append(f"Total Value: ${metrics['total_value']:,.2f}")
        report.append(f"Total Gain/Loss: ${metrics['total_gain_loss']:,.2f} ({metrics['total_gain_loss_percent']:.2f}%)")
        report.append(f"YTD Return: {metrics['ytd_return']:.2f}%")
        report.append(f"Number of Positions: {metrics['num_positions']}")
        report.append("")
        
        # Performance Analysis
        report.append("🎯 PERFORMANCE ANALYSIS")
        report.append("-" * 40)
        perf_insights = self.analyze_performance_vs_benchmark()
        for insight in perf_insights:
            report.append(insight)
        report.append("")
        
        # Risk Analysis
        report.append("⚠️  RISK METRICS")
        report.append("-" * 40)
        risk_metrics, risk_insights = self.analyze_risk_metrics()
        for insight in risk_insights:
            report.append(insight)
        report.append("")
        
        # Sector Allocation
        report.append("🏭 SECTOR ALLOCATION")
        report.append("-" * 40)
        sector_percents, sector_insights = self.analyze_sector_allocation()
        for sector, percent in sorted(sector_percents.items(), key=lambda x: x[1], reverse=True):
            report.append(f"{sector.replace('_', ' ').title():25} {percent*100:6.2f}%")
        report.append("")
        for insight in sector_insights:
            report.append(insight)
        report.append("")
        
        # Position Concentration
        report.append("📈 POSITION CONCENTRATION")
        report.append("-" * 40)
        largest_pct, concentration_insights = self.analyze_position_concentration()
        for insight in concentration_insights:
            report.append(insight)
        report.append("")
        
        # Recent Trading Activity
        report.append("🔄 RECENT TRADING ACTIVITY")
        report.append("-" * 40)
        trades, trade_insights = self.analyze_recent_trades()
        for insight in trade_insights:
            report.append(insight)
        
        if trades:
            report.append("")
            report.append("Recent Trades:")
            for trade in trades[:5]:  # Show last 5 trades
                symbol = trade.get('symbol', '')
                date = trade.get('date', '')
                typ = trade.get('type', '').upper()
                value = trade.get('value', 0)
                report.append(f"  {date} | {typ:4} | {symbol:6} | ${value:8.2f}")
        report.append("")
        
        # Key Recommendations
        report.append("💡 KEY RECOMMENDATIONS")
        report.append("-" * 40)
        recommendations = self.generate_recommendations()
        for rec in recommendations:
            report.append(f"• {rec}")
        report.append("")
        
        report.append("=" * 80)
        report.append(f"Report generated on: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        report.append("=" * 80)
        
        return "\n".join(report)
    
    def generate_recommendations(self) -> List[str]:
        """Generate specific recommendations based on analysis"""
        recommendations = []
        
        metrics = self.calculate_portfolio_metrics()
        sector_percents, _ = self.analyze_sector_allocation()
        largest_pct, _ = self.analyze_position_concentration()
        risk_metrics, _ = self.analyze_risk_metrics()
        
        # Concentration recommendations
        if largest_pct > 25:
            recommendations.append("Consider reducing position size in largest holding to manage concentration risk")
        
        # Sector recommendations
        tech_weight = sector_percents.get('technology', 0)
        if tech_weight > 0.50:
            recommendations.append("High technology sector exposure - consider diversification into other sectors")
        
        # Risk recommendations
        if risk_metrics['sharpe_ratio'] < 0.5:
            recommendations.append("Poor risk-adjusted returns - review strategy and position sizing")
        
        if risk_metrics['max_drawdown'] < -20:
            recommendations.append("High drawdown risk - consider adding hedging strategies or stop-losses")
        
        # Performance recommendations
        if metrics['ytd_return'] < 5:
            recommendations.append("Below-market returns - evaluate if portfolio aligns with market conditions")
        
        # Cash recommendations
        cash_pct = sector_percents.get('cash', 0)
        if cash_pct > 0.15:
            recommendations.append("High cash position - consider deploying capital or set target allocation")
        elif cash_pct < 0.02:
            recommendations.append("Low cash position - maintain reserves for opportunities and risk management")
        
        # Default recommendation if none triggered
        if not recommendations:
            recommendations.append("Portfolio appears well-balanced - continue monitoring and rebalancing as needed")
        
        return recommendations
    
    def export_data_for_dashboard(self):
        """Export key metrics for dashboard visualization"""
        dashboard_data = {
            'summary': self.calculate_portfolio_metrics(),
            'sector_allocation': self.data.get('allocations', {}).get('by_sector', {}),
            'positions': self.data.get('positions', []),
            'performance': self.data.get('performance', {}),
            'recent_trades': self.data.get('trades', {}).get('recent_trades', [])
        }
        
        with open('portfolio_dashboard_data.json', 'w') as f:
            json.dump(dashboard_data, f, indent=2)
        
        print("✓ Exported dashboard data to portfolio_dashboard_data.json")

def main():
    """Main execution function"""
    print("🚀 Starting Portfolio Analysis...")
    print("=" * 80)
    
    # Initialize analyzer
    analyzer = PortfolioAnalyzer()
    
    # Check if data loaded
    if not analyzer.data:
        print("❌ No portfolio data loaded. Please check JSON files in portfolio/ directory.")
        return
    
    # Generate report
    report = analyzer.generate_comprehensive_report()
    
    # Save report to file
    with open('portfolio_analysis_report.txt', 'w') as f:
        f.write(report)
    
    # Export dashboard data
    analyzer.export_data_for_dashboard()
    
    # Print report to console
    print(report)
    
    print("\n✅ Analysis complete! Report saved to portfolio_analysis_report.txt")
    print("📊 Dashboard data exported to portfolio_dashboard_data.json")

if __name__ == "__main__":
    main()