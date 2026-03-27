"""
Signal Persistence Layer Module
Task: QNT-007 - Persist and retrieve signals from database

Handles:
- Signal storage
- Signal retrieval
- Signal history
- Signal analytics
"""

import os
import json
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Tuple
from dataclasses import dataclass, field, asdict
from enum import Enum
import sqlite3
from contextlib import contextmanager

# Local imports
import sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from utils.db import DatabaseManager
from signals.signal_generator import SignalDirection, SignalType, TradingSignal


class SignalStatus(Enum):
    """Status of a signal"""
    NEW = "new"
    ACKNOWLEDGED = "acknowledged"
    ACTED_UPON = "acted_upon"
    EXPIRED = "expired"
    CANCELLED = "cancelled"
    COMPLETED = "completed"


class SignalOutcome(Enum):
    """Outcome of a signal"""
    WIN = "win"
    LOSS = "loss"
    BREAKEVEN = "breakeven"
    PENDING = "pending"


@dataclass
class PersistedSignal:
    """Signal with persistence metadata"""
    id: Optional[int]
    symbol: str
    direction: SignalDirection
    strength: float
    confidence: float
    signal_type: SignalType
    status: SignalStatus
    outcome: SignalOutcome
    entry_price: Optional[float]
    exit_price: Optional[float]
    stop_loss: Optional[float]
    take_profit: Optional[float]
    created_at: datetime
    acknowledged_at: Optional[datetime]
    acted_at: Optional[datetime]
    completed_at: Optional[datetime]
    metadata: Dict
    components: List[Dict]
    
    def to_dict(self) -> Dict:
        return {
            "id": self.id,
            "symbol": self.symbol,
            "direction": self.direction.value,
            "strength": self.strength,
            "confidence": self.confidence,
            "signal_type": self.signal_type.value,
            "status": self.status.value,
            "outcome": self.outcome.value,
            "entry_price": self.entry_price,
            "exit_price": self.exit_price,
            "stop_loss": self.stop_loss,
            "take_profit": self.take_profit,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "acknowledged_at": self.acknowledged_at.isoformat() if self.acknowledged_at else None,
            "acted_at": self.acted_at.isoformat() if self.acted_at else None,
            "completed_at": self.completed_at.isoformat() if self.completed_at else None,
            "metadata": self.metadata,
            "components": self.components
        }


@dataclass
class SignalStats:
    """Statistics for signals"""
    total_signals: int
    win_count: int
    loss_count: int
    breakeven_count: int
    pending_count: int
    win_rate: float
    avg_win: float
    avg_loss: float
    profit_factor: float
    avg_hold_time: float
    best_trade: Optional[Dict]
    worst_trade: Optional[Dict]
    
    def to_dict(self) -> Dict:
        return {
            "total_signals": self.total_signals,
            "win_count": self.win_count,
            "loss_count": self.loss_count,
            "breakeven_count": self.breakeven_count,
            "pending_count": self.pending_count,
            "win_rate": self.win_rate,
            "avg_win": self.avg_win,
            "avg_loss": self.avg_loss,
            "profit_factor": self.profit_factor,
            "avg_hold_time": self.avg_hold_time,
            "best_trade": self.best_trade,
            "worst_trade": self.worst_trade
        }


