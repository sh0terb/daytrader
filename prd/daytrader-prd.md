# Product Requirements Document: OpenClaw Autonomous Daytrader
**Version:** 1.0  
**Date:** March 2, 2026  
**Status:** Ready for Implementation  

---

## Executive Summary

An autonomous multi-agent trading system built on OpenClaw that operates across three specialized agents (Researcher, Quant, Executor) to perform pre-market research, intraday signal generation, and risk-managed trade execution using Alpaca's paper trading API. The system targets modest returns through a hybrid short/medium/long strategy while maintaining strict risk controls.

---

## Architecture Overview

### Multi-Agent System
```
┌─────────────────────────────────────────────────────────────┐
│                    OPENCLAW GATEWAY                         │
└─────────────────────────────────────────────────────────────┘
                            │
        ┌───────────────────┼───────────────────┐
        ▼                   ▼                   ▼
┌──────────────┐    ┌──────────────┐    ┌─────────────────┐
│  RESEARCHER  │───►│    QUANT     │───►│   EXECUTOR      │
│   (Agent 1)  │    │   (Agent 2)  │    │   (Agent 3)     │
└──────────────┘    └──────────────┘    └─────────────────┘
   4:00 AM EST        Every 15 min           Every 5 min
   Pre-market          Market hours         Market hours
   Cron job           Heartbeat            Heartbeat
```

---

## Technical Specifications

### Core Configuration
- **Discord Channel:** 1477961046093336678
- **Starting Capital:** $100.00
- **Broker:** Alpaca (Paper Trading initially)
- **LLM Models:** ollama-cloud/kimi-k2.5 (via token-swap middleware)
- **State Storage:** SQLite + OpenClaw built-in memory

### Risk Management Framework

#### Daily Deployment Limits
- **Maximum Daily Deployment:** 50% of total equity ($50 max on day 1)
- **Maximum Per Trade:** 10% of total equity ($10 max per trade)
- **Options:** Long calls/puts only (no writing)
- **Crypto:** Instant settlement, separate allocation pool

#### Tiered Circuit Breakers

| Loss Level | Action | Recovery |
|------------|--------|----------|
| **5%** ($95 equity) | Switch to conservative mode: Reduce position sizes by 50%, only high-confidence signals (80%+) | Auto-resets next session if profitable |
| **10%** ($90 equity) | Trading timeout: Halt for 2 hours, then only "safe re-entries" (defined as trades with 3+ confluence factors) | Manual review required to resume normal trading |
| **15%** ($85 equity) | **SESSION STOP**: Complete halt, liquidate day-trade positions, alert human | Manual reset required before next trading day |

---

## Agent Specifications

### Agent 1: Researcher (`daytrader-researcher`)

**Purpose:** Market intelligence gathering during off-hours

**Schedule:** 
- Cron: `0 4 * * 1-5` (4:00 AM EST, pre-market)
- Additional: Continuous monitoring for 24/7 crypto markets

**Core Responsibilities:**
1. Scrape macro-economic news (Fed, earnings, geopolitical)
2. Analyze sector sentiment via web search
3. Monitor social sentiment (Reddit, Twitter via free APIs)
4. Identify top gainers/losers from pre-market data
5. Cross-reference multiple sources for validation
6. Generate "Morning Briefing" with 3-5 tickers

**Output Format:**
```markdown
# Morning Briefing - {DATE}

## Market Context
- [Macro events summary]

## Watchlist (3-5 tickers)
1. **{TICKER}** | Sentiment: {Bullish/Neutral/Bearish} | Risk: {Low/Med/High}
   - Catalyst: [Brief description]
   - Volume: [Pre-market volume]
   - Technical Setup: [Brief]

## Sector Rotation
- [Hot sectors]
- [Cooling sectors]

## Crypto Opportunities
- [24/7 market opportunities]
```

**Required Tools:**
- `web_search` (DuckDuckGo)
- `yfinance` (OHLCV data)
- `finnhub` (News, sentiment APIs)
- `read`, `write` (File I/O)

---

### Agent 2: Quant (`daytrader-quant`)

**Purpose:** Technical analysis and signal generation

**Schedule:**
- Heartbeat: Every 15 minutes during market hours (9:30 AM - 4:00 PM EST)
- Active monitoring of 24/7 crypto markets

