"""
Shared test fixtures for DayTrader tests.
"""

import pytest
import sqlite3
import tempfile
import os
from datetime import date
import pandas as pd
import numpy as np


@pytest.fixture
def temp_db():
    """Create a temporary database for testing."""
    fd, db_path = tempfile.mkstemp(suffix='.db')
    os.close(fd)
    
    # Create tables directly
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()
    
    cursor.executescript("""
        CREATE TABLE IF NOT EXISTS trades (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,
            session_date DATE DEFAULT CURRENT_DATE,
            ticker TEXT NOT NULL,
            action TEXT NOT NULL,
            asset_type TEXT NOT NULL,
            quantity REAL NOT NULL,
            entry_price REAL NOT NULL,
            exit_price REAL,
            total_amount REAL NOT NULL,
            status TEXT NOT NULL,
            pnl REAL,
            pnl_percent REAL,
            stop_loss REAL,
            target_price REAL,
            confidence INTEGER,
            confluence_count INTEGER,
            signal_id TEXT,
            agent_id TEXT NOT NULL,
            session_id TEXT,
            notes TEXT,
            created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
            updated_at DATETIME DEFAULT CURRENT_TIMESTAMP
        );
        
        CREATE TABLE IF NOT EXISTS positions (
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
            circuit_breaker_level INTEGER DEFAULT 0,
            notes TEXT,
            created_at DATETIME DEFAULT CURRENT_TIMESTAMP
        );
        
        CREATE TABLE IF NOT EXISTS circuit_breaker_log (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            triggered_at DATETIME DEFAULT CURRENT_TIMESTAMP,
            level INTEGER NOT NULL,
            equity_at_trigger REAL NOT NULL,
            loss_percent REAL NOT NULL,
            action_taken TEXT NOT NULL,
            reset_at DATETIME,
            reset_by TEXT,
            notes TEXT
        );
        
        CREATE TABLE IF NOT EXISTS signals (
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
            confluence_factors TEXT,
            timeframe TEXT DEFAULT 'short',
            risk_reward REAL,
            max_loss REAL,
            max_gain REAL,
            status TEXT DEFAULT 'pending',
            rejected_reason TEXT,
            executed_trade_id INTEGER REFERENCES trades(id),
            notes TEXT
        );
        
        CREATE TABLE IF NOT EXISTS config (
            key TEXT PRIMARY KEY,
            value TEXT NOT NULL,
            updated_at DATETIME DEFAULT CURRENT_TIMESTAMP,
            updated_by TEXT
        );
        
        CREATE TABLE IF NOT EXISTS agent_heartbeat (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            agent_id TEXT NOT NULL,
            heartbeat_at DATETIME DEFAULT CURRENT_TIMESTAMP,
            status TEXT NOT NULL,
            equity REAL,
            positions_count INTEGER DEFAULT 0,
            pending_signals INTEGER DEFAULT 0,
            notes TEXT
        );
        
        INSERT OR REPLACE INTO config (key, value) VALUES
            ('starting_equity', '100.00'),
            ('max_daily_deployment', '0.50'),
            ('max_per_trade', '0.10'),
            ('circuit_breaker_5', '5'),
            ('circuit_breaker_10', '10'),
            ('circuit_breaker_15', '15');
    """)
    
    conn.commit()
    conn.close()
    
    from utils.db import Database
    db = Database(db_path)
    
    yield db
    
    if os.path.exists(db_path):
        os.unlink(db_path)


@pytest.fixture
def sample_ohlcv_data():
    """Sample OHLCV data for testing indicators."""
    np.random.seed(42)
    dates = pd.date_range(start='2026-01-01', periods=100, freq='D')
    close = 100 + np.cumsum(np.random.randn(100) * 2)
    high = close + np.random.rand(100) * 3
    low = close - np.random.rand(100) * 3
    open_price = close + np.random.randn(100) * 0.5
    volume = np.random.randint(1000000, 5000000, 100)
    
    return pd.DataFrame({
        'open': open_price,
        'high': high,
        'low': low,
        'close': close,
        'volume': volume
    }, index=dates)


@pytest.fixture
def sample_opportunities():
    """Sample trading opportunities for position sizing tests."""
    from utils.position_sizing import create_opportunity
    
    return [
        create_opportunity("AAPL", "BUY_CALL", confidence=85, confluence_count=3,
                          entry_price=150.0, stop_loss=147.0, target_price=156.0),
        create_opportunity("MSFT", "BUY_CALL", confidence=75, confluence_count=2,
                          entry_price=300.0, stop_loss=295.0, target_price=310.0),
        create_opportunity("GOOGL", "BUY_PUT", confidence=90, confluence_count=4,
                          entry_price=140.0, stop_loss=143.0, target_price=134.0),
    ]