class SignalPersistence:
    """Persists and retrieves signals from database"""
    
    # Signal expiration time (default 24 hours)
    SIGNAL_EXPIRATION_HOURS = 24
    
    def __init__(self, db_path: str = None):
        """Initialize signal persistence"""
        self.db = DatabaseManager(db_path) if db_path else DatabaseManager()
        self._ensure_tables()
    
    def _ensure_tables(self) -> None:
        """Ensure signal tables exist"""
        create_signals_table = """
        CREATE TABLE IF NOT EXISTS signals (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            symbol TEXT NOT NULL,
            direction TEXT NOT NULL,
            strength REAL NOT NULL,
            confidence REAL NOT NULL,
            signal_type TEXT NOT NULL,
            status TEXT DEFAULT 'new',
            outcome TEXT DEFAULT 'pending',
            entry_price REAL,
            exit_price REAL,
            stop_loss REAL,
            take_profit REAL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            acknowledged_at TIMESTAMP,
            acted_at TIMESTAMP,
            completed_at TIMESTAMP,
            metadata JSON,
            components JSON
        )
        """
        
        create_signal_history_table = """
        CREATE TABLE IF NOT EXISTS signal_history (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            signal_id INTEGER NOT NULL,
            action TEXT NOT NULL,
            old_value TEXT,
            new_value TEXT,
            timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            notes TEXT,
            FOREIGN KEY (signal_id) REFERENCES signals(id)
        )
        """
        
        create_signal_analytics_table = """
        CREATE TABLE IF NOT EXISTS signal_analytics (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            date DATE NOT NULL,
            symbol TEXT,
            signal_type TEXT,
            total_count INTEGER DEFAULT 0,
            win_count INTEGER DEFAULT 0,
            loss_count INTEGER DEFAULT 0,
            total_pnl REAL DEFAULT 0,
            avg_hold_time REAL,
            UNIQUE(date, symbol, signal_type)
        )
        """
        
        create_index = """
        CREATE INDEX IF NOT EXISTS idx_signals_symbol_created 
        ON signals(symbol, created_at)
        """
        
        self.db.execute(create_signals_table)
        self.db.execute(create_signal_history_table)
        self.db.execute(create_signal_analytics_table)
        self.db.execute(create_index)
    
    def save(self, signal: TradingSignal, status: SignalStatus = SignalStatus.NEW) -> int:
        """
        Save a new signal to the database.
        
        Args:
            signal: Trading signal to save
            status: Initial signal status
            
        Returns:
            Signal ID
        """
        query = """
        INSERT INTO signals (symbol, direction, strength, confidence, signal_type, 
                            status, outcome, created_at, metadata, components)
        VALUES (?, ?, ?, ?, ?, ?, 'pending', ?, ?, ?)
        """
        
        result = self.db.execute(query, (
            signal.symbol,
            signal.direction.value,
            signal.strength,
            signal.confidence,
            signal.signal_type.value,
            status.value,
            signal.timestamp,
            json.dumps(signal.metadata),
            json.dumps(signal.components)
        ))
        
        signal_id = result.lastrowid
        
        # Log to history
        self._log_history(signal_id, "created", None, status.value)
        
        return signal_id
    
    def get(self, signal_id: int) -> Optional[PersistedSignal]:
        """
        Get a signal by ID.
        
        Args:
            signal_id: Signal ID
            
        Returns:
            PersistedSignal or None
        """
        query = "SELECT * FROM signals WHERE id = ?"
        row = self.db.fetch_one(query, (signal_id,))
        
        if row:
            return self._row_to_signal(row)
        return None
    
    def get_by_symbol(self, symbol: str, status: SignalStatus = None,
                     hours: int = 24, limit: int = 100) -> List[PersistedSignal]:
        """
        Get signals for a symbol.
        
        Args:
            symbol: Stock symbol
            status: Filter by status (optional)
            hours: Hours to look back
            limit: Maximum results
            
        Returns:
            List of PersistedSignal
        """
        query = """
        SELECT * FROM signals 
        WHERE symbol = ? 
        AND created_at >= datetime('now', ?)
        """
        params = [symbol, f'-{hours} hours']
        
        if status:
            query += " AND status = ?"
            params.append(status.value)
        
        query += " ORDER BY created_at DESC LIMIT ?"
        params.append(limit)
        
        rows = self.db.fetch_all(query, tuple(params))
        return [self._row_to_signal(row) for row in rows]
    
    def get_active(self, limit: int = 50) -> List[PersistedSignal]:
        """
        Get all active signals.
        
        Args:
            limit: Maximum results
            
        Returns:
            List of active PersistedSignal
        """
        query = """
        SELECT * FROM signals 
        WHERE status IN ('new', 'acknowledged', 'acted_upon')
        ORDER BY created_at DESC 
        LIMIT ?
        """
        
        rows = self.db.fetch_all(query, (limit,))
        return [self._row_to_signal(row) for row in rows]
    
    def get_expired(self, limit: int = 100) -> List[PersistedSignal]:
        """
        Get expired signals.
        
        Args:
            limit: Maximum results
            
        Returns:
            List of expired PersistedSignal
        """
        query = """
        SELECT * FROM signals 
        WHERE status = 'new' 
        AND created_at < datetime('now', ?)
        ORDER BY created_at ASC 
        LIMIT ?
        """
        
        rows = self.db.fetch_all(query, (f'-{self.SIGNAL_EXPIRATION_HOURS} hours', limit))
        return [self._row_to_signal(row) for row in rows]
    
    def update_status(self, signal_id: int, new_status: SignalStatus,
                     notes: str = None) -> bool:
        """
        Update signal status.
        
        Args:
            signal_id: Signal ID
            new_status: New status
            notes: Optional notes
            
        Returns:
            Success status
        """
        # Get current signal
        signal = self.get(signal_id)
        if not signal:
            return False
        
        old_status = signal.status
        
        # Update status
        update_query = """
        UPDATE signals 
        SET status = ?,
            acknowledged_at = CASE WHEN ? = 'acknowledged' THEN CURRENT_TIMESTAMP ELSE acknowledged_at END,
            acted_at = CASE WHEN ? = 'acted_upon' THEN CURRENT_TIMESTAMP ELSE acted_at END,
            completed_at = CASE WHEN ? IN ('completed', 'expired', 'cancelled') THEN CURRENT_TIMESTAMP ELSE completed_at END
        WHERE id = ?
        """
        
        self.db.execute(update_query, (
            new_status.value,
            new_status.value,
            new_status.value,
            new_status.value,
            signal_id
        ))
        
        # Log to history
        self._log_history(signal_id, "status_change", old_status.value, new_status.value, notes)
        
        return True
    
    def set_outcome(self, signal_id: int, outcome: SignalOutcome,
                    exit_price: float = None, notes: str = None) -> bool:
        """
        Set signal outcome.
        
        Args:
            signal_id: Signal ID
            outcome: Signal outcome
            exit_price: Exit price (for PnL calculation)
            notes: Optional notes
            
        Returns:
            Success status
        """
        # Get signal
        signal = self.get(signal_id)
        if not signal:
            return False
        
        # Update outcome
        update_query = """
        UPDATE signals 
        SET outcome = ?, exit_price = ?, status = 'completed', completed_at = CURRENT_TIMESTAMP
        WHERE id = ?
        """
        
        self.db.execute(update_query, (outcome.value, exit_price, signal_id))
        
        # Log to history
        self._log_history(signal_id, "outcome_set", None, outcome.value, notes)
        
        return True
    
    def get_stats(self, symbol: str = None, days: int = 30) -> SignalStats:
        """
        Get signal statistics.
        
        Args:
            symbol: Filter by symbol (optional)
            days: Days to include
            
        Returns:
            SignalStats object
        """
        query = """
        SELECT 
            COUNT(*) as total,
            SUM(CASE WHEN outcome = 'win' THEN 1 ELSE 0 END) as wins,
            SUM(CASE WHEN outcome = 'loss' THEN 1 ELSE 0 END) as losses,
            SUM(CASE WHEN outcome = 'breakeven' THEN 1 ELSE 0 END) as breakevens,
            SUM(CASE WHEN outcome = 'pending' THEN 1 ELSE 0 END) as pending,
            AVG(CASE WHEN outcome = 'win' THEN (exit_price - entry_price) / entry_price * 100 END) as avg_win,
            AVG(CASE WHEN outcome = 'loss' THEN (exit_price - entry_price) / entry_price * 100 END) as avg_loss,
            MAX(CASE WHEN outcome = 'win' THEN (exit_price - entry_price) / entry_price * 100 END) as best_trade,
            MIN(CASE WHEN outcome = 'loss' THEN (exit_price - entry_price) / entry_price * 100 END) as worst_trade
        FROM signals
        WHERE created_at >= datetime('now', ?)
        """
        
        params = [f'-{days} days']
        
        if symbol:
            query += " AND symbol = ?"
            params.append(symbol)
        
        row = self.db.fetch_one(query, tuple(params))
        
        total = row['total'] or 0
        wins = row['wins'] or 0
        losses = row['losses'] or 0
        
        win_rate = wins / total if total > 0 else 0
        avg_win = row['avg_win'] or 0
        avg_loss = abs(row['avg_loss'] or 0)
        profit_factor = avg_win / avg_loss if avg_loss > 0 else 0
        
        return SignalStats(
            total_signals=total,
            win_count=wins,
            loss_count=losses,
            breakeven_count=row['breakevens'] or 0,
            pending_count=row['pending'] or 0,
            win_rate=win_rate,
            avg_win=avg_win,
            avg_loss=avg_loss,
            profit_factor=profit_factor,
            avg_hold_time=0,  # Would calculate from timestamps
            best_trade={"pnl": row['best_trade']} if row['best_trade'] else None,
            worst_trade={"pnl": row['worst_trade']} if row['worst_trade'] else None
        )
    
    def get_by_date_range(self, start_date: datetime, end_date: datetime,
                          symbol: str = None) -> List[PersistedSignal]:
        """
        Get signals within a date range.
        
        Args:
            start_date: Start date
            end_date: End date
            symbol: Filter by symbol (optional)
            
        Returns:
            List of PersistedSignal
        """
        query = """
        SELECT * FROM signals 
        WHERE created_at BETWEEN ? AND ?
        """
        params = [start_date, end_date]
        
        if symbol:
            query += " AND symbol = ?"
            params.append(symbol)
        
        query += " ORDER BY created_at DESC"
        
        rows = self.db.fetch_all(query, tuple(params))
        return [self._row_to_signal(row) for row in rows]
    
    def delete_old(self, days: int = 90) -> int:
        """
        Delete signals older than specified days.
        
        Args:
            days: Days to keep
            
        Returns:
            Number of deleted signals
        """
        query = """
        DELETE FROM signals 
        WHERE created_at < datetime('now', ?)
        AND status IN ('completed', 'expired', 'cancelled')
        """
        
        result = self.db.execute(query, (f'-{days} days',))
        return result.rowcount
    
    def search(self, query_text: str, limit: int = 50) -> List[PersistedSignal]:
        """
        Search signals by text.
        
        Args:
            query_text: Search query
            limit: Maximum results
            
        Returns:
            List of matching PersistedSignal
        """
        query = """
        SELECT * FROM signals 
        WHERE symbol LIKE ? OR metadata LIKE ?
        ORDER BY created_at DESC
        LIMIT ?
        """
        
        search_pattern = f"%{query_text}%"
        rows = self.db.fetch_all(query, (search_pattern, search_pattern, limit))
        return [self._row_to_signal(row) for row in rows]
    
    def _row_to_signal(self, row: Dict) -> PersistedSignal:
        """Convert database row to PersistedSignal"""
        return PersistedSignal(
            id=row['id'],
            symbol=row['symbol'],
            direction=SignalDirection(row['direction']),
            strength=row['strength'],
            confidence=row['confidence'],
            signal_type=SignalType(row['signal_type']),
            status=SignalStatus(row['status']),
            outcome=SignalOutcome(row['outcome']),
            entry_price=row.get('entry_price'),
            exit_price=row.get('exit_price'),
            stop_loss=row.get('stop_loss'),
            take_profit=row.get('take_profit'),
            created_at=datetime.fromisoformat(row['created_at']) if row['created_at'] else None,
            acknowledged_at=datetime.fromisoformat(row['acknowledged_at']) if row.get('acknowledged_at') else None,
            acted_at=datetime.fromisoformat(row['acted_at']) if row.get('acted_at') else None,
            completed_at=datetime.fromisoformat(row['completed_at']) if row.get('completed_at') else None,
            metadata=json.loads(row['metadata']) if row.get('metadata') else {},
            components=json.loads(row['components']) if row.get('components') else []
        )
    
    def _log_history(self, signal_id: int, action: str, old_value: str,
                    new_value: str, notes: str = None) -> None:
        """Log signal history"""
        query = """
        INSERT INTO signal_history (signal_id, action, old_value, new_value, notes)
        VALUES (?, ?, ?, ?, ?)
        """
        
        self.db.execute(query, (signal_id, action, old_value, new_value, notes))


