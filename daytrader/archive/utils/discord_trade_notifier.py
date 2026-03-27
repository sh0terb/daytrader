"""
Discord Trade Notifier Module
Task: EXC-006 - Send trade notifications to Discord

Handles:
- Trade execution notifications
- Position updates
- P&L alerts
- Circuit breaker alerts
- Daily recaps
"""

import os
import sys
import json
from datetime import datetime, timedelta
from typing import Dict, List, Optional
from dataclasses import dataclass, field
from enum import Enum

# Local imports
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from utils.db import DatabaseManager
from utils.discord_notifier import DiscordNotifier


class NotificationType(Enum):
    """Types of notifications"""
    TRADE_OPENED = "trade_opened"
    TRADE_CLOSED = "trade_closed"
    TRADE_MODIFIED = "trade_modified"
    POSITION_UPDATE = "position_update"
    PNL_ALERT = "pnl_alert"
    CIRCUIT_BREAKER = "circuit_breaker"
    DAILY_RECAP = "daily_recap"
    RISK_WARNING = "risk_warning"
    SYSTEM_ALERT = "system_alert"


class NotificationPriority(Enum):
    """Notification priority levels"""
    LOW = "low"
    NORMAL = "normal"
    HIGH = "high"
    CRITICAL = "critical"


@dataclass
class TradeNotification:
    """A trade notification"""
    notification_type: NotificationType
    title: str
    message: str
    priority: NotificationPriority = NotificationPriority.NORMAL
    symbol: Optional[str] = None
    side: Optional[str] = None
    qty: Optional[int] = None
    price: Optional[float] = None
    pnl: Optional[float] = None
    timestamp: datetime = field(default_factory=datetime.now)
    details: Dict = field(default_factory=dict)
    
    def to_embed(self) -> Dict:
        """Convert to Discord embed format"""
        # Determine color based on priority and type
        colors = {
            NotificationPriority.LOW: 0x808080,  # Gray
            NotificationPriority.NORMAL: 0x3498db,  # Blue
            NotificationPriority.HIGH: 0xf39c12,  # Orange
            NotificationPriority.CRITICAL: 0xe74c3c,  # Red
        }
        
        # Override color for specific types
        if self.notification_type == NotificationType.TRADE_OPENED:
            if self.side == "buy":
                colors[NotificationPriority.NORMAL] = 0x2ecc71  # Green
            else:
                colors[NotificationPriority.NORMAL] = 0xe74c3c  # Red
        elif self.notification_type == NotificationType.TRADE_CLOSED:
            if self.pnl and self.pnl > 0:
                colors[NotificationPriority.NORMAL] = 0x2ecc71  # Green
            else:
                colors[NotificationPriority.NORMAL] = 0xe74c3c  # Red
        
        color = colors.get(self.priority, 0x3498db)
        
        # Build embed
        embed = {
            "title": self.title,
            "description": self.message,
            "color": color,
            "timestamp": self.timestamp.isoformat(),
            "fields": []
        }
        
        # Add fields
        if self.symbol:
            embed["fields"].append({
                "name": "Symbol",
                "value": self.symbol,
                "inline": True
            })
        
        if self.side:
            embed["fields"].append({
                "name": "Side",
                "value": self.side.upper(),
                "inline": True
            })
        
        if self.qty:
            embed["fields"].append({
                "name": "Quantity",
                "value": str(self.qty),
                "inline": True
            })
        
        if self.price:
            embed["fields"].append({
                "name": "Price",
                "value": f"${self.price:.2f}",
                "inline": True
            })
        
        if self.pnl is not None:
            pnl_str = f"${self.pnl:.2f}" if self.pnl >= 0 else f"-${abs(self.pnl):.2f}"
            embed["fields"].append({
                "name": "P&L",
                "value": pnl_str,
                "inline": True
            })
        
        # Add details
        for key, value in self.details.items():
            embed["fields"].append({
                "name": key.replace("_", " ").title(),
                "value": str(value),
                "inline": False
            })
        
        return embed