**Core Responsibilities:**
1. Read Researcher's briefing
2. Pull real-time technical data (RSI, MACD, VWAP, volume)
3. Analyze price action and patterns
4. Generate structured trade signals
5. Consider T+1 settlement constraints
6. Prioritize liquid options with tight spreads

**Signal Output Format:**
```json
{
  "timestamp": "2026-03-02T09:45:00Z",
  "signal_id": "sig-uuid",
  "signal_type": "BUY_CALL",
  "ticker": "AAPL",
  "underlying_price": 150.25,
  "option_details": {
    "strike": 155,
    "expiry": "2026-03-07",
    "premium": 2.50
  },
  "entry": 150.30,
  "stop_loss": 148.00,
  "target": 155.00,
  "position_size": 8.50,
  "confidence": 85,
  "timeframe": "short",
  "confluence_factors": [
    "RSI oversold bounce",
    "Volume spike 150%",
    "Support at $148",
    "Positive sector sentiment"
  ],
  "risk_reward": 1.8,
  "max_loss": 2.30,
  "max_gain": 4.70
}
```

**Required Tools:**
- `yfinance` (Real-time data)
- `technical_indicators` (RSI, MACD, VWAP calculations)
- `alpaca_get_account` (Balance checks)
- `alpaca_get_positions` (Current holdings)
- `sqlite_query` (Trade history)
- `read`, `write` (File I/O)

---

### Agent 3: Executor (`daytrader-executor`)

**Purpose:** Risk validation, trade execution, reporting

**Schedule:**
- Heartbeat: Every 5 minutes (check for pending signals)
- Cron: Daily/Weekly/Monthly/Quarterly recaps

**Core Responsibilities:**

#### Pre-Execution Validation (MANDATORY)
Before ANY trade:
1. ✅ Market status check (open/closed)
2. ✅ Settled cash verification
3. ✅ 50% daily deployment limit check
4. ✅ Watchlist approval verification
5. ✅ Position size validation (≤10%)
6. ✅ Circuit breaker status check

#### Execution Logic
```python
def validate_and_execute(signal):
    # Check circuit breaker
    if daily_loss >= 15%:
        return HALT_SESSION
    
    if daily_loss >= 10%:
        if not is_safe_reentry(signal):
            return SKIP
        else:
            signal.confidence_threshold = 90%
    
    if daily_loss >= 5%:
        signal.position_size *= 0.5
        signal.confidence_threshold = 80%
    
    # Check deployment limit
    if deployed_today + signal.position_size > 0.5 * total_equity:
        return SKIP
    
    # Execute via Alpaca API
    order = place_order(signal)
    
    # Log to SQLite
    log_trade(order)
    
    # Post to Discord
    post_to_discord(order)
    
    return SUCCESS
```

**Recap Schedules:**
| Type | Cron | Content |
|------|------|---------|
| Daily | `0 16 * * 1-5` | PnL, trades, positions, cash available, circuit status |
| Weekly | `30 16 * * 5` | Weekly rollup, win rate, best/worst trades |
| Monthly | `0 16 1 * *` | Monthly performance, strategy review |
| Quarterly | `0 16 1 1,4,7,10 *` | Quarterly analysis, adaptation recommendations |

**Required Tools:**
- `alpaca_get_account`, `alpaca_get_positions`, `alpaca_get_orders`
- `alpaca_place_order`
- `sqlite_query`, `sqlite_insert`, `sqlite_update`
- `discord_send_message`
- `calculate_position_size`
- `read`, `write`

---

## Data Architecture

### SQLite Schema