# Convenience functions for OpenClaw integration
def save_signal(signal: Dict, status: str = "new") -> int:
    """
    Save a signal to the database.
    
    Args:
        signal: Signal dictionary
        status: Initial status
        
    Returns:
        Signal ID
    """
    persistence = SignalPersistence()
    
    trading_signal = TradingSignal(
        symbol=signal["symbol"],
        direction=SignalDirection(signal["direction"]),
        strength=signal["strength"],
        confidence=signal["confidence"],
        signal_type=SignalType(signal.get("signal_type", "confluence")),
        timestamp=datetime.fromisoformat(signal["timestamp"]) if "timestamp" in signal else datetime.now(),
        price=signal.get("price", 0),
        metadata=signal.get("metadata", {}),
        components=signal.get("components", [])
    )
    
    return persistence.save(trading_signal, SignalStatus(status))


def get_signal(signal_id: int) -> Dict:
    """
    Get a signal by ID.
    
    Args:
        signal_id: Signal ID
        
    Returns:
        Signal dictionary or None
    """
    persistence = SignalPersistence()
    signal = persistence.get(signal_id)
    return signal.to_dict() if signal else None


def get_active_signals(limit: int = 50) -> List[Dict]:
    """
    Get all active signals.
    
    Args:
        limit: Maximum results
        
    Returns:
        List of signal dictionaries
    """
    persistence = SignalPersistence()
    signals = persistence.get_active(limit)
    return [s.to_dict() for s in signals]