class TradeNotifier:
    """Sends trade notifications to Discord"""
    
    # Channel configurations
    DEFAULT_CHANNELS = {
        NotificationType.TRADE_OPENED: "daytrader-trades",
        NotificationType.TRADE_CLOSED: "daytrader-trades",
        NotificationType.TRADE_MODIFIED: "daytrader-trades",
        NotificationType.POSITION_UPDATE: "daytrader-positions",
        NotificationType.PNL_ALERT: "daytrader-alerts",
        NotificationType.CIRCUIT_BREAKER: "daytrader-alerts",
        NotificationType.DAILY_RECAP: "daytrader-reports",
        NotificationType.RISK_WARNING: "daytrader-alerts",
        NotificationType.SYSTEM_ALERT: "daytrader-status"
    }
    
    def __init__(self, db_path: str = None, discord_webhook: str = None):
        """Initialize trade notifier"""
        self.db = DatabaseManager(db_path) if db_path else DatabaseManager()
        self.discord = DiscordNotifier(webhook_url=discord_webhook)
        self.channels = self.DEFAULT_CHANNELS.copy()
        self._notification_history: List[TradeNotification] = []
    
    def set_channel(self, notification_type: NotificationType, channel: str) -> None:
        """Set channel for a notification type"""
        self.channels[notification_type] = channel
    
    def notify_trade_opened(self, symbol: str, side: str, qty: int,
                           price: float, order_id: str = None,
                           strategy: str = None) -> bool:
        """
        Send notification for opened trade.
        
        Args:
            symbol: Stock symbol
            side: "buy" or "sell"
            qty: Number of shares
            price: Execution price
            order_id: Order ID
            strategy: Strategy name
            
        Returns:
            Success status
        """
        notification = TradeNotification(
            notification_type=NotificationType.TRADE_OPENED,
            title=f"📈 Trade Opened: {symbol}",
            message=f"{'🟢' if side == 'buy' else '🔴'} **{side.upper()}** order executed",
            symbol=symbol,
            side=side,
            qty=qty,
            price=price,
            details={
                "Order ID": order_id,
                "Strategy": strategy,
                "Value": f"${qty * price:.2f}"
            }
        )
        
        return self._send_notification(notification)
    
    def notify_trade_closed(self, symbol: str, side: str, qty: int,
                           entry_price: float, exit_price: float,
                           pnl: float, pnl_percent: float,
                           hold_time: str = None,
                           strategy: str = None) -> bool:
        """
        Send notification for closed trade.
        
        Args:
            symbol: Stock symbol
            side: "buy" or "sell"
            qty: Number of shares
            entry_price: Entry price
            exit_price: Exit price
            pnl: Profit/loss amount
            pnl_percent: P&L percentage
            hold_time: Time position was held
            strategy: Strategy name
            
        Returns:
            Success status
        """
        emoji = "🟢" if pnl >= 0 else "🔴"
        
        notification = TradeNotification(
            notification_type=NotificationType.TRADE_CLOSED,
            title=f"{emoji} Trade Closed: {symbol}",
            message=f"{'✅ Profit' if pnl >= 0 else '❌ Loss'}: ${abs(pnl):.2f} ({pnl_percent:+.2f}%)",
            symbol=symbol,
            side="sell" if side == "buy" else "buy",  # Closing is opposite
            qty=qty,
            price=exit_price,
            pnl=pnl,
            priority=NotificationPriority.HIGH if abs(pnl_percent) > 5 else NotificationPriority.NORMAL,
            details={
                "Entry Price": f"${entry_price:.2f}",
                "Exit Price": f"${exit_price:.2f}",
                "Hold Time": hold_time,
                "Strategy": strategy
            }
        )
        
        return self._send_notification(notification)
    
    def notify_position_update(self, symbol: str, qty: int,
                               avg_price: float, current_price: float,
                               unrealized_pnl: float,
                               unrealized_pnl_percent: float) -> bool:
        """
        Send position update notification.
        
        Args:
            symbol: Stock symbol
            qty: Number of shares
            avg_price: Average entry price
            current_price: Current price
            unrealized_pnl: Unrealized P&L
            unrealized_pnl_percent: Unrealized P&L percentage
            
        Returns:
            Success status
        """
        emoji = "🟢" if unrealized_pnl >= 0 else "🔴"
        
        notification = TradeNotification(
            notification_type=NotificationType.POSITION_UPDATE,
            title=f"📊 Position Update: {symbol}",
            message=f"{emoji} Unrealized: ${abs(unrealized_pnl):.2f} ({unrealized_pnl_percent:+.2f}%)",
            symbol=symbol,
            qty=qty,
            price=current_price,
            pnl=unrealized_pnl,
            details={
                "Avg Price": f"${avg_price:.2f}",
                "Current Price": f"${current_price:.2f}",
                "Market Value": f"${qty * current_price:.2f}"
            }
        )
        
        return self._send_notification(notification)
    
    def notify_pnl_alert(self, daily_pnl: float, daily_pnl_percent: float,
                        threshold: float, account_value: float) -> bool:
        """
        Send P&L alert notification.
        
        Args:
            daily_pnl: Daily P&L amount
            daily_pnl_percent: Daily P&L percentage
            threshold: Alert threshold
            account_value: Account value
            
        Returns:
            Success status
        """
        is_warning = abs(daily_pnl_percent) >= threshold
        emoji = "⚠️" if is_warning else "📊"
        
        notification = TradeNotification(
            notification_type=NotificationType.PNL_ALERT,
            title=f"{emoji} P&L Alert",
            message=f"Daily P&L: ${daily_pnl:.2f} ({daily_pnl_percent:+.2f}%)",
            pnl=daily_pnl,
            priority=NotificationPriority.HIGH if is_warning else NotificationPriority.NORMAL,
            details={
                "Account Value": f"${account_value:.2f}",
                "Threshold": f"{threshold}%",
                "Status": "⚠️ WARNING" if is_warning else "✅ Normal"
            }
        )
        
        return self._send_notification(notification)
    
    def notify_circuit_breaker(self, breaker_type: str, current_value: float,
                               threshold: float, action: str) -> bool:
        """
        Send circuit breaker notification.
        
        Args:
            breaker_type: Type of circuit breaker
            current_value: Current value
            threshold: Threshold value
            action: Action taken
            
        Returns:
            Success status
        """
        notification = TradeNotification(
            notification_type=NotificationType.CIRCUIT_BREAKER,
            title=f"🚨 Circuit Breaker Tripped: {breaker_type}",
            message=f"Trading halted due to {breaker_type}",
            priority=NotificationPriority.CRITICAL,
            details={
                "Current Value": f"{current_value:.2f}",
                "Threshold": f"{threshold:.2f}",
                "Action": action
            }
        )
        
        return self._send_notification(notification)
    
    def notify_daily_recap(self, trades: int, winners: int, losers: int,
                          pnl: float, pnl_percent: float,
                          best_trade: Dict, worst_trade: Dict,
                          account_value: float) -> bool:
        """
        Send daily recap notification.
        
        Args:
            trades: Number of trades
            winners: Number of winning trades
            losers: Number of losing trades
            pnl: Total P&L
            pnl_percent: P&L percentage
            best_trade: Best trade details
            worst_trade: Worst trade details
            account_value: Account value
            
        Returns:
            Success status
        """
        win_rate = (winners / trades * 100) if trades > 0 else 0
        emoji = "🟢" if pnl >= 0 else "🔴"
        
        notification = TradeNotification(
            notification_type=NotificationType.DAILY_RECAP,
            title=f"📋 Daily Trading Recap",
            message=f"{emoji} Daily P&L: ${pnl:.2f} ({pnl_percent:+.2f}%)",
            pnl=pnl,
            priority=NotificationPriority.NORMAL,
            details={
                "Total Trades": trades,
                "Winners / Losers": f"{winners} / {losers}",
                "Win Rate": f"{win_rate:.1f}%",
                "Best Trade": f"{best_trade.get('symbol', 'N/A')}: ${best_trade.get('pnl', 0):.2f}",
                "Worst Trade": f"{worst_trade.get('symbol', 'N/A')}: ${worst_trade.get('pnl', 0):.2f}",
                "Account Value": f"${account_value:.2f}"
            }
        )
        
        return self._send_notification(notification)
    
    def notify_risk_warning(self, warning_type: str, message: str,
                           details: Dict = None) -> bool:
        """
        Send risk warning notification.
        
        Args:
            warning_type: Type of risk warning
            message: Warning message
            details: Additional details
            
        Returns:
            Success status
        """
        notification = TradeNotification(
            notification_type=NotificationType.RISK_WARNING,
            title=f"⚠️ Risk Warning: {warning_type}",
            message=message,
            priority=NotificationPriority.HIGH,
            details=details or {}
        )
        
        return self._send_notification(notification)
    
    def notify_system_alert(self, alert_type: str, message: str,
                           details: Dict = None) -> bool:
        """
        Send system alert notification.
        
        Args:
            alert_type: Type of alert
            message: Alert message
            details: Additional details
            
        Returns:
            Success status
        """
        notification = TradeNotification(
            notification_type=NotificationType.SYSTEM_ALERT,
            title=f"🔔 System Alert: {alert_type}",
            message=message,
            priority=NotificationPriority.NORMAL,
            details=details or {}
        )
        
        return self._send_notification(notification)
    
    def _send_notification(self, notification: TradeNotification) -> bool:
        """Send notification to Discord"""
        try:
            # Get channel for this notification type
            channel = self.channels.get(notification.notification_type, "daytrader-alerts")
            
            # Create embed
            embed = notification.to_embed()
            
            # Send to Discord
            result = self.discord.send_embed(
                embeds=[embed],
                channel=channel
            )
            
            # Save to history
            self._notification_history.append(notification)
            
            # Save to database
            self._save_notification(notification)
            
            return result
            
        except Exception as e:
            print(f"Error sending notification: {e}")
            return False
    
    def _save_notification(self, notification: TradeNotification) -> None:
        """Save notification to database"""
        query = """
        INSERT INTO notifications (type, title, message, priority, symbol, details, timestamp)
        VALUES (?, ?, ?, ?, ?, ?, ?)
        """
        
        try:
            self.db.execute(query, (
                notification.notification_type.value,
                notification.title,
                notification.message,
                notification.priority.value,
                notification.symbol,
                json.dumps(notification.details),
                notification.timestamp
            ))
        except Exception as e:
            print(f"Error saving notification: {e}")
    
    def get_recent_notifications(self, hours: int = 24, 
                                 notification_type: NotificationType = None) -> List[Dict]:
        """Get recent notifications"""
        query = """
        SELECT * FROM notifications
        WHERE timestamp >= datetime('now', ?)
        """
        params = [f'-{hours} hours']
        
        if notification_type:
            query += " AND type = ?"
            params.append(notification_type.value)
        
        query += " ORDER BY timestamp DESC"
        
        rows = self.db.fetch_all(query, tuple(params))
        return [dict(row) for row in rows]


