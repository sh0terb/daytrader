"""
Daily Target Tracker Module
Tracks daily portfolio progress toward 5% profit target

Philosophy: Small wins compound better than chasing home runs.
Track daily P/L and adjust behavior based on progress.
"""

import os
import json
from datetime import datetime, timedelta
from typing import Dict, Optional, Tuple
from dataclasses import dataclass, field

# Local imports
import sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from utils.db import DatabaseManager
from utils.alpaca_client import AlpacaClient


@dataclass
class DailyProgress:
    """Daily progress toward target"""
    date: str
    starting_equity: float
    current_equity: float
    realized_pnl: float
    unrealized_pnl: float
    total_pnl: float
    total_pnl_percent: float
    target_percent: float = 5.0
    loss_limit_percent: float = 5.0
    
    @property
    def progress_percent(self) -> float:
        """Progress toward daily target (0-100%)"""
        return min(100, (self.total_pnl_percent / self.target_percent) * 100)
    
    @property
    def status(self) -> str:
        """Status based on progress"""
        if self.total_pnl_percent >= self.target_percent:
            return "target_hit"
        elif self.total_pnl_percent >= self.target_percent * 0.5:
            return "on_track"
        elif self.total_pnl_percent >= 0:
            return "behind_target"
        elif self.total_pnl_percent >= -self.loss_limit_percent * 0.5:
            return "small_loss"
        elif self.total_pnl_percent >= -self.loss_limit_percent:
            return "near_limit"
        else:
            return "limit_hit"
    
    @property
    def position_sizing_multiplier(self) -> float:
        """Multiplier for position sizing based on progress"""
        if self.total_pnl_percent >= self.target_percent:
            return 0.5  # Reduce size, lock in profits
        elif self.total_pnl_percent >= self.target_percent * 0.5:
            return 1.0  # Standard sizing
        elif self.total_pnl_percent >= 0:
            return 1.25  # Slightly increase to catch up
        else:
            return 0.75  # Reduce size, protect capital
    
    @property
    def should_lock_profits(self) -> bool:
        """Whether to aggressively lock in profits"""
        return self.total_pnl_percent >= self.target_percent * 0.75
    
    def to_dict(self) -> Dict:
        return {
            "date": self.date,
            "starting_equity": self.starting_equity,
            "current_equity": self.current_equity,
            "realized_pnl": self.realized_pnl,
            "unrealized_pnl": self.unrealized_pnl,
            "total_pnl": self.total_pnl,
            "total_pnl_percent": self.total_pnl_percent,
            "target_percent": self.target_percent,
            "progress_percent": self.progress_percent,
            "status": self.status,
            "position_sizing_multiplier": self.position_sizing_multiplier,
            "should_lock_profits": self.should_lock_profits
        }


