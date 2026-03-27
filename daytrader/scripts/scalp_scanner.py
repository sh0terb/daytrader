#!/usr/bin/env python3
"""
Scalp Scanner Module
Generates intraday scalp trading opportunities for crypto and stocks
Focuses on short-term momentum and technical setups
"""

import os
import sys
import json
import asyncio
import argparse
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Tuple
from dataclasses import dataclass, field
from enum import Enum

# Local imports
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from utils.db import DatabaseManager
from utils.indicators import TechnicalIndicators


class ScalpTimeframe(Enum):
    """Supported scalp timeframes"""
    M1 = "1m"
    M5 = "5m"
    M15 = "15m"
    M30 = "30m"
    H1 = "1h"


@dataclass
class ScalpOpportunity:
    """Scalp trading opportunity"""
    symbol: str
    direction: str  # LONG, SHORT, SCALP_LONG, SCALP_SHORT
    entry_price: float
    stop_loss: float
    take_profit: float
    confidence: int
    timeframe: str
    rationale: str
    asset_type: str  # CRYPTO or STOCK
    timestamp: datetime = field(default_factory=datetime.now)
    
    def to_dict(self) -> Dict:
        return {
            "symbol": self.symbol,
            "direction": self.direction,
            "entry_price": self.entry_price,
            "stop_loss": self.stop_loss,
            "take_profit": self.take_profit,
            "confidence": self.confidence,
            "timeframe": self.timeframe,
            "rationale": self.rationale,
            "asset_type": self.asset_type,
            "timestamp": self.timestamp.isoformat()
        }