```sql
-- trades table
CREATE TABLE trades (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,
    session_date DATE DEFAULT CURRENT_DATE,
    ticker TEXT NOT NULL,
    action TEXT NOT NULL, -- BUY_CALL, BUY_PUT, BUY_CRYPTO, SELL, BUY_STOCK
    asset_type TEXT NOT NULL, -- STOCK, OPTION, CRYPTO
    quantity REAL NOT NULL,
    entry_price REAL NOT NULL,
    exit_price REAL,
    total_amount REAL NOT NULL,
    status TEXT NOT NULL, -- pending, filled, cancelled, error, closed
    pnl REAL, -- realized PnL
    pnl_percent REAL,
    stop_loss REAL,
    target_price REAL,
    confidence INTEGER,
    confluence_count INTEGER,
    signal_id TEXT,
    agent_id TEXT NOT NULL,
    session_id TEXT,
    notes TEXT
);

-- positions table (current open positions)
CREATE TABLE positions (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    trade_id INTEGER REFERENCES trades(id),
    ticker TEXT NOT NULL UNIQUE,
    asset_type TEXT NOT NULL,
    quantity REAL NOT NULL,
    avg_entry_price REAL NOT NULL,
    current_price REAL,
    unrealized_pnl REAL,
    unrealized_pnl_percent REAL,
    stop_loss REAL,
    target_price REAL,
    opened_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    updated_at DATETIME DEFAULT CURRENT_TIMESTAMP
);

-- daily_summary table
CREATE TABLE daily_summary (
    date DATE PRIMARY KEY,
    starting_equity REAL,
    ending_equity REAL,
    realized_pnl REAL,
    unrealized_pnl REAL,
    total_trades INTEGER,
    winning_trades INTEGER,
    losing_trades INTEGER,
    win_rate REAL,
    max_drawdown REAL,
    deployed_amount REAL,
    available_cash REAL,
    circuit_breaker_level INTEGER -- 0=none, 1=5%, 2=10%, 3=15%
);

-- circuit_breaker_log
CREATE TABLE circuit_breaker_log (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    triggered_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    level INTEGER NOT NULL, -- 1, 2, or 3
    equity_at_trigger REAL,
    loss_percent REAL,
    action_taken TEXT,
    reset_at DATETIME,
    reset_by TEXT
);

-- signals table (pending and executed)
CREATE TABLE signals (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    signal_id TEXT UNIQUE,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    ticker TEXT NOT NULL,
    signal_type TEXT NOT NULL,
    entry_price REAL,
    stop_loss REAL,
    target_price REAL,
    position_size REAL,
    confidence INTEGER,
    confluence_factors TEXT, -- JSON array
    status TEXT, -- pending, approved, rejected, executed, expired
    rejected_reason TEXT,
    executed_trade_id INTEGER REFERENCES trades(id)
);
```

---

## Allocation Methodology

### Dynamic Position Sizing

Based on available equity and trade opportunities:

```python
def calculate_allocation(equity, opportunities):
    """
    opportunities: list of valid signals for the day
    """
    total_available = equity * 0.50  # 50% daily limit
    
    if len(opportunities) == 0:
        return {}
    
    # Weight by confidence and confluence
    total_weight = sum(op.confidence * op.confluence_count for op in opportunities)
    
    allocations = {}
    for op in opportunities:
        weight = (op.confidence * op.confluence_count) / total_weight
        allocations[op.ticker] = min(
            total_available * weight,
            equity * 0.10  # Max 10% per trade
        )
    
    return allocations
```

### Crypto vs Traditional Split
- **Traditional (Stocks/Options):** Up to 50% of daily allocation
- **Crypto:** Separate 25% allocation (due to 24/7 nature and instant settlement)
- **Reserve:** 25% kept in cash for opportunities/opportunistic trades

---

## OpenClaw Configuration

### Agent Configurations

```json
// ~/.openclaw/agents/daytrader-researcher.json
{
  "id": "daytrader-researcher",
  "name": "Daytrader Researcher",
  "description": "Pre-market intelligence and watchlist generation",
  "systemPrompt": "file://workspace/daytrader/prompts/researcher-system.md",
  "model": "ollama-cloud/kimi-k2.5",
  "provider": "ollama",
  "workspace": "~/workspace/daytrader/researcher",
  "tools": [
    "web_search",
    "yfinance",
    "finnhub_news",
    "read",
    "write",
    "bash"
  ],
  "environment": {
    "FINNHUB_API_KEY": "${FINNHUB_API_KEY}",
    "RESEARCH_OUTPUT_DIR": "~/workspace/daytrader/research"
  },
  "schedules": [
    {
      "type": "cron",
      "expression": "0 4 * * 1-5",
      "description": "Pre-market research (4:00 AM EST)",
      "timezone": "America/New_York"
    },
    {
      "type": "cron",
      "expression": "0 */6 * * *",
      "description": "Crypto market check (every 6 hours)",
      "timezone": "America/New_York"
    }
  ],
  "memory": {
    "enabled": true,
    "type": "sqlite",
    "path": "~/workspace/daytrader/memory/researcher.db"
  }
}
```