class DailyTargetTracker:
    """Tracks daily progress toward 5% profit target"""
    
    def __init__(self, db_path: str = None, target_percent: float = 5.0, loss_limit_percent: float = 5.0):
        self.db = DatabaseManager(db_path) if db_path else DatabaseManager()
        self.client = AlpacaClient()
        self.target_percent = target_percent
        self.loss_limit_percent = loss_limit_percent
        self._daily_cache: Dict[str, DailyProgress] = {}
    
    def get_starting_equity(self) -> float:
        """Get equity at start of trading day"""
        today = datetime.now().date().isoformat()
        
        # Check cache first
        cache_key = f"starting_equity_{today}"
        if cache_key in self._daily_cache:
            return self._daily_cache[cache_key]
        
        # Try to get from database
        try:
            query = """
            SELECT equity FROM daily_summaries 
            WHERE date = ? AND summary_type = 'start_of_day'
            """
            result = self.db.fetch_one(query, (today,))
            if result:
                self._daily_cache[cache_key] = float(result['equity'])
                return float(result['equity'])
        except:
            pass
        
        # If not in database, use current equity as starting point
        # This handles first run of the day
        account = self.client.get_account()
        current_equity = float(account['equity'])
        
        # Store as starting equity for today
        try:
            self._save_starting_equity(today, current_equity)
        except:
            pass
        
        self._daily_cache[cache_key] = current_equity
        return current_equity
    
    def _save_starting_equity(self, date: str, equity: float) -> None:
        """Save starting equity for the day"""
        query = """
        INSERT OR REPLACE INTO daily_summaries (date, summary_type, equity, timestamp)
        VALUES (?, 'start_of_day', ?, ?)
        """
        self.db.execute(query, (date, equity, datetime.now().isoformat()))
    
    def get_current_progress(self) -> DailyProgress:
        """Get current progress toward daily target"""
        today = datetime.now().date().isoformat()
        
        # Get starting equity
        starting_equity = self.get_starting_equity()
        
        # Get current account state
        account = self.client.get_account()
        current_equity = float(account['equity'])
        cash = float(account['cash'])
        
        # Get positions
        positions = self.client.get_positions()
        unrealized_pnl = sum(float(p['unrealized_pl']) for p in positions) if positions else 0
        
        # Calculate realized P/L (from database or estimate)
        realized_pnl = self._get_realized_pnl(today)
        
        # Calculate totals
        total_pnl = current_equity - starting_equity
        total_pnl_percent = (total_pnl / starting_equity * 100) if starting_equity > 0 else 0
        
        return DailyProgress(
            date=today,
            starting_equity=starting_equity,
            current_equity=current_equity,
            realized_pnl=realized_pnl,
            unrealized_pnl=unrealized_pnl,
            total_pnl=total_pnl,
            total_pnl_percent=total_pnl_percent,
            target_percent=self.target_percent,
            loss_limit_percent=self.loss_limit_percent
        )
    
    def _get_realized_pnl(self, date: str) -> float:
        """Get realized P/L for today"""
        try:
            query = """
            SELECT SUM(realized_pnl) as total_realized
            FROM trades 
            WHERE date(timestamp) = ? AND status = 'closed'
            """
            result = self.db.fetch_one(query, (date,))
            if result and result.get('total_realized'):
                return float(result['total_realized'])
        except:
            pass
        return 0.0
    
    def get_position_sizing_advice(self) -> Dict:
        """Get advice for position sizing based on daily progress"""
        progress = self.get_current_progress()
        
        return {
            "status": progress.status,
            "progress_percent": progress.progress_percent,
            "total_pnl_percent": progress.total_pnl_percent,
            "position_sizing_multiplier": progress.position_sizing_multiplier,
            "should_lock_profits": progress.should_lock_profits,
            "advice": self._get_advice_text(progress)
        }
    
    def _get_advice_text(self, progress: DailyProgress) -> str:
        """Generate human-readable advice"""
        if progress.status == "target_hit":
            return f"🎯 Target hit! +{progress.total_pnl_percent:.2f}% today. Reduce position sizes and lock in profits."
        elif progress.status == "on_track":
            return f"✅ On track: {progress.progress_percent:.0f}% to target. Maintain current sizing, lock profits at +1.5%."
        elif progress.status == "behind_target":
            return f"📈 Behind target: {progress.progress_percent:.0f}% to target. Slightly more aggressive, but stay disciplined."
        elif progress.status == "small_loss":
            return f"⚠️ Small loss: {progress.total_pnl_percent:.2f}%. Reduce risk, focus on high-confidence setups only."
        elif progress.status == "near_limit":
            return f"🚨 Near loss limit: {progress.total_pnl_percent:.2f}%. Consider stopping for the day."
        else:
            return f"🛑 Loss limit hit: {progress.total_pnl_percent:.2f}%. Stop trading for today."
    
    def record_trade(self, symbol: str, side: str, qty: float, entry_price: float, 
                     exit_price: float = None, pnl: float = None) -> None:
        """Record a trade for daily tracking"""
        today = datetime.now().date().isoformat()
        
        query = """
        INSERT INTO trades (timestamp, symbol, side, qty, entry_price, exit_price, pnl, date)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """
        
        self.db.execute(query, (
            datetime.now().isoformat(),
            symbol,
            side,
            qty,
            entry_price,
            exit_price,
            pnl,
            today
        ))
    
    def get_daily_summary(self) -> Dict:
        """Get summary of today's trading"""
        progress = self.get_current_progress()
        
        # Get trade count
        today = datetime.now().date().isoformat()
        try:
            query = "SELECT COUNT(*) as count FROM trades WHERE date(timestamp) = ?"
            result = self.db.fetch_one(query, (today,))
            trade_count = result['count'] if result else 0
        except:
            trade_count = 0
        
        return {
            "date": today,
            "starting_equity": progress.starting_equity,
            "current_equity": progress.current_equity,
            "total_pnl": progress.total_pnl,
            "total_pnl_percent": progress.total_pnl_percent,
            "realized_pnl": progress.realized_pnl,
            "unrealized_pnl": progress.unrealized_pnl,
            "progress_percent": progress.progress_percent,
            "status": progress.status,
            "trade_count": trade_count,
            "target_hit": progress.total_pnl_percent >= self.target_percent,
            "position_sizing_multiplier": progress.position_sizing_multiplier
        }
    
    def should_continue_trading(self) -> Tuple[bool, str]:
        """Check if trading should continue based on daily progress"""
        progress = self.get_current_progress()
        
        if progress.total_pnl_percent >= self.target_percent:
            return True, "Target hit, but can continue with reduced sizing"
        elif progress.total_pnl_percent <= -self.loss_limit_percent:
            return False, "Loss limit hit, stop trading for today"
        elif progress.total_pnl_percent <= -self.loss_limit_percent * 0.8:
            return False, "Near loss limit, stop trading for today"
        else:
            return True, "Continue trading with current rules"


def get_daily_progress() -> Dict:
    """Convenience function to get daily progress"""
    tracker = DailyTargetTracker()
    return tracker.get_current_progress().to_dict()


def get_position_sizing_advice() -> Dict:
    """Convenience function to get position sizing advice"""
    tracker = DailyTargetTracker()
    return tracker.get_position_sizing_advice()


def should_lock_profits() -> bool:
    """Convenience function to check if profits should be locked"""
    tracker = DailyTargetTracker()
    progress = tracker.get_current_progress()
    return progress.should_lock_profits


if __name__ == "__main__":
    # Test the tracker
    print("Testing Daily Target Tracker...")
    
    tracker = DailyTargetTracker()
    progress = tracker.get_current_progress()
    
    print(f"\n📊 Daily Progress ({progress.date})")
    print(f"   Starting Equity: ${progress.starting_equity:.2f}")
    print(f"   Current Equity: ${progress.current_equity:.2f}")
    print(f"   Total P/L: ${progress.total_pnl:.2f} ({progress.total_pnl_percent:+.2f}%)")
    print(f"   Progress: {progress.progress_percent:.1f}% of 5% target")
    print(f"   Status: {progress.status}")
    print(f"   Position Sizing: {progress.position_sizing_multiplier:.2f}x")
    print(f"   Lock Profits: {'Yes' if progress.should_lock_profits else 'No'}")
    
    advice = tracker.get_position_sizing_advice()
    print(f"\n💡 Advice: {advice['advice']}")
    
    can_trade, reason = tracker.should_continue_trading()
    print(f"\n🚦 Continue Trading: {'Yes' if can_trade else 'No'}")
    print(f"   Reason: {reason}")