#!/usr/bin/env python3
"""
DayTrader Database Initialization Script
Creates the SQLite database with all required tables and default configuration.
"""

import sqlite3
import os

DB_PATH = os.path.expanduser("~/.openclaw/workspace/daytrader/db/trades.db")

SCHEMA = """
-- Trades table: Records all trade executions
CREATE TABLE IF NOT EXISTS trades (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,
    session_date DATE DEFAULT CURRENT_DATE,
    ticker TEXT NOT NULL,
    action TEXT NOT NULL CHECK(action IN ('BUY_CALL', 'BUY_PUT', 'BUY_CRYPTO', 'SELL', 'BUY_STOCK', 'SELL_STOCK', 'SELL_CRYPTO')),
    asset_type TEXT NOT NULL CHECK(asset_type IN ('STOCK', 'OPTION', 'CRYPTO')),
    quantity REAL NOT NULL,
    entry_price REAL NOT NULL,
    exit_price REAL,
    total_amount REAL NOT NULL,
    status TEXT NOT NULL CHECK(status IN ('pending', 'filled', 'cancelled', 'error', 'closed')),
    pnl REAL,
    pnl_percent REAL,
    stop_loss REAL,
    target_price REAL,
    confidence INTEGER CHECK(confidence BETWEEN 0 AND 100),
    confluence_count INTEGER,
    signal_id TEXT,
    agent_id TEXT NOT NULL,
    session_id TEXT,
    notes TEXT,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    updated_at DATETIME DEFAULT CURRENT_TIMESTAMP
);

-- Positions table: Tracks current open positions
CREATE TABLE IF NOT EXISTS positions (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    trade_id INTEGER REFERENCES trades(id),
    ticker TEXT NOT NULL UNIQUE,
    asset_type TEXT NOT NULL CHECK(asset_type IN ('STOCK', 'OPTION', 'CRYPTO')),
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

-- Daily summary table: End-of-day performance tracking
CREATE TABLE IF NOT EXISTS daily_summary (
    date DATE PRIMARY KEY,
    starting_equity REAL NOT NULL,
    ending_equity REAL NOT NULL,
    realized_pnl REAL,
    unrealized_pnl REAL,
    total_trades INTEGER DEFAULT 0,
    winning_trades INTEGER DEFAULT 0,
    losing_trades INTEGER DEFAULT 0,
    win_rate REAL,
    max_drawdown REAL DEFAULT 0,
    deployed_amount REAL DEFAULT 0,
    available_cash REAL NOT NULL,
    circuit_breaker_level INTEGER DEFAULT 0 CHECK(circuit_breaker_level IN (0, 1, 2, 3)),
    notes TEXT,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP
);

-- Circuit breaker log: Risk management events
CREATE TABLE IF NOT EXISTS circuit_breaker_log (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    triggered_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    level INTEGER NOT NULL CHECK(level IN (1, 2, 3)),
    equity_at_trigger REAL NOT NULL,
    loss_percent REAL NOT NULL,
    action_taken TEXT NOT NULL,
    reset_at DATETIME,
    reset_by TEXT,
    notes TEXT
);

-- Signals table: Trade signals from Quant agent
CREATE TABLE IF NOT EXISTS signals (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    signal_id TEXT UNIQUE,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    ticker TEXT NOT NULL,
    signal_type TEXT NOT NULL CHECK(signal_type IN ('BUY_CALL', 'BUY_PUT', 'BUY_STOCK', 'BUY_CRYPTO', 'SELL', 'HOLD')),
    entry_price REAL,
    stop_loss REAL,
    target_price REAL,
    position_size REAL,
    confidence INTEGER CHECK(confidence BETWEEN 0 AND 100),
    confluence_factors TEXT,
    timeframe TEXT DEFAULT 'short' CHECK(timeframe IN ('short', 'medium', 'long')),
    risk_reward REAL,
    max_loss REAL,
    max_gain REAL,
    status TEXT DEFAULT 'pending' CHECK(status IN ('pending', 'approved', 'rejected', 'executed', 'expired')),
    rejected_reason TEXT,
    executed_trade_id INTEGER REFERENCES trades(id),
    notes TEXT
);

-- Market data cache: Reduce API calls
CREATE TABLE IF NOT EXISTS market_data_cache (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    ticker TEXT NOT NULL,
    data_type TEXT NOT NULL CHECK(data_type IN ('quote', 'bars', 'snapshot', 'news', 'sentiment')),
    data TEXT NOT NULL,
    fetched_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    expires_at DATETIME NOT NULL
);

-- Agent heartbeat: Track agent health
CREATE TABLE IF NOT EXISTS agent_heartbeat (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    agent_id TEXT NOT NULL,
    heartbeat_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    status TEXT NOT NULL CHECK(status IN ('active', 'idle', 'error', 'maintenance')),
    equity REAL,
    positions_count INTEGER DEFAULT 0,
    pending_signals INTEGER DEFAULT 0,
    notes TEXT
);

-- Configuration: System settings
CREATE TABLE IF NOT EXISTS config (
    key TEXT PRIMARY KEY,
    value TEXT NOT NULL,
    updated_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    updated_by TEXT
);

-- Create indexes for performance
CREATE INDEX IF NOT EXISTS idx_trades_date ON trades(session_date);
CREATE INDEX IF NOT EXISTS idx_trades_ticker ON trades(ticker);
CREATE INDEX IF NOT EXISTS idx_trades_status ON trades(status);
CREATE INDEX IF NOT EXISTS idx_positions_ticker ON positions(ticker);
CREATE INDEX IF NOT EXISTS idx_signals_status ON signals(status);
CREATE INDEX IF NOT EXISTS idx_signals_ticker ON signals(ticker);
CREATE INDEX IF NOT EXISTS idx_cache_ticker_type ON market_data_cache(ticker, data_type);
CREATE INDEX IF NOT EXISTS idx_cache_expires ON market_data_cache(expires_at);
CREATE INDEX IF NOT EXISTS idx_heartbeat_agent_time ON agent_heartbeat(agent_id, heartbeat_at);
"""

DEFAULT_CONFIG = [
    ('starting_equity', '100.00'),
    ('max_daily_deployment', '0.50'),
    ('max_per_trade', '0.10'),
    ('circuit_breaker_5', '5'),
    ('circuit_breaker_10', '10'),
    ('circuit_breaker_15', '15'),
    ('discord_channel', '1477961046093336678'),
    ('paper_trading', 'true'),
]

def init_database():
    """Initialize the database with schema and default configuration."""
    print(f"Creating database at {DB_PATH}...")
    
    # Ensure directory exists
    os.makedirs(os.path.dirname(DB_PATH), exist_ok=True)
    
    # Connect and create tables
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    
    # Execute schema
    cursor.executescript(SCHEMA)
    
    # Insert default configuration
    cursor.executemany(
        "INSERT OR REPLACE INTO config (key, value) VALUES (?, ?)",
        DEFAULT_CONFIG
    )
    
    conn.commit()
    conn.close()
    
    print("✅ Database initialized successfully!")
    print(f"   Tables created: trades, positions, daily_summary, circuit_breaker_log, signals, market_data_cache, agent_heartbeat, config")
    print(f"   Default configuration inserted: {len(DEFAULT_CONFIG)} keys")

if __name__ == "__main__":
    init_database()
