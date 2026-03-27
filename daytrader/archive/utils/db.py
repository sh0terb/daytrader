#!/usr/bin/env python3
"""
Database Module for DayTrader
SQLite wrapper with CRUD operations for trades, positions, signals, and config.

Author: DayTrader Agent System
Version: 1.0
"""

import sqlite3
import os
import json
from datetime import datetime, date
from typing import Optional, List, Dict, Any, Union
from contextlib import contextmanager


class Database:
    """SQLite database wrapper for DayTrader."""
    
    def __init__(self, db_path: str = None):
        """
        Initialize database connection.
        
        Args:
            db_path: Path to SQLite database file
        """
        if db_path is None:
            db_path = os.path.expanduser("~/.openclaw/workspace/daytrader/db/trades.db")
        
        self.db_path = db_path
        
        # For in-memory databases, keep a persistent connection
        self._persistent_conn = None
        if db_path == ":memory:":
            self._persistent_conn = sqlite3.connect(db_path)
            self._persistent_conn.row_factory = sqlite3.Row
        
        self._ensure_tables_exist()
    
    def _ensure_tables_exist(self):
        """Ensure all required tables exist. Create them if missing."""
        with self._get_connection() as conn:
            cursor = conn.cursor()
            
            # Create tables if they don't exist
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
            """)
            
            # Insert default config if not exists
            cursor.execute("SELECT COUNT(*) FROM config")
            if cursor.fetchone()[0] == 0:
                cursor.executescript("""
                    INSERT OR REPLACE INTO config (key, value) VALUES
                        ('starting_equity', '100.00'),
                        ('max_daily_deployment', '0.50'),
                        ('max_per_trade', '0.10'),
                        ('circuit_breaker_5', '5'),
                        ('circuit_breaker_10', '10'),
                        ('circuit_breaker_15', '15');
                """)
            
            conn.commit()
    
    @contextmanager
    def _get_connection(self):
        """Get database connection with context manager."""
        # For in-memory databases, use the persistent connection
        if self._persistent_conn:
            yield self._persistent_conn
            return
        
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        try:
            yield conn
        finally:
            conn.close()
    
    def execute(self, query: str, params: tuple = None) -> sqlite3.Cursor:
        """
        Execute a query and return the cursor.
        
        Args:
            query: SQL query
            params: Query parameters
            
        Returns:
            Cursor with lastrowid
        """
        with self._get_connection() as conn:
            cursor = conn.cursor()
            if params:
                cursor.execute(query, params)
            else:
                cursor.execute(query)
            conn.commit()
            return cursor
    
    def fetch_one(self, query: str, params: tuple = None) -> Optional[Dict]:
        """
        Execute a query and fetch one row as dict.
        
        Args:
            query: SQL query
            params: Query parameters
            
        Returns:
            Dict of the row or None
        """
        with self._get_connection() as conn:
            cursor = conn.cursor()
            if params:
                cursor.execute(query, params)
            else:
                cursor.execute(query)
            row = cursor.fetchone()
            return dict(row) if row else None
    
    def fetch_all(self, query: str, params: tuple = None) -> List[Dict]:
        """
        Execute a query and fetch all rows as dicts.
        
        Args:
            query: SQL query
            params: Query parameters
            
        Returns:
            List of dicts
        """
        with self._get_connection() as conn:
            cursor = conn.cursor()
            if params:
                cursor.execute(query, params)
            else:
                cursor.execute(query)
            return [dict(row) for row in cursor.fetchall()]
    
    # ==================== TRADES ====================
    
    def insert_trade(self, trade: Dict[str, Any]) -> int:
        """
        Insert a new trade record.
        
        Args:
            trade: Dictionary with trade data
            
        Returns:
            Trade ID
        """
        with self._get_connection() as conn:
            cursor = conn.cursor()
            
            # Set default session_date if not provided
            if 'session_date' not in trade:
                trade['session_date'] = date.today().isoformat()
            
            # Build columns, placeholders, and values dynamically
            all_columns = [
                'session_date', 'ticker', 'action', 'asset_type', 'quantity',
                'entry_price', 'total_amount', 'status', 'stop_loss', 'target_price',
                'confidence', 'confluence_count', 'signal_id', 'agent_id', 'session_id', 'notes'
            ]
            
            columns = []
            placeholders = []
            values = []
            
            for col in all_columns:
                if col in trade:
                    columns.append(col)
                    placeholders.append('?')
                    values.append(trade[col])
            
            query = f"""
                INSERT INTO trades ({', '.join(columns)})
                VALUES ({', '.join(placeholders)})
            """
            
            cursor.execute(query, values)
            conn.commit()
            return cursor.lastrowid
    
    def get_trade(self, trade_id: int) -> Optional[Dict[str, Any]]:
        """Get a trade by ID."""
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM trades WHERE id = ?", (trade_id,))
            row = cursor.fetchone()
            return dict(row) if row else None
    
    def get_trades_by_date(self, session_date: date = None) -> List[Dict[str, Any]]:
        """Get all trades for a specific date."""
        if session_date is None:
            session_date = date.today()
        
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute(
                "SELECT * FROM trades WHERE session_date = ? ORDER BY timestamp",
                (session_date.isoformat(),)
            )
            return [dict(row) for row in cursor.fetchall()]
    
    def update_trade_status(self, trade_id: int, status: str, 
                           exit_price: float = None, pnl: float = None) -> bool:
        """Update trade status and optionally exit price/PnL."""
        with self._get_connection() as conn:
            cursor = conn.cursor()
            
            if exit_price is not None and pnl is not None:
                query = """
                    UPDATE trades SET status = ?, exit_price = ?, pnl = ?, 
                    pnl_percent = ?, updated_at = CURRENT_TIMESTAMP
                    WHERE id = ?
                """
                # Calculate PnL percent
                trade = self.get_trade(trade_id)
                if trade and trade['entry_price'] > 0:
                    pnl_percent = (pnl / (trade['entry_price'] * trade['quantity'])) * 100
                else:
                    pnl_percent = 0
                
                cursor.execute(query, (status, exit_price, pnl, pnl_percent, trade_id))
            else:
                query = "UPDATE trades SET status = ?, updated_at = CURRENT_TIMESTAMP WHERE id = ?"
                cursor.execute(query, (status, trade_id))
            
            conn.commit()
            return cursor.rowcount > 0
    
    def get_open_trades(self) -> List[Dict[str, Any]]:
        """Get all open (non-closed) trades."""
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute(
                "SELECT * FROM trades WHERE status NOT IN ('closed', 'cancelled', 'error') ORDER BY timestamp"
            )
            return [dict(row) for row in cursor.fetchall()]
    
    # ==================== POSITIONS ====================
    
    def insert_position(self, position: Dict[str, Any]) -> int:
        """Insert a new position."""
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("""
                INSERT INTO positions (trade_id, ticker, asset_type, quantity, 
                                       avg_entry_price, stop_loss, target_price)
                VALUES (?, ?, ?, ?, ?, ?, ?)
            """, (
                position.get('trade_id'),
                position['ticker'],
                position['asset_type'],
                position['quantity'],
                position['avg_entry_price'],
                position.get('stop_loss'),
                position.get('target_price')
            ))
            conn.commit()
            return cursor.lastrowid
    
    def get_position(self, ticker: str) -> Optional[Dict[str, Any]]:
        """Get position by ticker."""
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM positions WHERE ticker = ?", (ticker,))
            row = cursor.fetchone()
            return dict(row) if row else None
    
    def get_all_positions(self) -> List[Dict[str, Any]]:
        """Get all open positions."""
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM positions ORDER BY opened_at")
            return [dict(row) for row in cursor.fetchall()]
    
    def update_position(self, ticker: str, updates: Dict[str, Any]) -> bool:
        """Update position fields."""
        with self._get_connection() as conn:
            cursor = conn.cursor()
            
            set_clauses = [f"{k} = ?" for k in updates.keys()]
            set_clauses.append("updated_at = CURRENT_TIMESTAMP")
            
            query = f"UPDATE positions SET {', '.join(set_clauses)} WHERE ticker = ?"
            values = list(updates.values()) + [ticker]
            
            cursor.execute(query, values)
            conn.commit()
            return cursor.rowcount > 0
    
    def delete_position(self, ticker: str) -> bool:
        """Remove a position."""
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("DELETE FROM positions WHERE ticker = ?", (ticker,))
            conn.commit()
            return cursor.rowcount > 0
    
    # ==================== DAILY SUMMARY ====================
    
    def get_or_create_daily_summary(self, summary_date: date = None) -> Dict[str, Any]:
        """Get or create daily summary for a date."""
        if summary_date is None:
            summary_date = date.today()
        
        with self._get_connection() as conn:
            cursor = conn.cursor()
            
            # Try to get existing
            cursor.execute(
                "SELECT * FROM daily_summary WHERE date = ?",
                (summary_date.isoformat(),)
            )
            row = cursor.fetchone()
            
            if row:
                return dict(row)
            
            # Create new
            config = self.get_config()
            starting_equity = float(config.get('starting_equity', 100.00))
            
            cursor.execute("""
                INSERT INTO daily_summary (date, starting_equity, ending_equity, available_cash)
                VALUES (?, ?, ?, ?)
            """, (summary_date.isoformat(), starting_equity, starting_equity, starting_equity))
            
            conn.commit()
            
            return {
                'date': summary_date.isoformat(),
                'starting_equity': starting_equity,
                'ending_equity': starting_equity,
                'available_cash': starting_equity
            }
    
    def update_daily_summary(self, summary_date: date, updates: Dict[str, Any]) -> bool:
        """Update daily summary fields."""
        with self._get_connection() as conn:
            cursor = conn.cursor()
            
            set_clauses = [f"{k} = ?" for k in updates.keys()]
            
            query = f"UPDATE daily_summary SET {', '.join(set_clauses)} WHERE date = ?"
            values = list(updates.values()) + [summary_date.isoformat()]
            
            cursor.execute(query, values)
            conn.commit()
            return cursor.rowcount > 0
    
    # ==================== CIRCUIT BREAKER ====================
    
    def log_circuit_breaker(self, level: int, equity: float, loss_percent: float, 
                           action: str, notes: str = None) -> int:
        """Log a circuit breaker event."""
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("""
                INSERT INTO circuit_breaker_log (level, equity_at_trigger, loss_percent, 
                                                 action_taken, notes)
                VALUES (?, ?, ?, ?, ?)
            """, (level, equity, loss_percent, action, notes))
            conn.commit()
            return cursor.lastrowid
    
    def get_circuit_breaker_status(self) -> Dict[str, Any]:
        """Get current circuit breaker status."""
        with self._get_connection() as conn:
            cursor = conn.cursor()
            
            # Get latest circuit breaker event
            cursor.execute("""
                SELECT * FROM circuit_breaker_log 
                ORDER BY triggered_at DESC LIMIT 1
            """)
            row = cursor.fetchone()
            
            # Get today's summary for current level
            summary = self.get_or_create_daily_summary()
            
            return {
                'current_level': summary.get('circuit_breaker_level', 0),
                'last_event': dict(row) if row else None,
                'equity': summary.get('ending_equity', 100.0)
            }
    
    def reset_circuit_breaker(self, reset_by: str = "manual") -> bool:
        """Reset circuit breaker to level 0."""
        with self._get_connection() as conn:
            cursor = conn.cursor()
            
            # Update today's summary
            cursor.execute(
                "UPDATE daily_summary SET circuit_breaker_level = 0 WHERE date = ?",
                (date.today().isoformat(),)
            )
            
            # Log the reset
            cursor.execute("""
                UPDATE circuit_breaker_log 
                SET reset_at = CURRENT_TIMESTAMP, reset_by = ?
                WHERE reset_at IS NULL
            """, (reset_by,))
            
            conn.commit()
            return True
    
    # ==================== SIGNALS ====================
    
    def insert_signal(self, signal: Dict[str, Any]) -> str:
        """Insert a new signal and return signal_id."""
        import uuid
        
        signal_id = signal.get('signal_id') or f"sig-{uuid.uuid4().hex[:8]}"
        
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("""
                INSERT INTO signals (signal_id, ticker, signal_type, entry_price,
                                    stop_loss, target_price, position_size, confidence,
                                    confluence_factors, timeframe, risk_reward, 
                                    max_loss, max_gain, status)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                signal_id,
                signal['ticker'],
                signal['signal_type'],
                signal.get('entry_price'),
                signal.get('stop_loss'),
                signal.get('target_price'),
                signal.get('position_size'),
                signal.get('confidence'),
                json.dumps(signal.get('confluence_factors', [])),
                signal.get('timeframe', 'short'),
                signal.get('risk_reward'),
                signal.get('max_loss'),
                signal.get('max_gain'),
                'pending'
            ))
            conn.commit()
            return signal_id
    
    def get_pending_signals(self) -> List[Dict[str, Any]]:
        """Get all pending signals."""
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute(
                "SELECT * FROM signals WHERE status = 'pending' ORDER BY created_at"
            )
            signals = [dict(row) for row in cursor.fetchall()]
            
            # Parse confluence_factors JSON
            for s in signals:
                if s.get('confluence_factors'):
                    s['confluence_factors'] = json.loads(s['confluence_factors'])
            
            return signals
    
    def update_signal_status(self, signal_id: str, status: str, 
                            rejected_reason: str = None,
                            executed_trade_id: int = None) -> bool:
        """Update signal status."""
        with self._get_connection() as conn:
            cursor = conn.cursor()
            
            if rejected_reason:
                cursor.execute("""
                    UPDATE signals SET status = ?, rejected_reason = ? WHERE signal_id = ?
                """, (status, rejected_reason, signal_id))
            elif executed_trade_id:
                cursor.execute("""
                    UPDATE signals SET status = ?, executed_trade_id = ? WHERE signal_id = ?
                """, (status, executed_trade_id, signal_id))
            else:
                cursor.execute("""
                    UPDATE signals SET status = ? WHERE signal_id = ?
                """, (status, signal_id))
            
            conn.commit()
            return cursor.rowcount > 0
    
    # ==================== CONFIG ====================
    
    def get_config(self) -> Dict[str, str]:
        """Get all configuration values."""
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT key, value FROM config")
            return {row['key']: row['value'] for row in cursor.fetchall()}
    
    def set_config(self, key: str, value: str, updated_by: str = "system") -> bool:
        """Set a configuration value."""
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("""
                INSERT OR REPLACE INTO config (key, value, updated_by)
                VALUES (?, ?, ?)
            """, (key, value, updated_by))
            conn.commit()
            return True
    
    # ==================== AGENT HEARTBEAT ====================
    
    def log_heartbeat(self, agent_id: str, status: str, equity: float = None,
                     positions_count: int = 0, pending_signals: int = 0,
                     notes: str = None) -> bool:
        """Log an agent heartbeat."""
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("""
                INSERT INTO agent_heartbeat (agent_id, status, equity, 
                                            positions_count, pending_signals, notes)
                VALUES (?, ?, ?, ?, ?, ?)
            """, (agent_id, status, equity, positions_count, pending_signals, notes))
            conn.commit()
            return True
    
    def get_last_heartbeat(self, agent_id: str) -> Optional[Dict[str, Any]]:
        """Get last heartbeat for an agent."""
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("""
                SELECT * FROM agent_heartbeat 
                WHERE agent_id = ? ORDER BY heartbeat_at DESC LIMIT 1
            """, (agent_id,))
            row = cursor.fetchone()
            return dict(row) if row else None