```json
// ~/.openclaw/agents/daytrader-quant.json
{
  "id": "daytrader-quant",
  "name": "Daytrader Quant",
  "description": "Technical analysis and signal generation",
  "systemPrompt": "file://workspace/daytrader/prompts/quant-system.md",
  "model": "ollama-cloud/kimi-k2.5",
  "provider": "ollama",
  "workspace": "~/workspace/daytrader/quant",
  "tools": [
    "yfinance",
    "technical_indicators",
    "alpaca_get_account",
    "alpaca_get_positions",
    "sqlite_query",
    "read",
    "write",
    "bash"
  ],
  "environment": {
    "ALPACA_API_KEY": "${ALPACA_API_KEY}",
    "ALPACA_SECRET_KEY": "${ALPACA_SECRET_KEY}",
    "SIGNAL_OUTPUT_DIR": "~/workspace/daytrader/signals",
    "DB_PATH": "~/workspace/daytrader/db/trades.db"
  },
  "schedules": [
    {
      "type": "heartbeat",
      "interval": "15m",
      "description": "Market hours signal generation",
      "activeHours": "09:30-16:00",
      "timezone": "America/New_York",
      "days": "1-5"
    },
    {
      "type": "heartbeat",
      "interval": "30m",
      "description": "Crypto monitoring (24/7)",
      "timezone": "America/New_York"
    }
  ],
  "dependencies": ["daytrader-researcher"],
  "memory": {
    "enabled": true,
    "type": "sqlite",
    "path": "~/workspace/daytrader/memory/quant.db"
  }
}
```

```json
// ~/.openclaw/agents/daytrader-executor.json
{
  "id": "daytrader-executor",
  "name": "Daytrader Risk Manager",
  "description": "Risk validation, trade execution, and reporting",
  "systemPrompt": "file://workspace/daytrader/prompts/executor-system.md",
  "model": "ollama-cloud/kimi-k2.5",
  "provider": "ollama",
  "workspace": "~/workspace/daytrader/executor",
  "tools": [
    "alpaca_get_account",
    "alpaca_get_positions",
    "alpaca_get_orders",
    "alpaca_place_order",
    "sqlite_query",
    "sqlite_insert",
    "sqlite_update",
    "discord_send_message",
    "calculate_position_size",
    "read",
    "write",
    "bash"
  ],
  "environment": {
    "ALPACA_API_KEY": "${ALPACA_API_KEY}",
    "ALPACA_SECRET_KEY": "${ALPACA_SECRET_KEY}",
    "DISCORD_CHANNEL_ID": "1477961046093336678",
    "DB_PATH": "~/workspace/daytrader/db/trades.db",
    "MAX_DAILY_DEPLOYMENT": "0.50",
    "MAX_PER_TRADE": "0.10",
    "CIRCUIT_BREAKER_5": "5",
    "CIRCUIT_BREAKER_10": "10",
    "CIRCUIT_BREAKER_15": "15",
    "STARTING_EQUITY": "100.00"
  },
  "schedules": [
    {
      "type": "heartbeat",
      "interval": "5m",
      "description": "Check for pending signals",
      "activeHours": "09:30-16:00",
      "timezone": "America/New_York",
      "days": "1-5"
    },
    {
      "type": "cron",
      "expression": "0 16 * * 1-5",
      "description": "Daily recap",
      "timezone": "America/New_York"
    },
    {
      "type": "cron",
      "expression": "30 16 * * 5",
      "description": "Weekly recap",
      "timezone": "America/New_York"
    },
    {
      "type": "cron",
      "expression": "0 16 1 * *",
      "description": "Monthly recap",
      "timezone": "America/New_York"
    },
    {
      "type": "cron",
      "expression": "0 16 1 1,4,7,10 *",
      "description": "Quarterly recap",
      "timezone": "America/New_York"
    }
  ],
  "dependencies": ["daytrader-quant"],
  "memory": {
    "enabled": true,
    "type": "sqlite",
    "path": "~/workspace/daytrader/memory/executor.db"
  },
  "discord": {
    "enabled": true,
    "channelId": "1477961046093336678",
    "notifyOn": ["trade", "circuit_breaker", "daily_recap", "error"]
  }
}
```

---

## Implementation Task Breakdown

### Phase 1: Foundation (Tasks 1-10)

