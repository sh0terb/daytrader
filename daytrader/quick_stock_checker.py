#!/usr/bin/env python3
"""
Quick Stock Price Checker
Fetches current prices for MSFT, NFLX, F, SPY, and QQQ
"""

import yfinance as yf
from datetime import datetime

def get_stock_prices():
    """Fetch current prices for the specified stocks"""
    
    # Your portfolio
    stocks = {
        'MSFT': {'name': 'Microsoft', 'shares': 100, 'avg_cost': 150.00},
        'NFLX': {'name': 'Netflix', 'shares': 50, 'avg_cost': 180.00},
        'F': {'name': 'Ford', 'shares': 200, 'avg_cost': 12.00},
        'SPY': {'name': 'SPDR S&P 500 ETF', 'shares': 75, 'avg_cost': 380.00},
        'QQQ': {'name': 'Invesco QQQ Trust', 'shares': 60, 'avg_cost': 290.00}
    }
    
    print("📈 STOCK PORTFOLIO TRACKER")
    print(f"Date: {datetime.now().strftime('%B %d, %Y')}")
    print("=" * 70)
    
    total_value = 0
    total_cost = 0
    
    for symbol, info in stocks.items():
        try:
            ticker = yf.Ticker(symbol)
            stock_info = ticker.info
            
            # Get current price
            current_price = stock_info.get('currentPrice') or stock_info.get('regularMarketPrice')
            
            if current_price:
                shares = info['shares']
                avg_cost = info['avg_cost']
                market_value = shares * current_price
                cost_basis = shares * avg_cost
                gain_loss = market_value - cost_basis
                gain_loss_pct = (gain_loss / cost_basis) * 100
                
                total_value += market_value
                total_cost += cost_basis
                
                print(f"\n{symbol} - {info['name']}")
                print(f"  Shares: {shares:,} | Avg Cost: ${avg_cost:.2f}")
                print(f"  Current Price: ${current_price:.2f}")
                print(f"  Market Value: ${market_value:,.2f}")
                
                if gain_loss >= 0:
                    print(f"  Gain: ${gain_loss:,.2f} (+{gain_loss_pct:.2f}%) ✅")
                else:
                    print(f"  Loss: ${gain_loss:,.2f} ({gain_loss_pct:.2f}%) ❌")
            else:
                print(f"\n{symbol} - Could not fetch price ❌")
                
        except Exception as e:
            print(f"\n{symbol} - Error: {str(e)} ❌")
    
    # Portfolio summary
    print("\n" + "=" * 70)
    print("PORTFOLIO SUMMARY")
    print("=" * 70)
    print(f"Total Market Value: ${total_value:,.2f}")
    print(f"Total Cost Basis:   ${total_cost:,.2f}")
    
    total_gain_loss = total_value - total_cost
    total_return_pct = (total_gain_loss / total_cost) * 100 if total_cost > 0 else 0
    
    if total_gain_loss >= 0:
        print(f"Total Gain:         ${total_gain_loss:,.2f} (+{total_return_pct:.2f}%) ✅")
    else:
        print(f"Total Loss:         ${total_gain_loss:,.2f} ({total_return_pct:.2f}%) ❌")
    
    print("=" * 70)

if __name__ == "__main__":
    try:
        get_stock_prices()
    except ImportError:
        print("Installing yfinance...")
        import subprocess
        import sys
        subprocess.check_call([sys.executable, "-m", "pip", "install", "yfinance"])
        get_stock_prices()
    except Exception as e:
        print(f"Error: {str(e)}")