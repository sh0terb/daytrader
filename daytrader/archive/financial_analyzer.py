#!/usr/bin/env python3
"""
Financial Asset Analysis Tool
Analyzes multiple asset classes including crypto, stocks, and commodities
"""

import json
import time
import sys
from datetime import datetime, timedelta
from typing import Dict, List, Tuple, Optional
import statistics
import math

class FinancialAnalyzer:
    def __init__(self):
        self.data = {}
        self.analysis_results = {}
        
    def collect_data(self, tickers: List[str]) -> Dict:
        """Collect current market data for specified tickers"""
        print(f"Starting data collection at {datetime.now()}")
        
        # For each ticker, we'll attempt to gather data
        for ticker in tickers:
            try:
                print(f"Collecting data for {ticker}...")
                # This would integrate with web_search and web_fetch tools
                # For now, we'll create a structure that can be populated
                self.data[ticker] = {
                    'ticker': ticker,
                    'timestamp': datetime.now().isoformat(),
                    'price': None,
                    'volume': None,
                    'market_cap': None,
                    'day_change': None,
                    'week_change': None,
                    'month_change': None,
                    'year_change': None,
                    'ath': None,  # All-time high
                    'atl': None,  # All-time low
                    'volatility_30d': None,
                    'asset_class': self.categorize_asset(ticker)
                }
            except Exception as e:
                print(f"Error collecting data for {ticker}: {e}")
                
        return self.data
    
    def categorize_asset(self, ticker: str) -> str:
        """Categorize asset by type"""
        crypto_tickers = ['BTC', 'ETH', 'SOL', 'HYPE', 'TRUMP', 'BNB', 'ADA', 'XRP']
        stock_tickers = ['GLD', 'AAPL', 'TSLA', 'SPY', 'QQQ']
        commodity_tokens = ['PAXG', 'XAUT']
        
        if any(crypto in ticker.upper() for crypto in crypto_tickers):
            return "Cryptocurrency"
        elif any(stock in ticker.upper() for stock in stock_tickers):
            return "Stock/ETF"
        elif any(commodity in ticker.upper() for commodity in commodity_tokens):
            return "Tokenized Commodity"
        else:
            return "Unknown"
    
    def calculate_risk_metrics(self, price_data: List[float]) -> Dict:
        """Calculate risk and volatility metrics"""
        if len(price_data) < 2:
            return {'volatility': 0, 'sharpe_ratio': 0, 'max_drawdown': 0}
        
        # Calculate returns
        returns = [(price_data[i] - price_data[i-1]) / price_data[i-1] 
                  for i in range(1, len(price_data))]
        
        # Volatility (standard deviation of returns)
        volatility = statistics.stdev(returns) * math.sqrt(252)  # Annualized
        
        # Mean return
        mean_return = statistics.mean(returns) * 252  # Annualized
        
        # Sharpe ratio (assuming risk-free rate of 4%)
        risk_free_rate = 0.04
        sharpe_ratio = (mean_return - risk_free_rate) / volatility if volatility > 0 else 0
        
        # Maximum drawdown
        peak = price_data[0]
        max_drawdown = 0
        for price in price_data:
            if price > peak:
                peak = price
            drawdown = (peak - price) / peak
            if drawdown > max_drawdown:
                max_drawdown = drawdown
        
        return {
            'volatility': volatility,
            'sharpe_ratio': sharpe_ratio,
            'max_drawdown': max_drawdown,
            'annualized_return': mean_return
        }
    
    def analyze_investment_potential(self, ticker: str, data: Dict) -> Dict:
        """Analyze investment potential for a single asset"""
        analysis = {
            'ticker': ticker,
            'asset_class': data.get('asset_class', 'Unknown'),
            'current_price': data.get('price'),
            'recommendation': 'HOLD',
            'risk_level': 'MEDIUM',
            'key_factors': []
        }
        
        if not data.get('price'):
            return analysis
        
        # Analyze based on available metrics
        day_change = data.get('day_change', 0)
        week_change = data.get('week_change', 0)
        month_change = data.get('month_change', 0)
        
        # Determine recommendation
        if day_change > 5 and week_change > 10:
            analysis['recommendation'] = 'BUY'
            analysis['key_factors'].append('Strong upward momentum')
        elif day_change < -5 and week_change < -10:
            analysis['recommendation'] = 'SELL'
            analysis['key_factors'].append('Strong downward momentum')
        else:
            analysis['key_factors'].append('Stable price action')
        
        # Determine risk level
        if data.get('volatility_30d', 0) > 0.8:
            analysis['risk_level'] = 'VERY HIGH'
            analysis['key_factors'].append('Extremely high volatility')
        elif data.get('volatility_30d', 0) > 0.5:
            analysis['risk_level'] = 'HIGH'
            analysis['key_factors'].append('High volatility')
        elif data.get('volatility_30d', 0) > 0.3:
            analysis['risk_level'] = 'MEDIUM'
            analysis['key_factors'].append('Moderate volatility')
        else:
            analysis['risk_level'] = 'LOW'
            analysis['key_factors'].append('Low volatility')
        
        # Asset-specific factors
        if 'PAXG' in ticker.upper():
            analysis['key_factors'].append('Gold-backed stablecoin - inflation hedge')
            analysis['risk_level'] = 'LOW'
        elif 'GLD' in ticker.upper():
            analysis['key_factors'].append('Gold ETF - traditional safe haven')
            analysis['risk_level'] = 'LOW'
        elif 'SOL' in ticker.upper():
            analysis['key_factors'].append('High-performance blockchain - growth potential')
        elif 'HYPE' in ticker.upper() or 'TRUMP' in ticker.upper():
            analysis['key_factors'].append('Meme/political token - high speculation risk')
            analysis['risk_level'] = 'VERY HIGH'
        
        return analysis
    
    def generate_portfolio_recommendations(self, analyses: List[Dict]) -> Dict:
        """Generate portfolio allocation recommendations"""
        portfolio = {
            'conservative': {},
            'balanced': {},
            'aggressive': {}
        }
        
        for analysis in analyses:
            ticker = analysis['ticker']
            asset_class = analysis['asset_class']
            risk_level = analysis['risk_level']
            
            # Conservative portfolio (low risk focus)
            if risk_level in ['LOW']:
                portfolio['conservative'][ticker] = 30 if 'PAXG' in ticker.upper() or 'GLD' in ticker.upper() else 10
            
            # Balanced portfolio (mixed risk)
            if risk_level in ['LOW', 'MEDIUM']:
                weight = 20 if asset_class in ['Tokenized Commodity', 'Stock/ETF'] else 15
                portfolio['balanced'][ticker] = weight
            elif risk_level == 'HIGH':
                portfolio['balanced'][ticker] = 10
            
            # Aggressive portfolio (high risk/reward)
            if asset_class == 'Cryptocurrency':
                weight = 25 if 'SOL' in ticker.upper() else 15
                portfolio['aggressive'][ticker] = weight
            elif risk_level == 'VERY HIGH':
                portfolio['aggressive'][ticker] = 5  # Small allocation to speculative assets
        
        # Normalize weights to sum to 100%
        for strategy in portfolio:
            total = sum(portfolio[strategy].values())
            if total > 0:
                portfolio[strategy] = {k: round(v/total*100, 1) 
                                     for k, v in portfolio[strategy].items()}
        
        return portfolio
    
    def generate_report(self, tickers: List[str]) -> str:
        """Generate comprehensive analysis report"""
        print("Generating comprehensive financial analysis report...")
        
        # Collect data
        self.collect_data(tickers)
        
        # Analyze each asset
        analyses = []
        for ticker, data in self.data.items():
            analysis = self.analyze_investment_potential(ticker, data)
            analyses.append(analysis)
            self.analysis_results[ticker] = analysis
        
        # Generate portfolio recommendations
        portfolio = self.generate_portfolio_recommendations(analyses)
        
        # Create report
        report = []
        report.append("=" * 80)
        report.append("COMPREHENSIVE FINANCIAL ASSET ANALYSIS REPORT")
        report.append(f"Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        report.append("=" * 80)
        report.append("")
        
        # Individual asset analysis
        report.append("INDIVIDUAL ASSET ANALYSIS")
        report.append("-" * 40)
        for analysis in analyses:
            report.append(f"\n{analysis['ticker']} ({analysis['asset_class']}):")
            report.append(f"  Current Price: ${analysis.get('current_price', 'N/A')}")
            report.append(f"  Recommendation: {analysis['recommendation']}")
            report.append(f"  Risk Level: {analysis['risk_level']}")
            report.append(f"  Key Factors:")
            for factor in analysis['key_factors']:
                report.append(f"    • {factor}")
        
        # Portfolio recommendations
        report.append("\n\nPORTFOLIO ALLOCATION RECOMMENDATIONS")
        report.append("-" * 40)
        
        for strategy, allocations in portfolio.items():
            report.append(f"\n{strategy.upper()} STRATEGY:")
            if allocations:
                for ticker, weight in allocations.items():
                    report.append(f"  {ticker}: {weight}%")
            else:
                report.append("  No recommendations for this strategy")
        
        # Risk summary
        report.append("\n\nRISK SUMMARY")
        report.append("-" * 40)
        high_risk_assets = [a for a in analyses if a['risk_level'] in ['HIGH', 'VERY HIGH']]
        low_risk_assets = [a for a in analyses if a['risk_level'] == 'LOW']
        
        report.append(f"High/Very High Risk Assets: {len(high_risk_assets)}")
        for asset in high_risk_assets:
            report.append(f"  • {asset['ticker']} ({asset['risk_level']})")
        
        report.append(f"\nLow Risk Assets: {len(low_risk_assets)}")
        for asset in low_risk_assets:
            report.append(f"  • {asset['ticker']}")
        
        # Market insights
        report.append("\n\nMARKET INSIGHTS")
        report.append("-" * 40)
        report.append("• Gold-backed assets (PAXG, GLD) provide stability and inflation hedge")
        report.append("• Cryptocurrencies offer high growth potential but with significant volatility")
        report.append("• Meme/political tokens (HYPE, TRUMP) are highly speculative")
        report.append("• Diversification across asset classes recommended")
        
        report.append("\n" + "=" * 80)
        
        return "\n".join(report)
    
    def save_results(self, filename: str = None):
        """Save analysis results to file"""
        if not filename:
            filename = f"financial_analysis_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
        
        output = {
            'timestamp': datetime.now().isoformat(),
            'data': self.data,
            'analysis': self.analysis_results
        }
        
        with open(filename, 'w') as f:
            json.dump(output, f, indent=2)
        
        print(f"Results saved to {filename}")
        return filename


def main():
    """Main execution function"""
    print("Financial Asset Analysis Tool")
    print("=" * 50)
    
    # Define tickers to analyze
    tickers = ['PAXG', 'GLD', 'HYPE', 'TRUMP', 'SOL']
    
    # Create analyzer
    analyzer = FinancialAnalyzer()
    
    # Generate report
    try:
        report = analyzer.generate_report(tickers)
        print(report)
        
        # Save results
        analyzer.save_results()
        
        # Also save report as text file
        with open(f"analysis_report_{datetime.now().strftime('%Y%m%d_%H%M%S')}.txt", 'w') as f:
            f.write(report)
            
    except Exception as e:
        print(f"Error generating report: {e}")
        sys.exit(1)
    
    print("\nAnalysis complete!")


if __name__ == "__main__":
    main()