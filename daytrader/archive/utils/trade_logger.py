"""
Trade Logger Module
Task: EXC-008 - Trade logging and P&L tracking

Handles:
- Trade execution logging
- Position tracking
- P&L calculation
- Trade history management
- Performance tracking
"""

import os
import sys
import json
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Tuple
from dataclasses import dataclass, field
from enum import Enum
import statistics

# Local imports
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from utils.db import DatabaseManager


class TradeStatus(Enum):
    """Trade status"""
    OPEN = "open"
    CLOSED = "closed"
    CANCELLED = "cancelled"
    PENDING = "pending"


class TradeSide(Enum):
    """Trade side"""
    BUY = "buy"
    SELL = "sell"


@dataclass
class Trade:
    """A single trade"""
    id: Optional[int]
    symbol: str
    side: TradeSide
    qty: int
    entry_price: float
    exit_price: Optional[float]
    entry_time: datetime
    exit_time: Optional[datetime]
    status: TradeStatus
    pnl: Optional[float]
    pnl_percent: Optional[float]
    fees: float
    strategy: str
    notes: str
    tags: List[str]
    metadata: Dict
    
    def to_dict(self) -> Dict:
        return {
            "id": self.id,
            "symbol": self.symbol,
            "side": self.side.value,
            "qty": self.qty,
            "entry_price": self.entry_price,
            "exit_price": self.exit_price,
            "entry_time": self.entry_time.isoformat() if self.entry_time else None,
            "exit_time": self.exit_time.isoformat() if self.exit_time else None,
            "status": self.status.value,
            "pnl": self.pnl,
            "pnl_percent": self.pnl_percent,
            "fees": self.fees,
            "strategy": self.strategy,
            "notes": self.notes,
            "tags": self.tags,
            "metadata": self.metadata
        }


@dataclass
class Position:
    """Open position"""
    symbol: str
    qty: int
    avg_price: float
    current_price: float
    market_value: float
    unrealized_pnl: float
    unrealized_pnl_percent: float
    opened_at: datetime
    strategy: str
    
    def to_dict(self) -> Dict:
        return {
            "symbol": self.symbol,
            "qty": self.qty,
            "avg_price": self.avg_price,
            "current_price": self.current_price,
            "market_value": self.market_value,
            "unrealized_pnl": self.unrealized_pnl,
            "unrealized_pnl_percent": self.unrealized_pnl_percent,
            "opened_at": self.opened_at.isoformat(),
            "strategy": self.strategy
        }


@dataclass
class DailyPnL:
    """Daily P&L summary"""
    date: datetime
    realized_pnl: float
    unrealized_pnl: float
    total_pnl: float
    trades: int
    winning_trades: int
    losing_trades: int
    fees: float
    
    def to_dict(self) -> Dict:
        return {
            "date": self.date.isoformat(),
            "realized_pnl": self.realized_pnl,
            "unrealized_pnl": self.unrealized_pnl,
            "total_pnl": self.total_pnl,
            "trades": self.trades,
            "winning_trades": self.winning_trades,
            "losing_trades": self.losing_trades,
            "fees": self.fees
        }


