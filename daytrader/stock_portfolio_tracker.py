import yfinance as yf
import pandas as pd
from datetime import datetime, timedelta
import json

class StockPortfolio:
    def __init__(self):
        self.portfolio = {
            'MSFT': {'shares': 100, 'avg_cost': 150.00},
            'NFLX': {'shares': 50, 'avg_cost': 180.00},
            'F': {'shares': 200, 'avg_cost': 12.00},
            'SPY': {'shares': 75, 'avg_cost': 380.00},
            'QQQ': {'shares': 60, 'avg_cost': 290.00}
        }
        
    def get_current_prices(self):
        """Fetch current stock prices using yfinance"""
        symbols = list(self.portfolio.keys())
        current_prices = {}
        
        for symbol in symbols:
            try:
                ticker = yf.Ticker(symbol)
                info = ticker.info
                
                # Try to get current price from different fields
                current_price = info.get('currentPrice') or info.get('regularMarketPrice') or info.get('previousClose')
                
                if current_price:
                    current_prices[symbol] = current_price
                    print(f"✓ {symbol}: ${current_price:.2f}")
                else:
                    print(f"✗ Could not fetch price for {symbol}")
                    
            except Exception as e:
                print(f"✗ Error fetching {symbol}: {str(e)}")
                
        return current_prices
    
    def calculate_portfolio_value(self, current_prices):
        """Calculate total portfolio value and individual positions"""
        total_value = 0
        total_cost = 0
        results = []
        
        for symbol, data in self.portfolio.items():
            if symbol in current_prices:
                current_price = current_prices[symbol]
                shares = data['shares']
                avg_cost = data['avg_cost']
                
                market_value = shares * current_price
                cost_basis = shares * avg_cost
                gain_loss = market_value - cost_basis
                gain_loss_pct = (gain_loss / cost_basis) * 100 if cost_basis > 0 else 0
                
                total_value += market_value
                total_cost += cost_basis
                
                results.append({
                    'Symbol': symbol,
                    'Shares': shares,
                    'Avg Cost': f"${avg_cost:.2f}",
                    'Current Price': f"${current_price:.2f}",
                    'Market Value': f"${market_value:,.2f}",
                    'Gain/Loss': f"${gain_loss:,.2f}",
                    'Return %': f"{gain_loss_pct:.2f}%"
                })
        
        return results, total_value, total_cost
    
    def display_portfolio_summary(self):
        """Display comprehensive portfolio summary"""
        print("=" * 80)
        print("STOCK PORTFOLIO TRACKER")
        print(f"As of: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        print("=" * 80)
        
        # Get current prices
        print("\nFetching current prices...")
        current_prices = self.get_current_prices()
        
        if not current_prices:
            print("❌ Could not fetch any stock prices. Please check your internet connection.")
            return
        
        # Calculate portfolio metrics
        results, total_value, total_cost = self.calculate_portfolio_value(current_prices)
        total_gain_loss = total_value - total_cost
        total_return_pct = (total_gain_loss / total_cost) * 100 if total_cost > 0 else 0
        
        # Display individual positions
        print("\n" + "=" * 80)
        print("INDIVIDUAL POSITIONS")
        print("=" * 80)
        
        df = pd.DataFrame(results)
        if not df.empty:
            print(df.to_string(index=False))
        
        # Display portfolio summary
        print("\n" + "=" * 80)
        print("PORTFOLIO SUMMARY")
        print("=" * 80)
        print(f"Total Market Value:    ${total_value:,.2f}")
        print(f"Total Cost Basis:      ${total_cost:,.2f}")
        print(f"Total Gain/Loss:       ${total_gain_loss:,.2f}")
        print(f"Total Return:          {total_return_pct:.2f}%")
        print("=" * 80)
        
        # Save results to file
        self.save_results(results, total_value, total_cost, total_gain_loss, total_return_pct)
        
        return {
            'positions': results,
            'total_value': total_value,
            'total_cost': total_cost,
            'total_gain_loss': total_gain_loss,
            'total_return_pct': total_return_pct
        }
    
    def save_results(self, positions, total_value, total_cost, total_gain_loss, total_return_pct):
        """Save portfolio results to JSON and CSV files"""
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        
        # Prepare data for JSON
        portfolio_data = {
            'timestamp': datetime.now().isoformat(),
            'positions': positions,
            'summary': {
                'total_value': total_value,
                'total_cost': total_cost,
                'total_gain_loss': total_gain_loss,
                'total_return_pct': total_return_pct
            }
        }
        
        # Save to JSON
        json_filename = f'portfolio_{timestamp}.json'
        with open(json_filename, 'w') as f:
            json.dump(portfolio_data, f, indent=2)
        print(f"\n✓ Results saved to {json_filename}")
        
        # Save to CSV
        csv_filename = f'portfolio_{timestamp}.csv'
        df = pd.DataFrame(positions)
        df.to_csv(csv_filename, index=False)
        print(f"✓ Results saved to {csv_filename}")
    
    def add_stock(self, symbol, shares, avg_cost):
        """Add a new stock to the portfolio"""
        self.portfolio[symbol.upper()] = {
            'shares': shares,
            'avg_cost': avg_cost
        }
        print(f"✓ Added {shares} shares of {symbol.upper()} at ${avg_cost:.2f}")
    
    def remove_stock(self, symbol):
        """Remove a stock from the portfolio"""
        symbol = symbol.upper()
        if symbol in self.portfolio:
            del self.portfolio[symbol]
            print(f"✓ Removed {symbol} from portfolio")
        else:
            print(f"❌ {symbol} not found in portfolio")
    
    def update_stock(self, symbol, shares=None, avg_cost=None):
        """Update shares or average cost for a stock"""
        symbol = symbol.upper()
        if symbol in self.portfolio:
            if shares is not None:
                self.portfolio[symbol]['shares'] = shares
            if avg_cost is not None:
                self.portfolio[symbol]['avg_cost'] = avg_cost
            print(f"✓ Updated {symbol}: {shares or self.portfolio[symbol]['shares']} shares, ${avg_cost or self.portfolio[symbol]['avg_cost']:.2f}")
        else:
            print(f"❌ {symbol} not found in portfolio")


def main():
    """Main function to run the portfolio tracker"""
    print("Welcome to Stock Portfolio Tracker!")
    print("=" * 50)
    
    # Initialize portfolio
    portfolio = StockPortfolio()
    
    # Display menu
    while True:
        print("\nOptions:")
        print("1. View Portfolio Summary")
        print("2. Add Stock")
        print("3. Remove Stock")
        print("4. Update Stock")
        print("5. Exit")
        
        choice = input("\nEnter your choice (1-5): ").strip()
        
        if choice == '1':
            portfolio.display_portfolio_summary()
        elif choice == '2':
            symbol = input("Enter stock symbol: ").strip()
            try:
                shares = float(input("Enter number of shares: ").strip())
                avg_cost = float(input("Enter average cost per share: ").strip())
                portfolio.add_stock(symbol, shares, avg_cost)
            except ValueError:
                print("❌ Invalid input. Please enter numeric values for shares and cost.")
        elif choice == '3':
            symbol = input("Enter stock symbol to remove: ").strip()
            portfolio.remove_stock(symbol)
        elif choice == '4':
            symbol = input("Enter stock symbol to update: ").strip()
            shares_input = input("Enter new number of shares (press Enter to keep current): ").strip()
            cost_input = input("Enter new average cost (press Enter to keep current): ").strip()
            
            shares = float(shares_input) if shares_input else None
            avg_cost = float(cost_input) if cost_input else None
            
            portfolio.update_stock(symbol, shares, avg_cost)
        elif choice == '5':
            print("\nThank you for using Stock Portfolio Tracker!")
            break
        else:
            print("❌ Invalid choice. Please select 1-5.")


if __name__ == "__main__":
    # Check if yfinance is installed
    try:
        import yfinance
    except ImportError:
        print("Installing required package: yfinance")
        import subprocess
        import sys
        subprocess.check_call([sys.executable, "-m", "pip", "install", "yfinance"])
        import yfinance
    
    # Run the main program
    main()