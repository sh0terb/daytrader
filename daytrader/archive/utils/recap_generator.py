"""
Recap Generator Module
Task: EXC-007 - Generate trading recaps and reports

Generates:
- Daily trading recap
- Weekly performance summary
- Trade analysis
- Strategy performance
- Risk metrics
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


class RecapPeriod(Enum):
    """Recap periods"""
    DAILY = "daily"
    WEEKLY = "weekly"
    MONTHLY = "monthly"
    YEARLY = "yearly"


class TradeResult(Enum):
    """Trade results"""
    WIN = "win"
    LOSS = "loss"
    BREAKEVEN = "breakeven"


@dataclass
class TradeSummary:
    """Summary of a single trade"""
    symbol: str
    side: str
    entry_price: float
    exit_price: float
    qty: int
    pnl: float
    pnl_percent: float
    entry_time: datetime
    exit_time: datetime
    hold_time: timedelta
    strategy: str
    result: TradeResult
    
    def to_dict(self) -> Dict:
        return {
            "symbol": self.symbol,
            "side": self.side,
            "entry_price": self.entry_price,
            "exit_price": self.exit_price,
            "qty": self.qty,
            "pnl": self.pnl,
            "pnl_percent": self.pnl_percent,
            "entry_time": self.entry_time.isoformat(),
            "exit_time": self.exit_time.isoformat(),
            "hold_time": str(self.hold_time),
            "strategy": self.strategy,
            "result": self.result.value
        }


@dataclass
class PerformanceMetrics:
    """Performance metrics for a period"""
    total_trades: int
    winning_trades: int
    losing_trades: int
    breakeven_trades: int
    win_rate: float
    total_pnl: float
    total_pnl_percent: float
    avg_win: float
    avg_loss: float
    avg_pnl: float
    profit_factor: float
    max_win: float
    max_loss: float
    avg_hold_time: timedelta
    best_trade: Optional[TradeSummary]
    worst_trade: Optional[TradeSummary]
    longest_hold: Optional[TradeSummary]
    shortest_hold: Optional[TradeSummary]
    
    def to_dict(self) -> Dict:
        return {
            "total_trades": self.total_trades,
            "winning_trades": self.winning_trades,
            "losing_trades": self.losing_trades,
            "breakeven_trades": self.breakeven_trades,
            "win_rate": self.win_rate,
            "total_pnl": self.total_pnl,
            "total_pnl_percent": self.total_pnl_percent,
            "avg_win": self.avg_win,
            "avg_loss": self.avg_loss,
            "avg_pnl": self.avg_pnl,
            "profit_factor": self.profit_factor,
            "max_win": self.max_win,
            "max_loss": self.max_loss,
            "avg_hold_time": str(self.avg_hold_time),
            "best_trade": self.best_trade.to_dict() if self.best_trade else None,
            "worst_trade": self.worst_trade.to_dict() if self.worst_trade else None,
            "longest_hold": self.longest_hold.to_dict() if self.longest_hold else None,
            "shortest_hold": self.shortest_hold.to_dict() if self.shortest_hold else None
        }


@dataclass
class DailyRecap:
    """Daily trading recap"""
    date: datetime
    metrics: PerformanceMetrics
    trades: List[TradeSummary]
    open_positions: List[Dict]
    account_value: float
    account_change: float
    account_change_percent: float
    notes: str = ""
    
    def to_dict(self) -> Dict:
        return {
            "date": self.date.isoformat(),
            "metrics": self.metrics.to_dict(),
            "trades": [t.to_dict() for t in self.trades],
            "open_positions": self.open_positions,
            "account_value": self.account_value,
            "account_change": self.account_change,
            "account_change_percent": self.account_change_percent,
            "notes": self.notes
        }
    
    def to_markdown(self) -> str:
        """Convert recap to markdown format"""
        md = f"""# 📊 Daily Trading Recap
**Date:** {self.date.strftime('%Y-%m-%d')}

## 📈 Performance Summary

| Metric | Value |
|--------|-------|
| Total Trades | {self.metrics.total_trades} |
| Win Rate | {self.metrics.win_rate:.1f}% |
| Total P&L | ${self.metrics.total_pnl:.2f} ({self.metrics.total_pnl_percent:+.2f}%) |
| Profit Factor | {self.metrics.profit_factor:.2f} |
| Avg Win | ${self.metrics.avg_win:.2f} |
| Avg Loss | ${self.metrics.avg_loss:.2f} |
| Max Win | ${self.metrics.max_win:.2f} |
| Max Loss | ${self.metrics.max_loss:.2f} |
| Avg Hold Time | {self.metrics.avg_hold_time} |

