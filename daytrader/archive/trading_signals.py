#!/usr/bin/env python3
"""
Comprehensive Trading Signal Generator
Generates trading signals based on technical analysis
"""

import json
import random
from datetime import datetime, timedelta
from typing import Dict, List, Optional

class TradingSignalGenerator:
    def __init__(self):
        self.signals = []
    
    def calculate_rsi(self, prices: List[float], period: int = 14) -> float:
        """Calculate RSI indicator"""
        if len(prices) < period + 1:
            return 50.0
        
        gains = []
        losses = []
        
        for i in range(1, len(prices)):
            change = prices[i] - prices[i-1]
            if change > 0:
                gains.append(change)
                losses.append(0)
            else:
                gains.append(0)
                losses.append(abs(change))
        
        avg_gain = sum(gains[-period:]) / period
        avg_loss = sum(losses[-period:]) / period
        
        if avg_loss == 0:
            return 100.0
        
        rs = avg_gain / avg_loss
        rsi = 100 - (100 / (1 + rs))
        return round(rsi, 2)
    
    def calculate_macd(self, prices: List[float]) -> Dict[str, float]:
        """Calculate MACD indicator"""
        if len(prices) < 26:
            return {"macd": 0, "signal": 0, "histogram": 0}
        
        # EMA calculations
        def ema(data, period):
            multiplier = 2 / (period + 1)
            ema_values = [sum(data[:period]) / period]
            for price in data[period:]:
                ema_values.append((price - ema_values[-1]) * multiplier + ema_values[-1])
            return ema_values[-1]
        
        ema_12 = ema(prices, 12)
        ema_26 = ema(prices, 26)
        macd_line = ema_12 - ema_26
        
        # Signal line (9-period EMA of MACD)
        signal_line = macd_line * 0.2  # Simplified
        
        histogram = macd_line - signal_line
        
        return {
            "macd": round(macd_line, 4),
            "signal": round(signal_line, 4),
            "histogram": round(histogram, 4)
        }
    
    def calculate_bollinger_bands(self, prices: List[float], period: int = 20) -> Dict[str, float]:
        """Calculate Bollinger Bands"""
        if len(prices) < period:
            return {"upper": 0, "middle": 0, "lower": 0}
        
        sma = sum(prices[-period:]) / period
        variance = sum((x - sma) ** 2 for x in prices[-period:]) / period
        std = variance ** 0.5
        
        return {
            "upper": round(sma + (std * 2), 2),
            "middle": round(sma, 2),
            "lower": round(sma - (std * 2), 2)
        }
    
    def analyze_support_resistance(self, prices: List[float]) -> Dict[str, float]:
        """Identify support and resistance levels"""
        if len(prices) < 10:
            return {"support": 0, "resistance": 0}
        
        # Find local minima and maxima
        support_levels = []
        resistance_levels = []
        
        for i in range(2, len(prices) - 2):
            # Local minimum
            if prices[i] < prices[i-1] and prices[i] < prices[i+1]:
                support_levels.append(prices[i])
            # Local maximum
            if prices[i] > prices[i-1] and prices[i] > prices[i+1]:
                resistance_levels.append(prices[i])
        
        # Return most recent significant levels
        support = min(support_levels[-5:]) if support_levels else prices[-1]
        resistance = max(resistance_levels[-5:]) if resistance_levels else prices[-1]
        
        return {
            "support": round(support, 2),
            "resistance": round(resistance, 2)
        }
    
    def generate_signal(self, symbol: str, prices: List[float]) -> Dict:
        """Generate a comprehensive trading signal"""
        if len(prices) < 30:
            return {"error": "Insufficient data"}
        
        current_price = prices[-1]
        prev_price = prices[-2]
        
        # Calculate indicators
        rsi = self.calculate_rsi(prices)
        macd = self.calculate_macd(prices)
        bb = self.calculate_bollinger_bands(prices)
        sr = self.analyze_support_resistance(prices)
        
        # Determine trend
        sma_20 = sum(prices[-20:]) / 20
        sma_50 = sum(prices[-50:]) / 50 if len(prices) >= 50 else sma_20
        
        trend = "BULLISH" if current_price > sma_20 > sma_50 else "BEARISH" if current_price < sma_20 < sma_50 else "NEUTRAL"
        
        # Generate signal
        signal = "HOLD"
        strength = 50
        reasons = []
        
        # RSI analysis
        if rsi < 30:
            signal = "BUY"
            strength += 20
            reasons.append("RSI oversold")
        elif rsi > 70:
            signal = "SELL"
            strength += 20
            reasons.append("RSI overbought")
        
        # MACD analysis
        if macd["histogram"] > 0 and macd["macd"] > macd["signal"]:
            if signal != "SELL":
                signal = "BUY"
            strength += 15
            reasons.append("MACD bullish crossover")
        elif macd["histogram"] < 0 and macd["macd"] < macd["signal"]:
            if signal != "BUY":
                signal = "SELL"
            strength += 15
            reasons.append("MACD bearish crossover")
        
        # Bollinger Bands analysis
        if current_price < bb["lower"]:
            if signal != "SELL":
                signal = "BUY"
            strength += 10
            reasons.append("Price below lower Bollinger Band")
        elif current_price > bb["upper"]:
            if signal != "BUY":
                signal = "SELL"
            strength += 10
            reasons.append("Price above upper Bollinger Band")
        
        # Support/Resistance analysis
        if current_price <= sr["support"] * 1.02:  # Within 2% of support
            if signal != "SELL":
                signal = "BUY"
            strength += 10
            reasons.append("Near support level")
        elif current_price >= sr["resistance"] * 0.98:  # Within 2% of resistance
            if signal != "BUY":
                signal = "SELL"
            strength += 10
            reasons.append("Near resistance level")
        
        # Calculate targets and stop loss
        if signal == "BUY":
            target = sr["resistance"]
            stop_loss = sr["support"] * 0.98
        else:
            target = sr["support"]
            stop_loss = sr["resistance"] * 1.02
        
        # Risk/Reward ratio
        if signal == "BUY":
            risk = current_price - stop_loss
            reward = target - current_price
        else:
            risk = stop_loss - current_price
            reward = current_price - target
        
        risk_reward = round(abs(reward / risk), 2) if risk != 0 else 0
        
        return {
            "symbol": symbol,
            "timestamp": datetime.now().isoformat(),
            "current_price": round(current_price, 2),
            "signal": signal,
            "strength": min(100, strength),
            "trend": trend,
            "indicators": {
                "rsi": rsi,
                "macd": macd,
                "bollinger_bands": bb,
                "support_resistance": sr,
                "sma_20": round(sma_20, 2),
                "sma_50": round(sma_50, 2)
            },
            "reasons": reasons,
            "trade_setup": {
                "entry": round(current_price, 2),
                "target": round(target, 2),
                "stop_loss": round(stop_loss, 2),
                "risk_reward_ratio": risk_reward
            }
        }