| Task | ID | Description | Estimated Hours | Dependencies |
|------|-----|-------------|-----------------|--------------|
| **1.1** | ENV-001 | Create project directory structure (`~/workspace/daytrader/{agents,db,prompts,research,signals,memory}`) | 0.5 | None |
| **1.2** | ENV-002 | Create SQLite database with full schema (trades, positions, daily_summary, circuit_breaker_log, signals tables) | 2 | ENV-001 |
| **1.3** | ENV-003 | Set up Python virtual environment with dependencies (alpaca-trade-api, yfinance, pandas, sqlite3, requests) | 1 | ENV-001 |
| **1.4** | ENV-004 | Create Alpaca paper trading account and generate API keys | 1 | None |
| **1.5** | ENV-005 | Configure environment variables file (`.env`) with API keys and Discord channel | 0.5 | ENV-004 |
| **1.6** | ENV-006 | Create helper modules: `db.py` (SQLite wrapper), `alpaca_client.py` (API wrapper), `risk_manager.py` (circuit breaker logic) | 4 | ENV-002, ENV-003 |
| **1.7** | ENV-007 | Create technical indicators module (`indicators.py` with RSI, MACD, VWAP, Bollinger Bands) | 3 | ENV-003 |
| **1.8** | ENV-008 | Create position sizing calculator (`position_sizing.py` with allocation methodology) | 2 | ENV-006 |
| **1.9** | ENV-009 | Create Discord webhook integration module (`discord_notifier.py`) | 1.5 | ENV-005 |
| **1.10** | ENV-010 | Test all infrastructure modules with unit tests | 3 | ENV-006 through ENV-009 |

**Phase 1 Total: 18.5 hours**

---

### Phase 2: Agent Development (Tasks 11-25)

#### Agent 1: Researcher

| Task | ID | Description | Estimated Hours | Dependencies |
|------|-----|-------------|-----------------|--------------|
| **2.1** | RES-001 | Write researcher system prompt (`prompts/researcher-system.md`) | 2 | None |
| **2.2** | RES-002 | Implement web scraping module for financial news (Yahoo, Bloomberg, etc.) | 3 | ENV-007 |
| **2.3** | RES-003 | Implement Finnhub news API integration | 2 | ENV-003 |
| **2.4** | RES-004 | Create pre-market screener (top gainers/losers, volume spikes) | 3 | ENV-007 |
| **2.5** | RES-005 | Implement sentiment analysis aggregation | 2 | RES-002, RES-003 |
| **2.6** | RES-006 | Create Morning Briefing generator (Markdown format) | 2 | RES-004, RES-005 |
| **2.7** | RES-007 | Build crypto market monitoring (separate from equities) | 2 | RES-006 |
| **2.8** | RES-008 | Create OpenClaw tool definitions for researcher | 2 | Phase 1 |
| **2.9** | RES-009 | Test researcher agent end-to-end | 3 | RES-001 through RES-008 |

**Agent 1 Total: 21 hours**

#### Agent 2: Quant

| Task | ID | Description | Estimated Hours | Dependencies |
|------|-----|-------------|-----------------|--------------|
| **2.10** | QNT-001 | Write quant system prompt (`prompts/quant-system.md`) | 2 | None |
| **2.11** | QNT-002 | Implement signal generator with technical analysis | 4 | ENV-007 |
| **2.12** | QNT-003 | Create signal validation (checks against watchlist) | 2 | QNT-002 |
| **2.13** | QNT-004 | Implement options chain analysis (delta, gamma, IV) | 3 | QNT-002 |
| **2.14** | QNT-005 | Create risk/reward calculator for each signal | 2 | QNT-002 |
| **2.15** | QNT-006 | Build confluence factor analyzer | 2 | QNT-002 |
| **2.16** | QNT-007 | Create signal persistence layer (SQLite signals table) | 1.5 | ENV-002 |
| **2.17** | QNT-008 | Implement crypto signal detection | 2 | QNT-002 |
| **2.18** | QNT-009 | Create OpenClaw tool definitions for quant | 2 | Phase 1 |
| **2.19** | QNT-010 | Test quant agent end-to-end | 3 | QNT-001 through QNT-009 |

**Agent 2 Total: 23.5 hours**

#### Agent 3: Executor