# Convenience function
def get_db() -> Database:
    """Get database instance."""
    return Database()


# Aliases for backwards compatibility
DatabaseManager = Database
TradeDatabase = Database


# Test the database
if __name__ == "__main__":
    print("Testing database module...")
    
    db = get_db()
    
    # Test config
    config = db.get_config()
    print(f"\n✅ Config loaded: {len(config)} entries")
    print(f"   Starting equity: ${config.get('starting_equity', 'N/A')}")
    print(f"   Max daily deployment: {config.get('max_daily_deployment', 'N/A')}")
    
    # Test daily summary
    summary = db.get_or_create_daily_summary()
    print(f"\n✅ Daily summary created/retrieved for {summary['date']}")
    print(f"   Starting equity: ${summary['starting_equity']:.2f}")
    
    # Test signal insertion
    signal_id = db.insert_signal({
        'ticker': 'AAPL',
        'signal_type': 'BUY_CALL',
        'entry_price': 150.25,
        'stop_loss': 148.00,
        'target_price': 155.00,
        'position_size': 10.00,
        'confidence': 85,
        'confluence_factors': ['RSI oversold', 'Volume spike', 'Support at $148'],
        'risk_reward': 1.8
    })
    print(f"\n✅ Signal inserted: {signal_id}")
    
    # Get pending signals
    signals = db.get_pending_signals()
    print(f"   Pending signals: {len(signals)}")
    
    # Test heartbeat
    db.log_heartbeat('daytrader-quant', 'active', equity=100.00, positions_count=0)
    print(f"\n✅ Heartbeat logged")
    
    print("\n✅ Database module working correctly!")