def generate_mock_prices(days: int = 60, base_price: float = 100, volatility: float = 0.02) -> List[float]:
    """Generate realistic mock price data"""
    prices = [base_price]
    for _ in range(days - 1):
        change = random.gauss(0, volatility * prices[-1])
        prices.append(max(prices[-1] + change, prices[-1] * 0.5))  # Prevent extreme drops
    return prices

def main():
    """Main function to generate trading signals"""
    generator = TradingSignalGenerator()
    
    # Define symbols to analyze
    symbols = ["BTCUSD", "ETHUSD", "AAPL", "GOOGL", "TSLA", "MSFT", "AMZN", "NVDA"]
    
    print("=" * 80)
    print("COMPREHENSIVE TRADING SIGNALS REPORT")
    print("=" * 80)
    print(f"Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print("=" * 80)
    
    all_signals = []
    
    for symbol in symbols:
        # Generate mock prices (in real scenario, this would be real market data)
        base_prices = {
            "BTCUSD": 45000,
            "ETHUSD": 2800,
            "AAPL": 180,
            "GOOGL": 140,
            "TSLA": 250,
            "MSFT": 380,
            "AMZN": 155,
            "NVDA": 480
        }
        
        prices = generate_mock_prices(60, base_prices.get(symbol, 100), 0.025)
        signal = generator.generate_signal(symbol, prices)
        
        all_signals.append(signal)
        
        # Print signal
        print(f"\n{'=' * 40}")
        print(f"Symbol: {signal['symbol']}")
        print(f"{'=' * 40}")
        print(f"Current Price: ${signal['current_price']:,.2f}")
        print(f"Signal: {signal['signal']}")
        print(f"Strength: {signal['strength']}/100")
        print(f"Trend: {signal['trend']}")
        
        print(f"\nIndicators:")
        print(f"  RSI: {signal['indicators']['rsi']}")
        print(f"  MACD: {signal['indicators']['macd']['macd']} (Signal: {signal['indicators']['macd']['signal']})")
        print(f"  Bollinger Bands: Upper ${signal['indicators']['bollinger_bands']['upper']:,.2f} | Middle ${signal['indicators']['bollinger_bands']['middle']:,.2f} | Lower ${signal['indicators']['bollinger_bands']['lower']:,.2f}")
        print(f"  Support: ${signal['indicators']['support_resistance']['support']:,.2f} | Resistance: ${signal['indicators']['support_resistance']['resistance']:,.2f}")
        print(f"  SMA 20: ${signal['indicators']['sma_20']:,.2f} | SMA 50: ${signal['indicators']['sma_50']:,.2f}")
        
        if signal['reasons']:
            print(f"\nReasons: {', '.join(signal['reasons'])}")
        
        print(f"\nTrade Setup:")
        print(f"  Entry: ${signal['trade_setup']['entry']:,.2f}")
        print(f"  Target: ${signal['trade_setup']['target']:,.2f}")
        print(f"  Stop Loss: ${signal['trade_setup']['stop_loss']:,.2f}")
        print(f"  Risk/Reward: {signal['trade_setup']['risk_reward_ratio']}:1")
    
    # Summary
    print("\n" + "=" * 80)
    print("SIGNAL SUMMARY")
    print("=" * 80)
    
    buy_signals = [s for s in all_signals if s['signal'] == 'BUY']
    sell_signals = [s for s in all_signals if s['signal'] == 'SELL']
    hold_signals = [s for s in all_signals if s['signal'] == 'HOLD']
    
    print(f"Total Signals: {len(all_signals)}")
    print(f"  BUY: {len(buy_signals)}")
    print(f"  SELL: {len(sell_signals)}")
    print(f"  HOLD: {len(hold_signals)}")
    
    # Top recommendations
    sorted_signals = sorted(all_signals, key=lambda x: x['strength'], reverse=True)
    
    print("\nTOP RECOMMENDATIONS:")
    for i, sig in enumerate(sorted_signals[:3], 1):
        print(f"  {i}. {sig['symbol']} - {sig['signal']} (Strength: {sig['strength']}/100)")
    
    # Save to JSON
    output = {
        "generated_at": datetime.now().isoformat(),
        "signals": all_signals,
        "summary": {
            "total": len(all_signals),
            "buy": len(buy_signals),
            "sell": len(sell_signals),
            "hold": len(hold_signals)
        }
    }
    
    with open("trading_signals_output.json", "w") as f:
        json.dump(output, f, indent=2)
    
    print(f"\n\nDetailed signals saved to: trading_signals_output.json")
    print("=" * 80)

if __name__ == "__main__":
    main()