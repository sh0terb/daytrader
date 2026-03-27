import sys
sys.path.insert(0, '/home/sh0ter/.openclaw/workspace/daytrader')

from src.broker.alpaca_broker import AlpacaBroker

b = AlpacaBroker()
acc = b.get_account()

print(f"Cash: ${acc.cash}")
print(f"Buying Power: ${acc.buying_power}")
print(f"Portfolio Value: ${acc.portfolio_value}")
print(f"Equity: ${acc.equity}")
print(f"Long Market Value: ${acc.long_market_value}")
print()
print("Positions:")
for p in b.get_positions():
    print(f"  {p.symbol}: {p.qty} @ ${p.avg_entry_price} (current: ${p.current_price}, unrealized_pl: ${p.unrealized_pl})")