class TradeLogger:
    """Logs and tracks trades and P&L"""
    
    def __init__(self, db_path: str = None):
        """Initialize trade logger"""
        self.db = DatabaseManager(db_path) if db_path else DatabaseManager()
        self._ensure_tables()
        self._positions: Dict[str, Position] = {}
    
    def _ensure_tables(self) -> None:
        """Ensure required tables exist"""
        # Note: DatabaseManager should have these tables from Phase 1
        pass
    
    def log_trade_open(self, symbol: str, side: str, qty: int,
                       price: float, strategy: str = "",
                       notes: str = "", tags: List[str] = None,
                       metadata: Dict = None, order_id: str = None) -> int:
        """
        Log a trade opening.
        
        Args:
            symbol: Stock symbol
            side: "buy" or "sell"
            qty: Number of shares
            price: Entry price
            strategy: Strategy name
            notes: Trade notes
            tags: Trade tags
            metadata: Additional metadata
            order_id: Associated order ID
            
        Returns:
            Trade ID
        """
        # Map to database schema
        # symbol -> ticker, side -> action, qty -> quantity
        total_amount = qty * price
        
        query = """
        INSERT INTO trades (ticker, action, asset_type, quantity, entry_price, 
                           total_amount, status, signal_id, notes, agent_id)
        VALUES (?, ?, 'stock', ?, ?, ?, 'open', ?, ?, 'trade_logger')
        """
        
        result = self.db.execute(query, (
            symbol,
            side,
            qty,
            price,
            total_amount,
            strategy or order_id or '',
            notes
        ))
        
        trade_id = result.lastrowid
        
        # Update position tracking
        self._update_position_on_open(symbol, side, qty, price, strategy)
        
        return trade_id
    
    def log_trade_close(self, trade_id: int, exit_price: float,
                        fees: float = 0, notes: str = "") -> Trade:
        """
        Log a trade closing.
        
        Args:
            trade_id: Trade ID to close
            exit_price: Exit price
            fees: Trading fees
            notes: Closing notes
            
        Returns:
            Updated Trade object
        """
        # Get existing trade
        trade = self.get_trade(trade_id)
        if not trade:
            raise ValueError(f"Trade {trade_id} not found")
        
        # Calculate P&L
        if trade.side == TradeSide.BUY:
            pnl = (exit_price - trade.entry_price) * trade.qty - fees
        else:
            pnl = (trade.entry_price - exit_price) * trade.qty - fees
        
        pnl_percent = (pnl / (trade.entry_price * trade.qty)) * 100 if trade.entry_price > 0 else 0
        
        # Update trade - use existing schema columns
        query = """
        UPDATE trades 
        SET exit_price = ?, status = 'closed', 
            pnl = ?, pnl_percent = ?, notes = ?, updated_at = ?
        WHERE id = ?
        """
        
        self.db.execute(query, (
            exit_price,
            pnl,
            pnl_percent,
            notes,
            datetime.now(),
            trade_id
        ))
        
        # Update position tracking
        self._update_position_on_close(trade.symbol, trade.side, trade.qty, exit_price)
        
        # Update daily summary
        self._update_daily_summary(pnl, fees)
        
        return self.get_trade(trade_id)
    
    def get_trade(self, trade_id: int) -> Optional[Trade]:
        """Get a trade by ID"""
        query = "SELECT * FROM trades WHERE id = ?"
        row = self.db.fetch_one(query, (trade_id,))
        
        if not row:
            return None
        
        return self._row_to_trade(row)
    
    def get_trades(self, symbol: str = None, status: TradeStatus = None,
                   start_date: datetime = None, end_date: datetime = None,
                   limit: int = 100) -> List[Trade]:
        """Get trades with filters"""
        query = "SELECT * FROM trades WHERE 1=1"
        params = []
        
        if symbol:
            query += " AND symbol = ?"
            params.append(symbol)
        
        if status:
            query += " AND status = ?"
            params.append(status.value)
        
        if start_date:
            query += " AND entry_time >= ?"
            params.append(start_date)
        
        if end_date:
            query += " AND entry_time <= ?"
            params.append(end_date)
        
        query += " ORDER BY entry_time DESC LIMIT ?"
        params.append(limit)
        
        rows = self.db.fetch_all(query, tuple(params))
        
        return [self._row_to_trade(row) for row in rows]
    
    def get_open_trades(self) -> List[Trade]:
        """Get all open trades"""
        return self.get_trades(status=TradeStatus.OPEN)
    
    def get_closed_trades(self, days: int = 30) -> List[Trade]:
        """Get closed trades from last N days"""
        start_date = datetime.now() - timedelta(days=days)
        return self.get_trades(status=TradeStatus.CLOSED, start_date=start_date)
    
    def get_positions(self) -> Dict[str, Position]:
        """Get all open positions"""
        query = """
        SELECT ticker as symbol, SUM(quantity) as qty, 
               SUM(quantity * entry_price) / SUM(quantity) as avg_price,
               MIN(timestamp) as opened_at,
               signal_id as strategy
        FROM trades
        WHERE status = 'open'
        GROUP BY ticker
        HAVING qty > 0
        """
        
        rows = self.db.fetch_all(query)
        
        positions = {}
        for row in rows:
            symbol = row["symbol"]
            positions[symbol] = Position(
                symbol=symbol,
                qty=row["qty"],
                avg_price=row["avg_price"],
                current_price=row["avg_price"],  # Would need market data for real price
                market_value=row["qty"] * row["avg_price"],
                unrealized_pnl=0,  # Would calculate with current price
                unrealized_pnl_percent=0,
                opened_at=datetime.fromisoformat(row["opened_at"]) if row.get("opened_at") else datetime.now(),
                strategy=row.get("strategy", "")
            )
        
        self._positions = positions
        return positions
    
    def update_position_prices(self, prices: Dict[str, float]) -> None:
        """Update position prices with current market data"""
        for symbol, price in prices.items():
            if symbol in self._positions:
                pos = self._positions[symbol]
                pos.current_price = price
                pos.market_value = pos.qty * price
                pos.unrealized_pnl = (price - pos.avg_price) * pos.qty
                pos.unrealized_pnl_percent = (pos.unrealized_pnl / (pos.avg_price * pos.qty)) * 100
    
    def calculate_daily_pnl(self, date: datetime = None) -> DailyPnL:
        """Calculate P&L for a specific day"""
        if date is None:
            date = datetime.now().date()
        
        start = datetime.combine(date, datetime.min.time())
        end = start + timedelta(days=1)
        
        # Get closed trades for the day
        trades = self.get_trades(status=TradeStatus.CLOSED, start_date=start, end_date=end)
        
        realized_pnl = sum(t.pnl for t in trades if t.pnl)
        fees = sum(t.fees for t in trades)
        winning_trades = sum(1 for t in trades if t.pnl and t.pnl > 0)
        losing_trades = sum(1 for t in trades if t.pnl and t.pnl < 0)
        
        # Get unrealized P&L from open positions
        positions = self.get_positions()
        unrealized_pnl = sum(p.unrealized_pnl for p in positions.values())
        
        return DailyPnL(
            date=date,
            realized_pnl=realized_pnl,
            unrealized_pnl=unrealized_pnl,
            total_pnl=realized_pnl + unrealized_pnl,
            trades=len(trades),
            winning_trades=winning_trades,
            losing_trades=losing_trades,
            fees=fees
        )
    
    def calculate_cumulative_pnl(self, start_date: datetime = None) -> float:
        """Calculate cumulative P&L from a date"""
        if start_date is None:
            start_date = datetime.now() - timedelta(days=365)
        
        trades = self.get_trades(status=TradeStatus.CLOSED, start_date=start_date)
        
        return sum(t.pnl for t in trades if t.pnl)
    
    def get_trade_statistics(self, days: int = 30) -> Dict:
        """Get trade statistics for a period"""
        start_date = datetime.now() - timedelta(days=days)
        trades = self.get_trades(status=TradeStatus.CLOSED, start_date=start_date)
        
        if not trades:
            return {
                "total_trades": 0,
                "win_rate": 0,
                "total_pnl": 0,
                "avg_pnl": 0,
                "avg_win": 0,
                "avg_loss": 0,
                "profit_factor": 0,
                "max_win": 0,
                "max_loss": 0
            }
        
        pnls = [t.pnl for t in trades if t.pnl is not None]
        wins = [p for p in pnls if p > 0]
        losses = [p for p in pnls if p < 0]
        
        return {
            "total_trades": len(trades),
            "win_rate": len(wins) / len(trades) * 100 if trades else 0,
            "total_pnl": sum(pnls),
            "avg_pnl": statistics.mean(pnls) if pnls else 0,
            "avg_win": statistics.mean(wins) if wins else 0,
            "avg_loss": statistics.mean(losses) if losses else 0,
            "profit_factor": abs(sum(wins) / sum(losses)) if losses and sum(losses) != 0 else 0,
            "max_win": max(wins) if wins else 0,
            "max_loss": min(losses) if losses else 0
        }
    
    def _update_position_on_open(self, symbol: str, side: str, qty: int,
                                 price: float, strategy: str) -> None:
        """Update position tracking on trade open"""
        # This would update the positions table
        pass
    
    def _update_position_on_close(self, symbol: str, side: str,
                                   qty: int, price: float) -> None:
        """Update position tracking on trade close"""
        # This would update the positions table
        pass
    
    def _update_daily_summary(self, pnl: float, fees: float) -> None:
        """Update daily summary table"""
        today = datetime.now().date()
        
        # The daily_summary table has columns: date, starting_equity, ending_equity, realized_pnl, 
        # unrealized_pnl, total_trades, winning_trades, losing_trades, win_rate, etc.
        # We need to update realized_pnl and total_trades
        
        # First try to get existing record for today
        existing = self.db.fetch_one(
            "SELECT * FROM daily_summary WHERE date = ?",
            (today,)
        )
        
        if existing:
            # Update existing record
            query = """
            UPDATE daily_summary 
            SET realized_pnl = realized_pnl + ?,
                total_trades = total_trades + 1,
                ending_equity = ending_equity + ?
            WHERE date = ?
            """
            self.db.execute(query, (pnl, pnl, today))
        else:
            # Create new record for today
            # Need to provide starting_equity and available_cash (NOT NULL)
            query = """
            INSERT INTO daily_summary (date, starting_equity, ending_equity, realized_pnl, total_trades, available_cash)
            VALUES (?, 0, ?, ?, 1, 0)
            """
            self.db.execute(query, (today, pnl, pnl))
    
    def _row_to_trade(self, row: Dict) -> Trade:
        """Convert database row to Trade object"""
        # Map database columns to Trade object
        # ticker -> symbol, action -> side, quantity -> qty
        return Trade(
            id=row.get("id"),
            symbol=row.get("ticker", ""),
            side=TradeSide(row.get("action", "buy")),
            qty=row.get("quantity", 0),
            entry_price=row.get("entry_price", 0),
            exit_price=row.get("exit_price"),
            entry_time=datetime.fromisoformat(row["timestamp"]) if row.get("timestamp") else None,
            exit_time=datetime.fromisoformat(row["updated_at"]) if row.get("updated_at") and row.get("status") == "closed" else None,
            status=TradeStatus(row.get("status", "open")),
            pnl=row.get("pnl"),
            pnl_percent=row.get("pnl_percent"),
            fees=0,  # Not tracked in this schema
            strategy=row.get("signal_id", ""),
            notes=row.get("notes", ""),
            tags=[],  # Not tracked in this schema
            metadata={}  # Not tracked in this schema
        )