class ScalpScanner:
    """Scans for scalp trading opportunities"""
    
    def __init__(self, db_manager: DatabaseManager):
        self.db = db_manager
        self.indicators = TechnicalIndicators()
        
        # Scalp configuration
        self.crypto_scalp_config = {
            'momentum_15m_threshold': 0.2,
            'momentum_1h_threshold': 0.3,
            'rsi_oversold': 35,
            'rsi_overbought': 70,
            'volume_spike_multiplier': 1.5,
            'confidence_base': 60
        }
        
        self.stock_scalp_config = {
            'momentum_15m_threshold': 0.5,
            'momentum_1h_threshold': 0.5,
            'rsi_oversold': 30,
            'rsi_overbought': 75,
            'volume_spike_multiplier': 2.0,
            'confidence_base': 65
        }
        
        # Memecoin special handling
        self.memecoins = ['BONK', 'PEPE', 'SHIB', 'DOGE', 'WIF', 'FLOKI', 'BOME', 'POPCAT']
    
    def load_market_data(self) -> Dict:
        """Load current market data from state files"""
        try:
            with open('state/current_state.json', 'r') as f:
                return json.load(f)
        except FileNotFoundError:
            print("❌ current_state.json not found")
            return {'positions': [], 'portfolio_value': 100}
    
    def load_watchlist(self) -> List:
        """Load active watchlist"""
        try:
            with open('state/active_watchlist.json', 'r') as f:
                return json.load(f)
        except FileNotFoundError:
            print("❌ active_watchlist.json not found")
            return []
    
    def load_news_feed(self) -> List:
        """Load news feed"""
        try:
            with open('state/news_feed.json', 'r') as f:
                return json.load(f)
        except FileNotFoundError:
            return []
    
    def calculate_stop_loss(self, entry_price: float, direction: str, 
                           volatility: float, asset_type: str) -> float:
        """Calculate stop loss based on volatility"""
        if asset_type == 'CRYPTO':
            stop_distance = max(volatility * 1.5, 0.02)  # Min 2% for crypto
        else:
            stop_distance = max(volatility * 1.2, 0.01)  # Min 1% for stocks
        
        if direction == 'LONG':
            return entry_price * (1 - stop_distance)
        else:
            return entry_price * (1 + stop_distance)
    
    def calculate_take_profit(self, entry_price: float, direction: str,
                             risk_reward_ratio: float = 2.0) -> float:
        """Calculate take profit based on risk/reward"""
        # For scalps, use tighter targets
        if direction == 'LONG':
            return entry_price * 1.015  # 1.5% target for scalps
        else:
            return entry_price * 0.985  # 1.5% target for shorts
    
    def scan_crypto_scalps(self, positions: List, watchlist: List) -> List[ScalpOpportunity]:
        """Scan for crypto scalp opportunities"""
        opportunities = []
        
        # Get symbols from positions and watchlist
        crypto_symbols = set()
        for pos in positions:
            if pos.get('type') == 'CRYPTO':
                crypto_symbols.add(pos['symbol'])
        
        for item in watchlist:
            if item['type'] == 'CRYPTO':
                crypto_symbols.add(item['symbol'])
        
        for symbol in crypto_symbols:
            # Find position data
            position_data = None
            for pos in positions:
                if pos['symbol'] == symbol:
                    position_data = pos
                    break
            
            if not position_data:
                continue
            
            momentum_15m = position_data.get('momentum_15m', 0)
            momentum_1h = position_data.get('momentum_1h', 0)
            current_price = position_data.get('price', 0)
            
            # Skip if no price data
            if not current_price:
                continue
            
            # Memecoin special handling
            if symbol in self.memecoins:
                if momentum_15m > 0 or momentum_1h > 0:
                    confidence = min(55 + (momentum_15m * 10) + (momentum_1h * 5), 85)
                    
                    # Create scalp opportunity
                    stop_loss = self.calculate_stop_loss(current_price, 'LONG', 0.03, 'CRYPTO')
                    take_profit = self.calculate_take_profit(current_price, 'LONG')
                    
                    opportunities.append(ScalpOpportunity(
                        symbol=symbol,
                        direction='SCALP_LONG',
                        entry_price=current_price,
                        stop_loss=stop_loss,
                        take_profit=take_profit,
                        confidence=round(confidence),
                        timeframe='15m',
                        rationale=f'Memecoin momentum: 15m={momentum_15m:.2f}%, 1h={momentum_1h:.2f}%',
                        asset_type='CRYPTO'
                    ))
            
            # Regular crypto scalp signals
            elif momentum_15m > self.crypto_scalp_config['momentum_15m_threshold'] and \
                 momentum_1h > self.crypto_scalp_config['momentum_1h_threshold']:
                
                confidence = self.crypto_scalp_config['confidence_base'] + \
                           (momentum_15m * 15) + (momentum_1h * 10)
                confidence = min(confidence, 90)
                
                stop_loss = self.calculate_stop_loss(current_price, 'LONG', 0.02, 'CRYPTO')
                take_profit = self.calculate_take_profit(current_price, 'LONG')
                
                opportunities.append(ScalpOpportunity(
                    symbol=symbol,
                    direction='SCALP_LONG',
                    entry_price=current_price,
                    stop_loss=stop_loss,
                    take_profit=take_profit,
                    confidence=round(confidence),
                    timeframe='15m',
                    rationale=f'Strong momentum: 15m={momentum_15m:.2f}%, 1h={momentum_1h:.2f}%',
                    asset_type='CRYPTO'
                ))
            
            # Short scalp opportunities (overbought conditions)
            elif momentum_15m < -0.3 and momentum_1h < -0.5:
                confidence = self.crypto_scalp_config['confidence_base'] + \
                           abs(momentum_15m * 10) + abs(momentum_1h * 8)
                confidence = min(confidence, 85)
                
                stop_loss = self.calculate_stop_loss(current_price, 'SHORT', 0.02, 'CRYPTO')
                take_profit = self.calculate_take_profit(current_price, 'SHORT')
                
                opportunities.append(ScalpOpportunity(
                    symbol=symbol,
                    direction='SCALP_SHORT',
                    entry_price=current_price,
                    stop_loss=stop_loss,
                    take_profit=take_profit,
                    confidence=round(confidence),
                    timeframe='15m',
                    rationale=f'Momentum reversal: 15m={momentum_15m:.2f}%, 1h={momentum_1h:.2f}%',
                    asset_type='CRYPTO'
                ))
        
        return opportunities
    
    def scan_stock_scalps(self, positions: List, watchlist: List, news_feed: List) -> List[ScalpOpportunity]:
        """Scan for stock scalp opportunities"""
        opportunities = []
        
        # Get stock symbols
        stock_symbols = set()
        for pos in positions:
            if pos.get('type') == 'STOCK':
                stock_symbols.add(pos['symbol'])
        
        for item in watchlist:
            if item['type'] == 'STOCK':
                stock_symbols.add(item['symbol'])
        
        for symbol in stock_symbols:
            # Find position data
            position_data = None
            for pos in positions:
                if pos['symbol'] == symbol:
                    position_data = pos
                    break
            
            if not position_data:
                continue
            
            momentum_15m = position_data.get('momentum_15m', 0)
            momentum_1h = position_data.get('momentum_1h', 0)
            current_price = position_data.get('price', 0)
            
            if not current_price:
                continue
            
            # Check for news catalyst
            has_catalyst = any(symbol in news.get('tickers', []) for news in news_feed)
            
            # Stock scalp signals
            if momentum_15m > self.stock_scalp_config['momentum_15m_threshold'] or has_catalyst:
                confidence = self.stock_scalp_config['confidence_base']
                
                if has_catalyst:
                    confidence += 10
                if momentum_1h > 0.5:
                    confidence += 10
                if momentum_15m > 1.0:
                    confidence += 5
                
                confidence = min(confidence, 85)
                
                stop_loss = self.calculate_stop_loss(current_price, 'LONG', 0.015, 'STOCK')
                take_profit = self.calculate_take_profit(current_price, 'LONG')
                
                opportunities.append(ScalpOpportunity(
                    symbol=symbol,
                    direction='SCALP_LONG',
                    entry_price=current_price,
                    stop_loss=stop_loss,
                    take_profit=take_profit,
                    confidence=confidence,
                    timeframe='5m',
                    rationale=f'Intraday momentum: {momentum_15m:.2f}% {"+ news" if has_catalyst else ""}',
                    asset_type='STOCK'
                ))
                
                # Add options signal for stocks
                opportunities.append(ScalpOpportunity(
                    symbol=symbol,
                    direction='CALL',
                    entry_price=current_price,
                    stop_loss=stop_loss * 0.98,  # Tighter stop for options
                    take_profit=current_price * 1.025,  # Higher target for options
                    confidence=max(confidence - 5, 60),
                    timeframe='5m',
                    rationale=f'OPTIONS: BUY CALL on {symbol} - slightly OTM weekly',
                    asset_type='STOCK'
                ))
        
        return opportunities
    
    def generate_scalp_report(self, opportunities: List[ScalpOpportunity]) -> str:
        """Generate formatted scalp report"""
        if not opportunities:
            return "No scalp opportunities found at this time."
        
        report = "🔍 **SCALP SCANNER RESULTS**\n\n"
        
        # Group by asset type
        crypto_scalps = [s for s in opportunities if s.asset_type == 'CRYPTO']
        stock_scalps = [s for s in opportunities if s.asset_type == 'STOCK']
        
        if crypto_scalps:
            report += "🪙 **CRYPTO SCALPS:**\n"
            for scalp in crypto_scalps[:5]:  # Limit to top 5
                direction_emoji = "📈" if 'LONG' in scalp.direction else "📉"
                report += f"{direction_emoji} {scalp.symbol} → {scalp.direction} "
                report += f"({scalp.confidence}% conf) | {scalp.rationale}\n"
                report += f"   Entry: ${scalp.entry_price:.4f} | SL: ${scalp.stop_loss:.4f} | TP: ${scalp.take_profit:.4f}\n"
            report += "\n"
        
        if stock_scalps:
            report += "📊 **STOCK SCALPS:**\n"
            for scalp in stock_scalps[:5]:  # Limit to top 5
                direction_emoji = "📈" if 'LONG' in scalp.direction or scalp.direction == 'CALL' else "📉"
                report += f"{direction_emoji} {scalp.symbol} → {scalp.direction} "
                report += f"({scalp.confidence}% conf) | {scalp.rationale}\n"
                if scalp.direction != 'CALL':
                    report += f"   Entry: ${scalp.entry_price:.2f} | SL: ${scalp.stop_loss:.2f} | TP: ${scalp.take_profit:.2f}\n"
            report += "\n"
        
        report += f"💡 **Total Opportunities:** {len(opportunities)} | Generated: {datetime.now().strftime('%H:%M:%S')}"
        
        return report
    
    def save_opportunities(self, opportunities: List[ScalpOpportunity]):
        """Save scalp opportunities to state files"""
        # Separate by asset type
        crypto_signals = []
        stock_signals = []
        
        for opp in opportunities:
            signal_dict = opp.to_dict()
            if opp.asset_type == 'CRYPTO':
                crypto_signals.append(signal_dict)
            else:
                stock_signals.append(signal_dict)
        
        # Save to state files
        with open('state/crypto_signals.json', 'w') as f:
            json.dump(crypto_signals, f, indent=2)
        
        with open('state/stock_signals.json', 'w') as f:
            json.dump(stock_signals, f, indent=2)
        
        print(f"💾 Saved {len(crypto_signals)} crypto and {len(stock_signals)} stock signals")


