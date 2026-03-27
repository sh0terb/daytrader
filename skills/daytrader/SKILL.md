# daytrader Skill

Alpaca trading operations for OpenClaw agents. Provides standardized commands for stock, crypto, and options trading via Alpaca paper account.

## Setup

```bash
# Environment variables required (already configured)
ALPACA_API_KEY=PKGS2355H2R7GJTFFKD2H6UCR5
ALPACA_SECRET_KEY=<secret>
ALPACA_BASE_URL=https://paper-api.alpaca.markets
```

## Commands

### Account & Status

#### `!status` or `daytrader status`
Full account status including positions, buying power, circuit breaker status.

```json
{
  "account": {
    "equity": 97.89,
    "cash": 31.45,
    "buying_power": 31.45
  },
  "positions": [...],
  "circuit_breaker": {"tier": "green", "can_trade": true},
  "market_status": {"stocks": "closed", "crypto": "open"}
}
```

#### `!positions` or `daytrader positions`
List all open positions with PnL.

#### `!orders` or `daytrader orders`
List all open orders.

#### `!clock` or `daytrader clock`
Market clock - is market open?

### Trading

#### `!buy <symbol> <amount> [--limit <price>]`
Buy a symbol.

- `symbol`: Stock (AAPL), crypto (BTC/USD), or option (AAPL260328P00240000)
- `amount`: Dollar amount (e.g., "10") or quantity (e.g., "5 shares")
- `--limit <price>`: Limit order at specified price (default: market order)

Examples:
```
!buy AAPL 10           # Buy $10 of AAPL at market
!buy BTC/USD 20        # Buy $20 of BTC
!buy AAPL 1 share --limit 250   # Buy 1 share at $250 limit
!buy AAPL260309C00200000 1 --limit 0.05  # Buy 1 option contract
```

#### `!sell <symbol> <amount> [--limit <price>]` or `!sell <symbol> --all`
Sell a position.

- `--all`: Sell entire position
- `--limit <price>`: Limit order

Examples:
```
!sell ARBUSD --all              # Sell all ARBUSD
!sell CVX 0.05 shares           # Sell 0.05 shares
!sell DOTUSD 50% --limit 1.55   # Sell 50% at limit
```

#### `!cancel [<order_id>]` or `!cancel --all`
Cancel orders.

- No args: Cancel all open orders
- `<order_id>`: Cancel specific order

### Research

#### `!quote <symbol>` or `daytrader quote <symbol>`
Get current price quote for a symbol.

```
!quote AAPL
!quote BTC/USD
```

#### `!chain <underlying>` or `daytrader chain <underlying>`
Get options chain for underlying.

```
!chain AAPL
!chain TSLA
```

#### `!search <query>` or `daytrader search <query>`
Search for assets.

```
!search bitcoin
!search apple
```

### Risk Management

#### `!circuit` or `daytrader circuit`
Show circuit breaker status and daily PnL.

| Tier | Equity | Action |
|------|--------|--------|
| GREEN | >= $95 | Normal trading |
| YELLOW | $90-95 | Reduced sizing, 80% confidence minimum |
| RED | < $90 | Trading halted until manual reset |

#### `!set-stop <symbol> <price>`
Set a stop-loss alert for a position.

#### `!set-tp <symbol> <price>`
Set a take-profit target for a position.

## Agent Integration

Agents should use this skill for all Alpaca operations:

### Researcher Agent
```
!status              # Morning check
!quote BTC/USD       # Price check
!search semiconductor # Find trading opportunities
```

### Quant Agent
```
!chain AAPL          # Options analysis
!quote SPY            # Technical analysis
!status               # Buying power check before signals
```

### Executor Agent
```
!buy BTC/USD 10 --limit 97000    # Execute signal
!sell DOGEUSD --all              # Close position
!cancel --all                    # Clear orders
!circuit                         # Risk check
```

## Position Sizing Rules

The skill enforces these limits (from PRD):

| Limit | Value | Check |
|-------|-------|-------|
| Max daily deployment | 50% equity | `$50 on $100` |
| Max per trade | 10% equity | `$10 on $100` |
| Circuit breaker 1 | 5% loss | YELLOW - reduce sizes |
| Circuit breaker 2 | 10% loss | RED - halt 2h |
| Circuit breaker 3 | 15% loss | STOP - full halt |

## State Files

The skill maintains state files for agent coordination:

- `state/current_state.json` - Account snapshot, positions, prices
- `state/signals.json` - Pending signals from quant
- `state/trades_today.json` - Daily trade log

## Error Handling

The skill handles common errors:

| Error | Action |
|-------|--------|
| Insufficient buying power | Reject with suggested amount |
| Market closed (stocks) | Queue for open or suggest crypto |
| Invalid symbol | Suggest alternatives |
| Order rejected | Log and report to Discord |

## Discord Integration

Post to channel `1477961046093336678`:

- All executed trades
- Circuit breaker triggers
- Daily/weekly recaps

Use `message` tool:
```
message action=send channel=discord to=1477961046093336678 message="..."
```

## Examples

### Morning Status Check
```bash
daytrader status
# Returns equity, positions, buying power, circuit breaker

daytrader clock
# Returns market open/closed status for stocks
```

### Execute a Signal
```bash
# Step 1: Check buying power
daytrader status

# Step 2: Execute
daytrader buy ETH/USD 10 --limit 2000

# Step 3: Set stops
daytrader set-stop ETHUSD 1900
daytrader set-tp ETHUSD 2100
```

### Close Positions at End of Day
```bash
# Get positions
daytrader positions

# Close all stocks before market close
daytrader sell CVX --all
daytrader cancel --all
```

## Implementation Notes

- Uses Alpaca REST API directly (curl commands)
- Paper trading account only (live requires config change)
- All prices in USD
- Crypto settles instantly, stocks T+1
- Options require Level 3 approval (enabled)

## File Location

`~/.openclaw/workspace/skills/daytrader/SKILL.md`

Agents reference this via:
```
read workspace/skills/daytrader/SKILL.md
```