# Convenience functions for OpenClaw integration
def log_trade(symbol: str, side: str, qty: int, price: float,
              strategy: str = "", notes: str = "") -> Dict:
    """
    Log a trade.
    
    Args:
        symbol: Stock symbol
        side: "buy" or "sell"
        qty: Number of shares
        price: Price
        strategy: Strategy name
        notes: Trade notes
        
    Returns:
        Dict with trade ID
    """
    logger = TradeLogger()
    trade_id = logger.log_trade_open(symbol, side, qty, price, strategy, notes)
    return {"trade_id": trade_id, "success": True}


def close_trade(trade_id: int, exit_price: float, fees: float = 0) -> Dict:
    """
    Close a trade.
    
    Args:
        trade_id: Trade ID
        exit_price: Exit price
        fees: Trading fees
        
    Returns:
        Dict with trade details
    """
    logger = TradeLogger()
    trade = logger.log_trade_close(trade_id, exit_price, fees)
    return trade.to_dict()


def get_daily_pnl(date: str = None) -> Dict:
    """
    Get daily P&L.
    
    Args:
        date: Date string (YYYY-MM-DD) or None for today
        
    Returns:
        Dict with P&L data
    """
    logger = TradeLogger()
    
    if date:
        date = datetime.strptime(date, "%Y-%m-%d").date()
    else:
        date = None
    
    pnl = logger.calculate_daily_pnl(date)
    return pnl.to_dict()


