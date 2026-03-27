"""
Database utilities for the trading system.
Handles SQLite database operations for trades, positions, and signals.
"""

import sqlite3
import json
import os
from datetime import datetime
from typing import Dict, List, Optional, Any
from contextlib import contextmanager

DB_PATH = "data/trading.db"

# Ensure data directory exists
os.makedirs("data", exist_ok=True)


@contextmanager
def get_db_connection():
    """Context manager for database connections."""
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    try:
        yield conn
        conn.commit()
    finally:
        conn.close()


def init_database():
    """Initialize the database with required tables."""
    with get_db_connection() as conn:
        # Trades table
        conn.execute("""
            CREATE TABLE IF NOT EXISTS trades (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                trade_id TEXT UNIQUE,
                symbol TEXT NOT NULL,
                side TEXT NOT NULL,
                quantity REAL NOT NULL,
                price REAL NOT NULL,
                status TEXT NOT NULL,
                filled_quantity REAL DEFAULT 0,
                filled_price REAL,
                order_type TEXT DEFAULT 'market',
                time_in_force TEXT DEFAULT 'day',
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                filled_at TIMESTAMP,
                cancelled_at TIMESTAMP,
                failed_reason TEXT,
                metadata TEXT
            )
        """)
        
        # Positions table
        conn.execute("""
            CREATE TABLE IF NOT EXISTS positions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                symbol TEXT UNIQUE NOT NULL,
                quantity REAL NOT NULL,
                avg_cost REAL NOT NULL,
                current_price REAL,
                market_value REAL,
                unrealized_pl REAL,
                unrealized_plpc REAL,
                last_updated TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)
        
        # Signals table
        conn.execute("""
            CREATE TABLE IF NOT EXISTS signals (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                signal_id TEXT UNIQUE,
                symbol TEXT NOT NULL,
                signal_type TEXT NOT NULL,
                direction TEXT NOT NULL,
                entry_price REAL,
                stop_loss REAL,
                take_profit REAL,
                confidence REAL,
                confluence_score REAL,
                status TEXT DEFAULT 'pending',
                executed_at TIMESTAMP,
                rejected_reason TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                metadata TEXT
            )
        """)
        
        # Circuit breaker events
        conn.execute("""
            CREATE TABLE IF NOT EXISTS circuit_breaker_events (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                breaker_type TEXT NOT NULL,
                triggered_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                severity TEXT NOT NULL,
                details TEXT,
                resolved_at TIMESTAMP,
                resolved BOOLEAN DEFAULT FALSE
            )
        """)
        
        # Create indexes
        conn.execute("CREATE INDEX IF NOT EXISTS idx_trades_symbol ON trades(symbol)")
        conn.execute("CREATE INDEX IF NOT EXISTS idx_trades_status ON trades(status)")
        conn.execute("CREATE INDEX IF NOT EXISTS idx_trades_created ON trades(created_at)")
        conn.execute("CREATE INDEX IF NOT EXISTS idx_positions_symbol ON positions(symbol)")
        conn.execute("CREATE INDEX IF NOT EXISTS idx_signals_status ON signals(status)")
        conn.execute("CREATE INDEX IF NOT EXISTS idx_signals_symbol ON signals(symbol)")
        conn.execute("CREATE INDEX IF NOT EXISTS idx_circuit_breaker_resolved ON circuit_breaker_events(resolved)")


def save_trade(trade_data: Dict[str, Any]) -> bool:
    """Save a trade to the database."""
    try:
        with get_db_connection() as conn:
            metadata = trade_data.get('metadata', {})
            conn.execute("""
                INSERT OR REPLACE INTO trades 
                (trade_id, symbol, side, quantity, price, status, filled_quantity, filled_price,
                 order_type, time_in_force, created_at, filled_at, cancelled_at, failed_reason, metadata)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                trade_data.get('trade_id'),
                trade_data['symbol'],
                trade_data['side'],
                trade_data['quantity'],
                trade_data['price'],
                trade_data['status'],
                trade_data.get('filled_quantity', 0),
                trade_data.get('filled_price'),
                trade_data.get('order_type', 'market'),
                trade_data.get('time_in_force', 'day'),
                trade_data.get('created_at', datetime.now().isoformat()),
                trade_data.get('filled_at'),
                trade_data.get('cancelled_at'),
                trade_data.get('failed_reason'),
                json.dumps(metadata) if metadata else None
            ))
        return True
    except Exception as e:
        print(f"Error saving trade: {e}")
        return False


def update_trade_status(trade_id: str, status: str, **kwargs):
    """Update trade status and additional fields."""
    try:
        with get_db_connection() as conn:
            updates = ["status = ?"]
            values = [status]
            
            if 'filled_quantity' in kwargs:
                updates.append("filled_quantity = ?")
                values.append(kwargs['filled_quantity'])
            
            if 'filled_price' in kwargs:
                updates.append("filled_price = ?")
                values.append(kwargs['filled_price'])
            
            if 'filled_at' in kwargs:
                updates.append("filled_at = ?")
                values.append(kwargs['filled_at'])
            
            if 'cancelled_at' in kwargs:
                updates.append("cancelled_at = ?")
                values.append(kwargs['cancelled_at'])
            
            if 'failed_reason' in kwargs:
                updates.append("failed_reason = ?")
                values.append(kwargs['failed_reason'])
            
            values.append(trade_id)
            
            query = f"UPDATE trades SET {', '.join(updates)} WHERE trade_id = ?"
            conn.execute(query, values)
    except Exception as e:
        print(f"Error updating trade status: {e}")