## 💰 Account

| Metric | Value |
|--------|-------|
| Account Value | ${self.account_value:.2f} |
| Daily Change | ${self.account_change:.2f} ({self.account_change_percent:+.2f}%) |

## 🏆 Best & Worst Trades

**Best Trade:** {self.metrics.best_trade.symbol if self.metrics.best_trade else 'N/A'} ${self.metrics.best_trade.pnl:.2f if self.metrics.best_trade else 0}
**Worst Trade:** {self.metrics.worst_trade.symbol if self.metrics.worst_trade else 'N/A'} ${self.metrics.worst_trade.pnl:.2f if self.metrics.worst_trade else 0}

## 📋 Trade Details

"""
        for trade in self.trades:
            emoji = "🟢" if trade.result == TradeResult.WIN else "🔴" if trade.result == TradeResult.LOSS else "⚪"
            md += f"- {emoji} **{trade.symbol}** {trade.side.upper()} ${trade.pnl:.2f} ({trade.pnl_percent:+.2f}%) - {trade.hold_time}\n"
        
        if self.open_positions:
            md += "\n## 📌 Open Positions\n\n"
            for pos in self.open_positions:
                md += f"- **{pos['symbol']}** {pos['qty']} shares @ ${pos['avg_price']:.2f}\n"
        
        return md


class RecapGenerator:
    """Generates trading recaps and reports"""
    
    def __init__(self, db_path: str = None, account_value: float = 10000):
        """Initialize recap generator"""
        self.db = DatabaseManager(db_path) if db_path else DatabaseManager()
        self.account_value = account_value
        self.initial_value = account_value
    
    def generate_daily_recap(self, date: datetime = None) -> DailyRecap:
        """
        Generate daily trading recap.
        
        Args:
            date: Date to generate recap for (default: today)
            
        Returns:
            DailyRecap object
        """
        if date is None:
            date = datetime.now()
        
        # Get trades for the day
        trades = self._get_trades_for_period(date, date + timedelta(days=1))
        
        # Calculate metrics
        metrics = self._calculate_metrics(trades)
        
        # Get open positions
        open_positions = self._get_open_positions()
        
        # Calculate account change
        account_change = metrics.total_pnl
        account_change_percent = (account_change / self.account_value * 100) if self.account_value > 0 else 0
        
        return DailyRecap(
            date=date,
            metrics=metrics,
            trades=trades,
            open_positions=open_positions,
            account_value=self.account_value,
            account_change=account_change,
            account_change_percent=account_change_percent
        )
    
    def generate_weekly_recap(self, end_date: datetime = None) -> PerformanceMetrics:
        """
        Generate weekly performance metrics.
        
        Args:
            end_date: End date (default: today)
            
        Returns:
            PerformanceMetrics object
        """
        if end_date is None:
            end_date = datetime.now()
        
        start_date = end_date - timedelta(days=7)
        trades = self._get_trades_for_period(start_date, end_date)
        
        return self._calculate_metrics(trades)
    
    def generate_monthly_recap(self, end_date: datetime = None) -> PerformanceMetrics:
        """
        Generate monthly performance metrics.
        
        Args:
            end_date: End date (default: today)
            
        Returns:
            PerformanceMetrics object
        """
        if end_date is None:
            end_date = datetime.now()
        
        start_date = end_date - timedelta(days=30)
        trades = self._get_trades_for_period(start_date, end_date)
        
        return self._calculate_metrics(trades)
    
    def generate_strategy_recap(self, strategy: str, 
                                period: RecapPeriod = RecapPeriod.DAILY) -> PerformanceMetrics:
        """
        Generate performance metrics for a specific strategy.
        
        Args:
            strategy: Strategy name
            period: Time period
            
        Returns:
            PerformanceMetrics object
        """
        end_date = datetime.now()
        
        if period == RecapPeriod.DAILY:
            start_date = end_date - timedelta(days=1)
        elif period == RecapPeriod.WEEKLY:
            start_date = end_date - timedelta(days=7)
        elif period == RecapPeriod.MONTHLY:
            start_date = end_date - timedelta(days=30)
        else:
            start_date = end_date - timedelta(days=365)
        
        trades = self._get_trades_for_period(start_date, end_date, strategy=strategy)
        
        return self._calculate_metrics(trades)
    
    def generate_symbol_recap(self, symbol: str,
                              period: RecapPeriod = RecapPeriod.DAILY) -> PerformanceMetrics:
        """
        Generate performance metrics for a specific symbol.
        
        Args:
            symbol: Stock symbol
            period: Time period
            
        Returns:
            PerformanceMetrics object
        """
        end_date = datetime.now()
        
        if period == RecapPeriod.DAILY:
            start_date = end_date - timedelta(days=1)
        elif period == RecapPeriod.WEEKLY:
            start_date = end_date - timedelta(days=7)
        elif period == RecapPeriod.MONTHLY:
            start_date = end_date - timedelta(days=30)
        else:
            start_date = end_date - timedelta(days=365)
        
        trades = self._get_trades_for_period(start_date, end_date, symbol=symbol)
        
        return self._calculate_metrics(trades)
    
    def _get_trades_for_period(self, start_date: datetime, end_date: datetime,
                               symbol: str = None, strategy: str = None) -> List[TradeSummary]:
        """Get trades for a time period"""
        query = """
        SELECT * FROM trades
        WHERE exit_time >= ? AND exit_time < ?
        AND status = 'closed'
        """
        params = [start_date, end_date]
        
        if symbol:
            query += " AND symbol = ?"
            params.append(symbol)
        
        if strategy:
            query += " AND strategy = ?"
            params.append(strategy)
        
        query += " ORDER BY exit_time DESC"
        
        rows = self.db.fetch_all(query, tuple(params))
        
        trades = []
        for row in rows:
            pnl = row.get("pnl", 0) or 0
            entry_price = row.get("entry_price", 0) or 0
            
            if pnl > 0:
                result = TradeResult.WIN
            elif pnl < 0:
                result = TradeResult.LOSS
            else:
                result = TradeResult.BREAKEVEN
            
            entry_time = datetime.fromisoformat(row["entry_time"]) if row.get("entry_time") else start_date
            exit_time = datetime.fromisoformat(row["exit_time"]) if row.get("exit_time") else end_date
            hold_time = exit_time - entry_time if exit_time and entry_time else timedelta(0)
            
            trades.append(TradeSummary(
                symbol=row.get("symbol", ""),
                side=row.get("side", ""),
                entry_price=entry_price,
                exit_price=row.get("exit_price", 0) or 0,
                qty=row.get("qty", 0) or 0,
                pnl=pnl,
                pnl_percent=(pnl / entry_price * 100) if entry_price > 0 else 0,
                entry_time=entry_time,
                exit_time=exit_time,
                hold_time=hold_time,
                strategy=row.get("strategy", ""),
                result=result
            ))
        
        return trades
    
    def _get_open_positions(self) -> List[Dict]:
        """Get open positions"""
        query = """
        SELECT symbol, qty, avg_price, market_value, unrealized_pnl
        FROM positions
        WHERE qty > 0
        """
        
        rows = self.db.fetch_all(query)
        
        return [dict(row) for row in rows]
    
    def _calculate_metrics(self, trades: List[TradeSummary]) -> PerformanceMetrics:
        """Calculate performance metrics from trades"""
        if not trades:
            return PerformanceMetrics(
                total_trades=0,
                winning_trades=0,
                losing_trades=0,
                breakeven_trades=0,
                win_rate=0,
                total_pnl=0,
                total_pnl_percent=0,
                avg_win=0,
                avg_loss=0,
                avg_pnl=0,
                profit_factor=0,
                max_win=0,
                max_loss=0,
                avg_hold_time=timedelta(0),
                best_trade=None,
                worst_trade=None,
                longest_hold=None,
                shortest_hold=None
            )
        
        # Count wins/losses
        wins = [t for t in trades if t.result == TradeResult.WIN]
        losses = [t for t in trades if t.result == TradeResult.LOSS]
        breakevens = [t for t in trades if t.result == TradeResult.BREAKEVEN]
        
        # Calculate metrics
        total_pnl = sum(t.pnl for t in trades)
        total_pnl_percent = sum(t.pnl_percent for t in trades)
        
        win_pnls = [t.pnl for t in wins]
        loss_pnls = [t.pnl for t in losses]
        
        avg_win = statistics.mean(win_pnls) if win_pnls else 0
        avg_loss = statistics.mean(loss_pnls) if loss_pnls else 0
        avg_pnl = statistics.mean([t.pnl for t in trades])
        
        profit_factor = abs(sum(win_pnls) / sum(loss_pnls)) if loss_pnls and sum(loss_pnls) != 0 else 0
        
        max_win = max(win_pnls) if win_pnls else 0
        max_loss = min(loss_pnls) if loss_pnls else 0
        
        hold_times = [t.hold_time for t in trades if t.hold_time]
        avg_hold_time = sum(hold_times, timedelta(0)) / len(hold_times) if hold_times else timedelta(0)
        
        # Find best/worst trades
        best_trade = max(trades, key=lambda t: t.pnl) if trades else None
        worst_trade = min(trades, key=lambda t: t.pnl) if trades else None
        
        # Find longest/shortest holds
        trades_with_hold = [t for t in trades if t.hold_time]
        longest_hold = max(trades_with_hold, key=lambda t: t.hold_time) if trades_with_hold else None
        shortest_hold = min(trades_with_hold, key=lambda t: t.hold_time) if trades_with_hold else None
        
        return PerformanceMetrics(
            total_trades=len(trades),
            winning_trades=len(wins),
            losing_trades=len(losses),
            breakeven_trades=len(breakevens),
            win_rate=len(wins) / len(trades) * 100 if trades else 0,
            total_pnl=total_pnl,
            total_pnl_percent=total_pnl_percent,
            avg_win=avg_win,
            avg_loss=avg_loss,
            avg_pnl=avg_pnl,
            profit_factor=profit_factor,
            max_win=max_win,
            max_loss=max_loss,
            avg_hold_time=avg_hold_time,
            best_trade=best_trade,
            worst_trade=worst_trade,
            longest_hold=longest_hold,
            shortest_hold=shortest_hold
        )
    
    def save_recap(self, recap: DailyRecap) -> None:
        """Save recap to database"""
        query = """
        INSERT INTO daily_recaps (date, metrics, trades, account_value, account_change, notes)
        VALUES (?, ?, ?, ?, ?, ?)
        """
        
        self.db.execute(query, (
            recap.date,
            json.dumps(recap.metrics.to_dict()),
            json.dumps([t.to_dict() for t in recap.trades]),
            recap.account_value,
            recap.account_change,
            recap.notes
        ))


# Convenience functions for OpenClaw integration
def generate_daily_recap(date: str = None) -> Dict:
    """
    Generate daily trading recap.
    
    Args:
        date: Date string (YYYY-MM-DD) or None for today
        
    Returns:
        Dict with recap data
    """
    generator = RecapGenerator()
    
    if date:
        date = datetime.strptime(date, "%Y-%m-%d")
    else:
        date = None
    
    recap = generator.generate_daily_recap(date)
    return recap.to_dict()


def generate_weekly_recap() -> Dict:
    """
    Generate weekly performance recap.
    
    Returns:
        Dict with performance metrics
    """
    generator = RecapGenerator()
    metrics = generator.generate_weekly_recap()
    return metrics.to_dict()


def generate_strategy_recap(strategy: str, period: str = "daily") -> Dict:
    """
    Generate strategy performance recap.
    
    Args:
        strategy: Strategy name
        period: "daily", "weekly", "monthly", or "yearly"
        
    Returns:
        Dict with performance metrics
    """
    generator = RecapGenerator()
    
    try:
        period_enum = RecapPeriod(period)
    except ValueError:
        period_enum = RecapPeriod.DAILY
    
    metrics = generator.generate_strategy_recap(strategy, period_enum)
    return metrics.to_dict()


if __name__ == "__main__":
    # Test the recap generator
    print("Testing Recap Generator...")
    
    generator = RecapGenerator(account_value=10000)
    
    # Generate daily recap
    print("\nGenerating daily recap...")
    recap = generator.generate_daily_recap()
    print(f"Total trades: {recap.metrics.total_trades}")
    print(f"Total P&L: ${recap.metrics.total_pnl:.2f}")
    
    # Print markdown
    print("\n" + recap.to_markdown())