def get_trade_history(days: int = 30, symbol: str = None) -> List[Dict]:
    """
    Get trade history.
    
    Args:
        days: Number of days to look back
        symbol: Filter by symbol (optional)
        
    Returns:
        List of trade dicts
    """
    logger = TradeLogger()
    start_date = datetime.now() - timedelta(days=days)
    trades = logger.get_trades(symbol=symbol, start_date=start_date)
    return [t.to_dict() for t in trades]


if __name__ == "__main__":
    # Test the trade logger
    print("Testing Trade Logger...")
    
    logger = TradeLogger()
    
    # Log a trade open
    print("\nLogging trade open...")
    trade_id = logger.log_trade_open(
        symbol="AAPL",
        side="buy",
        qty=100,
        price=150.00,
        strategy="momentum",
        notes="Test trade"
    )
    print(f"Trade ID: {trade_id}")
    
    # Get open trades
    print("\nGetting open trades...")
    open_trades = logger.get_open_trades()
    print(f"Open trades: {len(open_trades)}")
    
    # Close the trade
    print("\nClosing trade...")
    closed_trade = logger.log_trade_close(trade_id, exit_price=155.00, fees=1.00)
    print(f"P&L: ${closed_trade.pnl:.2f} ({closed_trade.pnl_percent:.2f}%)")
    
    # Get daily P&L
    print("\nCalculating daily P&L...")
    daily_pnl = logger.calculate_daily_pnl()
    print(f"Daily P&L: ${daily_pnl.realized_pnl:.2f}")