# Convenience functions for OpenClaw integration
def send_trade_notification(notification_type: str, **kwargs) -> Dict:
    """
    Send a trade notification to Discord.
    
    Args:
        notification_type: Type of notification
        **kwargs: Notification-specific arguments
        
    Returns:
        Dict with success status
    """
    notifier = TradeNotifier()
    
    try:
        ntype = NotificationType(notification_type)
    except ValueError:
        return {"success": False, "error": f"Invalid notification type: {notification_type}"}
    
    if ntype == NotificationType.TRADE_OPENED:
        success = notifier.notify_trade_opened(**kwargs)
    elif ntype == NotificationType.TRADE_CLOSED:
        success = notifier.notify_trade_closed(**kwargs)
    elif ntype == NotificationType.POSITION_UPDATE:
        success = notifier.notify_position_update(**kwargs)
    elif ntype == NotificationType.PNL_ALERT:
        success = notifier.notify_pnl_alert(**kwargs)
    elif ntype == NotificationType.CIRCUIT_BREAKER:
        success = notifier.notify_circuit_breaker(**kwargs)
    elif ntype == NotificationType.DAILY_RECAP:
        success = notifier.notify_daily_recap(**kwargs)
    elif ntype == NotificationType.RISK_WARNING:
        success = notifier.notify_risk_warning(**kwargs)
    elif ntype == NotificationType.SYSTEM_ALERT:
        success = notifier.notify_system_alert(**kwargs)
    else:
        return {"success": False, "error": f"Unsupported notification type: {notification_type}"}
    
    return {"success": success}


if __name__ == "__main__":
    # Test the trade notifier
    print("Testing Trade Notifier...")
    
    notifier = TradeNotifier()
    
    # Test trade opened notification
    print("\nSending trade opened notification...")
    result = notifier.notify_trade_opened(
        symbol="AAPL",
        side="buy",
        qty=100,
        price=150.25,
        order_id="order_12345",
        strategy="momentum"
    )
    print(f"Result: {result}")
    
    # Test trade closed notification
    print("\nSending trade closed notification...")
    result = notifier.notify_trade_closed(
        symbol="AAPL",
        side="buy",
        qty=100,
        entry_price=150.00,
        exit_price=155.00,
        pnl=500.00,
        pnl_percent=3.33,
        hold_time="2h 30m",
        strategy="momentum"
    )
    print(f"Result: {result}")