def get_signal_stats(symbol: str = None, days: int = 30) -> Dict:
    """
    Get signal statistics.
    
    Args:
        symbol: Filter by symbol (optional)
        days: Days to include
        
    Returns:
        Statistics dictionary
    """
    persistence = SignalPersistence()
    stats = persistence.get_stats(symbol, days)
    return stats.to_dict()


def update_signal_status(signal_id: int, status: str, notes: str = None) -> bool:
    """
    Update signal status.
    
    Args:
        signal_id: Signal ID
        status: New status
        notes: Optional notes
        
    Returns:
        Success status
    """
    persistence = SignalPersistence()
    return persistence.update_status(signal_id, SignalStatus(status), notes)


if __name__ == "__main__":
    # Test the signal persistence
    print("Testing Signal Persistence...")
    
    persistence = SignalPersistence()
    
    # Create a test signal
    test_signal = TradingSignal(
        symbol="AAPL",
        direction=SignalDirection.BULLISH,
        strength=0.75,
        confidence=0.85,
        signal_type=SignalType.TREND_FOLLOW,
        timestamp=datetime.now(),
        price=150.0,
        metadata={"test": True},
        components=[{"indicator": "rsi", "value": 30}]
    )
    
    # Save signal
    signal_id = persistence.save(test_signal)
    print(f"Saved signal with ID: {signal_id}")
    
    # Retrieve signal
    retrieved = persistence.get(signal_id)
    if retrieved:
        print(f"Retrieved signal: {json.dumps(retrieved.to_dict(), indent=2)}")
    
    # Get stats
    stats = persistence.get_stats()
    print(f"Stats: {json.dumps(stats.to_dict(), indent=2)}")