async def main():
    """Main execution function"""
    parser = argparse.ArgumentParser(description='Scalp Scanner - Find intraday trading opportunities')
    parser.add_argument('--save', action='store_true', help='Save results to state files')
    parser.add_argument('--output', choices=['console', 'discord', 'both'], 
                       default='both', help='Output destination')
    args = parser.parse_args()
    
    print("🔍 Initializing Scalp Scanner...")
    
    # Initialize scanner
    db = DatabaseManager()
    scanner = ScalpScanner(db)
    
    # Load data
    market_data = scanner.load_market_data()
    watchlist = scanner.load_watchlist()
    news_feed = scanner.load_news_feed()
    
    positions = market_data.get('positions', [])
    portfolio_value = market_data.get('portfolio_value', 100)
    
    print(f"📊 Loaded {len(positions)} positions, {len(watchlist)} watchlist items, {len(news_feed)} news items")
    
    # Scan for opportunities
    print("🔎 Scanning for crypto scalp opportunities...")
    crypto_scalps = scanner.scan_crypto_scalps(positions, watchlist)
    
    print("🔎 Scanning for stock scalp opportunities...")
    stock_scalps = scanner.scan_stock_scalps(positions, watchlist, news_feed)
    
    all_opportunities = crypto_scalps + stock_scalps
    
    # Generate report
    report = scanner.generate_scalp_report(all_opportunities)
    print("\n" + report)
    
    # Save if requested
    if args.save:
        scanner.save_opportunities(all_opportunities)
    
    # Discord output
    if args.output in ['discord', 'both']:
        try:
            from utils.discord_notifier import DiscordNotifier
            notifier = DiscordNotifier()
            await notifier.send_message(report)
            print("📤 Sent report to Discord")
        except Exception as e:
            print(f"❌ Failed to send Discord notification: {e}")
    
    print(f"✅ Scalp scan complete! Found {len(all_opportunities)} opportunities")


if __name__ == "__main__":
    asyncio.run(main())