| Task | ID | Description | Estimated Hours | Dependencies |
|------|-----|-------------|-----------------|--------------|
| **2.20** | EXC-001 | Write executor system prompt (`prompts/executor-system.md`) | 2 | None |
| **2.21** | EXC-002 | Implement pre-execution validation pipeline | 3 | ENV-006 |
| **2.22** | EXC-003 | Build tiered circuit breaker logic | 4 | EXC-002 |
| **2.23** | EXC-004 | Create position sizing enforcer (50% daily, 10% per trade) | 2 | ENV-008 |
| **2.24** | EXC-005 | Implement Alpaca order placement with error handling | 3 | ENV-006 |
| **2.25** | EXC-006 | Create Discord notification system for all trade events | 2 | ENV-009 |
| **2.26** | EXC-007 | Create daily/weekly/monthly/quarterly recap generators | 4 | ENV-002 |
| **2.27** | EXC-008 | Build trade logging and PnL tracking | 2 | ENV-002 |
| **2.28** | EXC-009 | Create OpenClaw tool definitions for executor | 2 | Phase 1 |
| **2.29** | EXC-010 | Test executor agent end-to-end | 3 | EXC-001 through EXC-009 |

**Agent 3 Total: 27 hours**

---

### Phase 3: Integration & Testing (Tasks 26-35)

| Task | ID | Description | Estimated Hours | Dependencies |
|------|-----|-------------|-----------------|--------------|
| **3.1** | INT-001 | Create OpenClaw agent configuration files (3 JSON configs) | 2 | All Agent tasks |
| **3.2** | INT-002 | Implement agent-to-agent communication (briefing → signal → execution flow) | 3 | INT-001 |
| **3.3** | INT-003 | Set up cron jobs in OpenClaw for all schedules | 1 | INT-001 |
| **3.4** | INT-004 | Create agent dependency management (researcher → quant → executor) | 2 | INT-002 |
| **3.5** | INT-005 | Build comprehensive integration test suite | 4 | INT-004 |
| **3.6** | INT-006 | Run paper trading simulation (1 week backtest + 1 week live paper) | 8 | INT-005 |
| **3.7** | INT-007 | Create monitoring dashboard (optional, can use Discord as UI) | 4 | INT-006 |
| **3.8** | INT-008 | Write user documentation and runbook | 3 | INT-006 |
| **3.9** | INT-009 | Security audit (API keys, credentials, permissions) | 2 | INT-008 |
| **3.10** | INT-010 | Final system test and go-live preparation | 4 | INT-009 |

**Phase 3 Total: 33 hours**

---

### Summary

| Phase | Tasks | Hours |
|-------|-------|-------|
| Phase 1: Foundation | 10 | 18.5 |
| Phase 2: Agents | 19 | 71.5 |
| Phase 3: Integration | 10 | 33 |
| **Total** | **39** | **123 hours** |

---

## Risk & Mitigation

| Risk | Impact | Mitigation |
|------|--------|------------|
| **API Rate Limits** | Researcher/Quant may hit Finnhub/Alpha Vantage limits | Implement caching, use multiple free tier accounts, fall back to web scraping |
| **Circuit Breaker False Positives** | Market volatility triggers premature halt | Use rolling window (last 20 trades) vs single trade, implement recovery logic |
| **Settlement Violations** | T+1 rules cause Good Faith Violations | Hard-coded check: query `settled_cash` not `buying_power`, enforce 50% rule strictly |
| **Model Hallucination** | Agents generate invalid signals | Executor validation layer never trusts input, always verifies against Alpaca |
| **Overfitting** | Strategies work in backtest, fail in live | Start with $100, paper trade for minimum 2 weeks before considering live |

---

## Success Metrics

- **Daily PnL Tracking:** Target 0.1-0.5% daily (realistic for $100 start)
- **Win Rate:** >55% (scalping requires high win rate)
- **Max Drawdown:** Never exceed 15% (hard stop)
- **Trade Frequency:** 3-8 trades per day (quality over quantity)
- **System Uptime:** >95% during market hours

---

## Next Steps

1. **Review this PRD** - Confirm all specifications meet requirements
2. **Create task tickets** - Feed breakdown into OpenClaw for assignment
3. **Begin Phase 1** - Foundation setup (can parallelize tasks 1-5)
4. **Weekly check-ins** - Review progress, adjust priorities

---

**File Location:** `~/.openclaw/prd/daytrader-prd.md`  
**Created:** March 2, 2026  
**Status:** Ready for parallel development assignment