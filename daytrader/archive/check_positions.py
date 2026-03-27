import os
from alpaca.trading.client import TradingClient

api_key = os.environ.get('ALPACA_API_KEY', 'PKR7VBG2TTPSL4G7JAHG')
secret_key = os.environ.get('ALPACA_SECRET_KEY', '7Kt0m4eTQfzlRz8gWa6pV9FxXf7nRz4mNvCvTjQn')

client = TradingClient(api_key, secret_key, paper=True)

# Get positions
positions = client.get_all_positions()
print('=== CURRENT POSITIONS ===')
for p in positions:
    print(f'{p.symbol}: {p.qty} @ ${float(p.avg_entry_price):.2f} | Current: ${float(p.current_price):.2f} | PnL: {float(p.unrealized_plpc)*100:.2f}% | Value: ${float(p.market_value):.2f}')

# Get account
account = client.get_account()
print('\n=== ACCOUNT ===')
print(f'Equity: ${float(account.equity):.2f}')
print(f'Cash: ${float(account.cash):.2f}')
print(f'Deployed: ${float(account.equity) - float(account.cash):.2f}')