def get_open_trades() -> List[Dict[str, Any]]:
    """Get all open trades."""
    try:
        with get_db_connection() as conn:
            cursor = conn.execute(
                "SELECT * FROM trades WHERE status IN ('pending', 'open', 'partially_filled')"
            )
            return [dict(row) for row in cursor.fetchall()]
    except Exception as e:
        print(f"Error getting open trades: {e}")
        return []


def save_position(position_data: Dict[str, Any]) -> bool:
    """Save or update a position."""
    try:
        with get_db_connection() as conn:
            conn.execute("""
                INSERT OR REPLACE INTO positions 
                (symbol, quantity, avg_cost, current_price, market_value, unrealized_pl, unrealized_plpc, last_updated)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                position_data['symbol'],
                position_data['quantity'],
                position_data['avg_cost'],
                position_data.get('current_price'),
                position_data.get('market_value'),
                position_data.get('unrealized_pl'),
                position_data.get('unrealized_plpc'),
                datetime.now().isoformat()
            ))
        return True
    except Exception as e:
        print(f"Error saving position: {e}")
        return False


def get_position(symbol: str) -> Optional[Dict[str, Any]]:
    """Get a specific position."""
    try:
        with get_db_connection() as conn:
            cursor = conn.execute("SELECT * FROM positions WHERE symbol = ?", (symbol,))
            row = cursor.fetchone()
            return dict(row) if row else None
    except Exception as e:
        print(f"Error getting position: {e}")
        return None


def get_all_positions() -> List[Dict[str, Any]]:
    """Get all positions."""
    try:
        with get_db_connection() as conn:
            cursor = conn.execute("SELECT * FROM positions WHERE quantity != 0")
            return [dict(row) for row in cursor.fetchall()]
    except Exception as e:
        print(f"Error getting all positions: {e}")
        return []


def save_signal(signal_data: Dict[str, Any]) -> bool:
    """Save a trading signal."""
    try:
        with get_db_connection() as conn:
            metadata = signal_data.get('metadata', {})
            conn.execute("""
                INSERT OR REPLACE INTO signals 
                (signal_id, symbol, signal_type, direction, entry_price, stop_loss, take_profit,
                 confidence, confluence_score, status, executed_at, rejected_reason, metadata)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                signal_data.get('signal_id'),
                signal_data['symbol'],
                signal_data['signal_type'],
                signal_data['direction'],
                signal_data.get('entry_price'),
                signal_data.get('stop_loss'),
                signal_data.get('take_profit'),
                signal_data.get('confidence'),
                signal_data.get('confluence_score'),
                signal_data.get('status', 'pending'),
                signal_data.get('executed_at'),
                signal_data.get('rejected_reason'),
                json.dumps(metadata) if metadata else None
            ))
        return True
    except Exception as e:
        print(f"Error saving signal: {e}")
        return False


def get_pending_signals() -> List[Dict[str, Any]]:
    """Get all pending signals."""
    try:
        with get_db_connection() as conn:
            cursor = conn.execute("SELECT * FROM signals WHERE status = 'pending'")
            return [dict(row) for row in cursor.fetchall()]
    except Exception as e:
        print(f"Error getting pending signals: {e}")
        return []


def update_signal_status(signal_id: str, status: str, **kwargs):
    """Update signal status."""
    try:
        with get_db_connection() as conn:
            updates = ["status = ?"]
            values = [status]
            
            if 'executed_at' in kwargs:
                updates.append("executed_at = ?")
                values.append(kwargs['executed_at'])
            
            if 'rejected_reason' in kwargs:
                updates.append("rejected_reason = ?")
                values.append(kwargs['rejected_reason'])
            
            values.append(signal_id)
            
            query = f"UPDATE signals SET {', '.join(updates)} WHERE signal_id = ?"
            conn.execute(query, values)
    except Exception as e:
        print(f"Error updating signal status: {e}")


def record_circuit_breaker_event(breaker_type: str, severity: str, details: str):
    """Record a circuit breaker event."""
    try:
        with get_db_connection() as conn:
            conn.execute("""
                INSERT INTO circuit_breaker_events (breaker_type, severity, details)
                VALUES (?, ?, ?)
            """, (breaker_type, severity, details))
    except Exception as e:
        print(f"Error recording circuit breaker event: {e}")


def get_active_circuit_breakers() -> List[Dict[str, Any]]:
    """Get all active circuit breaker events."""
    try:
        with get_db_connection() as conn:
            cursor = conn.execute("""
                SELECT * FROM circuit_breaker_events 
                WHERE resolved = FALSE
                ORDER BY triggered_at DESC
            """)
            return [dict(row) for row in cursor.fetchall()]
    except Exception as e:
        print(f"Error getting circuit breakers: {e}")
        return []


def get_todays_trades() -> List[Dict[str, Any]]:
    """Get all trades from today."""
    try:
        with get_db_connection() as conn:
            cursor = conn.execute("""
                SELECT * FROM trades 
                WHERE DATE(created_at) = DATE('now')
                ORDER BY created_at DESC
            """)
            return [dict(row) for row in cursor.fetchall()]
    except Exception as e:
        print(f"Error getting today's trades: {e}")
        return []


# Initialize database on import
init_database()