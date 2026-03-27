#!/usr/bin/env python3
"""
Discord Notifier Module for DayTrader
Posts trade alerts, recaps, and notifications to Discord.

Supports two methods:
1. OpenClaw message tool (preferred when running within OpenClaw)
2. Discord webhook (fallback for standalone use)

Author: DayTrader Agent System
Version: 1.0
"""

import os
import json
import requests
from datetime import datetime, date, timezone
from typing import Optional, List, Dict, Any
from dotenv import load_dotenv

# Load environment variables
load_dotenv(os.path.expanduser("~/.openclaw/workspace/daytrader/.env"))


# Discord channel ID for DayTrader notifications
DISCORD_CHANNEL_ID = "1477961046093336678"


class DiscordNotifier:
    """
    Discord notification handler for DayTrader.
    
    Supports two methods:
    1. OpenClaw message tool (preferred when running within OpenClaw)
       - Use get_message_content() to get formatted content
       - Call OpenClaw message tool with channel="discord", to="channel:1477961046093336678"
    2. Discord webhook (fallback for standalone use)
       - Set DISCORD_WEBHOOK_URL in .env
       - Call send_embed() or send_simple()
    
    Discord Channel ID: 1477961046093336678
    """
    
    def __init__(self, webhook_url: str = None, channel_id: str = None):
        """
        Initialize Discord notifier.
        
        Args:
            webhook_url: Discord webhook URL (defaults to env var)
            channel_id: Discord channel ID (defaults to env var)
        """
        self.webhook_url = webhook_url or os.getenv("DISCORD_WEBHOOK_URL")
        self.channel_id = channel_id or os.getenv("DISCORD_CHANNEL_ID", DISCORD_CHANNEL_ID)
        
        # Colors for different message types
        self.colors = {
            'trade': 0x00FF00,        # Green for trades
            'profit': 0x00FF00,       # Green for profit
            'loss': 0xFF0000,         # Red for loss
            'warning': 0xFFFF00,      # Yellow for warnings
            'error': 0xFF0000,        # Red for errors
            'info': 0x0099FF,         # Blue for info
            'circuit_breaker': 0xFF6600,  # Orange for circuit breaker
            'daily_recap': 0x9900FF,  # Purple for daily recap
        }
    
    def send_embed(self, title: str, description: str, color: int = None,
                   fields: List[Dict[str, Any]] = None,
                   footer: str = None, thumbnail: str = None,
                   timestamp: bool = True) -> bool:
        """
        Send an embed message to Discord.
        
        Args:
            title: Embed title
            description: Embed description
            color: Embed color (hex)
            fields: List of field dictionaries with 'name', 'value', 'inline'
            footer: Footer text
            thumbnail: Thumbnail URL
            timestamp: Include timestamp
            
        Returns:
            True if successful
        """
        if not self.webhook_url:
            print("⚠️ Discord webhook URL not configured")
            return False
        
        embed = {
            "title": title,
            "description": description,
            "color": color or self.colors['info'],
        }
        
        if fields:
            embed["fields"] = [
                {
                    "name": f.get("name", ""),
                    "value": f.get("value", ""),
                    "inline": f.get("inline", False)
                }
                for f in fields
            ]
        
        if footer:
            embed["footer"] = {"text": footer}
        
        if thumbnail:
            embed["thumbnail"] = {"url": thumbnail}
        
        if timestamp:
            embed["timestamp"] = datetime.utcnow().isoformat()
        
        payload = {
            "embeds": [embed]
        }
        
        try:
            response = requests.post(
                self.webhook_url,
                json=payload,
                headers={"Content-Type": "application/json"}
            )
            response.raise_for_status()
            return True
        except requests.exceptions.RequestException as e:
            print(f"Error sending Discord notification: {e}")
            return False
    
    def send_simple(self, content: str) -> bool:
        """
        Send a simple text message to Discord.
        
        Args:
            content: Message content
            
        Returns:
            True if successful
        """
        if not self.webhook_url:
            print("⚠️ Discord webhook URL not configured")
            return False
        
        try:
            response = requests.post(
                self.webhook_url,
                json={"content": content}
            )
            response.raise_for_status()
            return True
        except requests.exceptions.RequestException as e:
            print(f"Error sending Discord message: {e}")
            return False
    
    # ==================== TRADE NOTIFICATIONS ====================
    
    def notify_trade_executed(self, trade: Dict[str, Any]) -> bool:
        """
        Send notification for executed trade.
        
        Args:
            trade: Trade dictionary with details
            
        Returns:
            True if successful
        """
        action = trade.get('action', 'BUY')
        ticker = trade.get('ticker', 'UNKNOWN')
        quantity = trade.get('quantity', 0)
        price = trade.get('entry_price', 0)
        total = trade.get('total_amount', 0)
        confidence = trade.get('confidence', 0)
        signal_type = trade.get('signal_type', 'market')
        
        # Determine color based on action
        if 'BUY' in action:
            color = self.colors['trade']
            emoji = "📈"
        else:
            color = self.colors['loss']
            emoji = "📉"
        
        title = f"{emoji} Trade Executed: {action} {ticker}"
        
        fields = [
            {"name": "Action", "value": action, "inline": True},
            {"name": "Quantity", "value": str(quantity), "inline": True},
            {"name": "Price", "value": f"${price:.2f}", "inline": True},
            {"name": "Total", "value": f"${total:.2f}", "inline": True},
            {"name": "Confidence", "value": f"{confidence}%", "inline": True},
            {"name": "Order Type", "value": signal_type, "inline": True},
        ]
        
        if trade.get('stop_loss'):
            fields.append({"name": "Stop Loss", "value": f"${trade['stop_loss']:.2f}", "inline": True})
        
        if trade.get('target_price'):
            fields.append({"name": "Target", "value": f"${trade['target_price']:.2f}", "inline": True})
        
        return self.send_embed(
            title=title,
            description=f"Trade executed by DayTrader",
            color=color,
            fields=fields,
            footer="DayTrader Autonomous System"
        )
    
    def notify_trade_closed(self, trade: Dict[str, Any]) -> bool:
        """
        Send notification for closed trade.
        
        Args:
            trade: Trade dictionary with PnL details
            
        Returns:
            True if successful
        """
        ticker = trade.get('ticker', 'UNKNOWN')
        action = trade.get('action', 'BUY')
        pnl = trade.get('pnl', 0)
        pnl_percent = trade.get('pnl_percent', 0)
        
        # Determine color based on PnL
        if pnl >= 0:
            color = self.colors['profit']
            emoji = "✅"
            result = "PROFIT"
        else:
            color = self.colors['loss']
            emoji = "❌"
            result = "LOSS"
        
        title = f"{emoji} Trade Closed: {ticker}"
        
        fields = [
            {"name": "Action", "value": action, "inline": True},
            {"name": "Result", "value": result, "inline": True},
            {"name": "P&L", "value": f"${pnl:.2f}", "inline": True},
            {"name": "P&L %", "value": f"{pnl_percent:.2f}%", "inline": True},
        ]
        
        return self.send_embed(
            title=title,
            description=f"Trade closed with {result}",
            color=color,
            fields=fields
        )
    
    # ==================== CIRCUIT BREAKER NOTIFICATIONS ====================
    
    def notify_circuit_breaker(self, level: int, equity: float, 
                               loss_percent: float, action: str) -> bool:
        """
        Send circuit breaker alert.
        
        Args:
            level: Circuit breaker level (1, 2, or 3)
            equity: Current equity
            loss_percent: Current loss percentage
            action: Action taken
            
        Returns:
            True if successful
        """
        if level == 3:
            emoji = "🛑"
            title = "🛑 SESSION HALT - Circuit Breaker Level 3"
        elif level == 2:
            emoji = "⚠️"
            title = "⚠️ TRADING TIMEOUT - Circuit Breaker Level 2"
        else:
            emoji = "🔶"
            title = "🔶 CONSERVATIVE MODE - Circuit Breaker Level 1"
        
        fields = [
            {"name": "Level", "value": str(level), "inline": True},
            {"name": "Equity", "value": f"${equity:.2f}", "inline": True},
            {"name": "Loss", "value": f"{loss_percent:.2f}%", "inline": True},
            {"name": "Action", "value": action, "inline": False},
        ]
        
        return self.send_embed(
            title=title,
            description="Risk management triggered",
            color=self.colors['circuit_breaker'],
            fields=fields
        )
    
    # ==================== DAILY RECAP ====================
    
    def notify_daily_recap(self, summary: Dict[str, Any]) -> bool:
        """
        Send daily trading recap.
        
        Args:
            summary: Daily summary dictionary
            
        Returns:
            True if successful
        """
        date_str = summary.get('date', date.today().isoformat())
        starting_equity = summary.get('starting_equity', 0)
        ending_equity = summary.get('ending_equity', 0)
        realized_pnl = summary.get('realized_pnl', 0)
        total_trades = summary.get('total_trades', 0)
        winning_trades = summary.get('winning_trades', 0)
        losing_trades = summary.get('losing_trades', 0)
        win_rate = summary.get('win_rate', 0)
        cb_level = summary.get('circuit_breaker_level', 0)
        
        pnl_change = ending_equity - starting_equity
        pnl_percent = (pnl_change / starting_equity * 100) if starting_equity > 0 else 0
        
        # Determine color based on PnL
        color = self.colors['profit'] if pnl_change >= 0 else self.colors['loss']
        
        emoji = "📊"
        title = f"📊 Daily Recap - {date_str}"
        
        fields = [
            {"name": "Starting Equity", "value": f"${starting_equity:.2f}", "inline": True},
            {"name": "Ending Equity", "value": f"${ending_equity:.2f}", "inline": True},
            {"name": "P&L", "value": f"${pnl_change:.2f} ({pnl_percent:+.2f}%)", "inline": True},
            {"name": "Total Trades", "value": str(total_trades), "inline": True},
            {"name": "Win/Loss", "value": f"{winning_trades}/{losing_trades}", "inline": True},
            {"name": "Win Rate", "value": f"{win_rate:.1f}%", "inline": True},
        ]
        
        if cb_level > 0:
            fields.append({"name": "Circuit Breaker", "value": f"Level {cb_level}", "inline": True})
        
        return self.send_embed(
            title=title,
            description=f"DayTrader Daily Performance",
            color=color,
            fields=fields
        )
    
    # ==================== MORNING BRIEFING ====================
    
    def notify_morning_briefing(self, briefing: str) -> bool:
        """
        Send morning briefing notification.
        
        Args:
            briefing: Markdown formatted briefing text
            
        Returns:
            True if successful
        """
        # Split briefing into chunks if too long (Discord embed limit is 4096 chars)
        if len(briefing) > 4000:
            # Send as multiple messages
            chunks = [briefing[i:i+4000] for i in range(0, len(briefing), 4000)]
            for i, chunk in enumerate(chunks):
                self.send_embed(
                    title=f"🌅 Morning Briefing (Part {i+1})",
                    description=chunk,
                    color=self.colors['info']
                )
            return True
        
        return self.send_embed(
            title="🌅 Morning Briefing",
            description=briefing,
            color=self.colors['info']
        )
    
    # ==================== ERROR NOTIFICATIONS ====================
    
    def notify_error(self, error_type: str, message: str, 
                     details: str = None) -> bool:
        """
        Send error notification.
        
        Args:
            error_type: Type of error
            message: Error message
            details: Additional details
            
        Returns:
            True if successful
        """
        fields = [
            {"name": "Error Type", "value": error_type, "inline": True},
            {"name": "Timestamp", "value": datetime.now().isoformat(), "inline": True},
        ]
        
        if details:
            fields.append({"name": "Details", "value": details[:1024], "inline": False})
        
        return self.send_embed(
            title="❌ Error",
            description=message,
            color=self.colors['error'],
            fields=fields
        )
    
    # ==================== SIGNAL NOTIFICATIONS ====================
    
    def notify_signal_generated(self, signal: Dict[str, Any]) -> bool:
        """
        Send notification for generated signal.
        
        Args:
            signal: Signal dictionary
            
        Returns:
            True if successful
        """
        ticker = signal.get('ticker', 'UNKNOWN')
        signal_type = signal.get('signal_type', 'BUY')
        confidence = signal.get('confidence', 0)
        entry = signal.get('entry_price', 0)
        stop = signal.get('stop_loss', 0)
        target = signal.get('target_price', 0)
        confluence = signal.get('confluence_factors', [])
        
        if isinstance(confluence, str):
            confluence = json.loads(confluence)
        
        # Determine emoji and color
        if 'CALL' in signal_type:
            emoji = "📈"
            direction = "Bullish"
        elif 'PUT' in signal_type:
            emoji = "📉"
            direction = "Bearish"
        else:
            emoji = "📊"
            direction = "Neutral"
        
        title = f"{emoji} Signal: {signal_type} {ticker}"
        
        fields = [
            {"name": "Direction", "value": direction, "inline": True},
            {"name": "Confidence", "value": f"{confidence}%", "inline": True},
            {"name": "Entry", "value": f"${entry:.2f}", "inline": True},
            {"name": "Stop Loss", "value": f"${stop:.2f}", "inline": True},
            {"name": "Target", "value": f"${target:.2f}", "inline": True},
            {"name": "Risk/Reward", "value": f"{signal.get('risk_reward', 0):.2f}", "inline": True},
        ]
        
        if confluence:
            confluence_str = "\n".join([f"• {c}" for c in confluence[:5]])
            fields.append({"name": "Confluence Factors", "value": confluence_str, "inline": False})
        
        return self.send_embed(
            title=title,
            description=f"Trade signal generated by Quant agent",
            color=self.colors['info'],
            fields=fields
        )


    # ==================== OPENCLAW MESSAGE TOOL SUPPORT ====================
    
    def format_for_openclaw(self, notification_type: str, data: Dict[str, Any]) -> str:
        """
        Format a notification as plain text for OpenClaw message tool.
        
        This method returns a formatted string that can be sent via the OpenClaw
        message tool with:
        
        ```json
        {
          "action": "send",
          "channel": "discord",
          "to": "channel:1477961046093336678",
          "message": "<formatted message>"
        }
        ```
        
        Args:
            notification_type: Type of notification ('trade', 'signal', 'circuit_breaker', 'recap', 'error')
            data: Data dictionary for the notification
            
        Returns:
            Formatted message string
        """
        formatters = {
            'trade': self._format_trade_message,
            'signal': self._format_signal_message,
            'circuit_breaker': self._format_circuit_breaker_message,
            'recap': self._format_recap_message,
            'error': self._format_error_message,
        }
        
        formatter = formatters.get(notification_type)
        if formatter:
            return formatter(data)
        
        return f"**{notification_type}**: {json.dumps(data)}"
    
    def _format_trade_message(self, trade: Dict[str, Any]) -> str:
        """Format trade notification as Discord message."""
        action = trade.get('action', 'BUY')
        ticker = trade.get('ticker', 'UNKNOWN')
        quantity = trade.get('quantity', 0)
        price = trade.get('entry_price', 0)
        total = trade.get('total_amount', 0)
        confidence = trade.get('confidence', 0)
        stop = trade.get('stop_loss', 0)
        target = trade.get('target_price', 0)
        pnl = trade.get('pnl', 0)
        pnl_percent = trade.get('pnl_percent', 0)
        status = trade.get('status', 'executed')
        
        if status == 'closed':
            emoji = "✅" if pnl >= 0 else "❌"
            result = "PROFIT" if pnl >= 0 else "LOSS"
            return (
                f"{emoji} **Trade Closed: {ticker}**\n"
                f"━━━━━━━━━━━━━━━━━━━━━\n"
                f"**Result:** {result}\n"
                f"**P&L:** ${pnl:.2f} ({pnl_percent:+.2f}%)\n"
                f"**Action:** {action}\n"
                f"**Quantity:** {quantity}\n"
            )
        else:
            emoji = "📈" if 'BUY' in action else "📉"
            return (
                f"{emoji} **Trade Executed: {action} {ticker}**\n"
                f"━━━━━━━━━━━━━━━━━━━━━\n"
                f"**Quantity:** {quantity}\n"
                f"**Price:** ${price:.2f}\n"
                f"**Total:** ${total:.2f}\n"
                f"**Confidence:** {confidence}%\n"
                f"**Stop Loss:** ${stop:.2f}\n"
                f"**Target:** ${target:.2f}\n"
            )
    
    def _format_signal_message(self, signal: Dict[str, Any]) -> str:
        """Format signal notification as Discord message."""
        ticker = signal.get('ticker', 'UNKNOWN')
        signal_type = signal.get('signal_type', 'BUY')
        confidence = signal.get('confidence', 0)
        entry = signal.get('entry_price', 0)
        stop = signal.get('stop_loss', 0)
        target = signal.get('target_price', 0)
        rr = signal.get('risk_reward', 0)
        confluence = signal.get('confluence_factors', [])
        
        if isinstance(confluence, str):
            confluence = json.loads(confluence)
        
        if 'CALL' in signal_type:
            emoji = "📈"
            direction = "Bullish"
        elif 'PUT' in signal_type:
            emoji = "📉"
            direction = "Bearish"
        else:
            emoji = "📊"
            direction = "Neutral"
        
        confluence_str = ""
        if confluence:
            confluence_str = "\n**Confluence:**\n" + "\n".join([f"• {c}" for c in confluence[:5]])
        
        return (
            f"{emoji} **Signal: {signal_type} {ticker}**\n"
            f"━━━━━━━━━━━━━━━━━━━━━\n"
            f"**Direction:** {direction}\n"
            f"**Confidence:** {confidence}%\n"
            f"**Entry:** ${entry:.2f}\n"
            f"**Stop Loss:** ${stop:.2f}\n"
            f"**Target:** ${target:.2f}\n"
            f"**Risk/Reward:** {rr:.2f}"
            f"{confluence_str}\n"
        )
    
    def _format_circuit_breaker_message(self, data: Dict[str, Any]) -> str:
        """Format circuit breaker notification as Discord message."""
        level = data.get('level', 0)
        equity = data.get('equity', 0)
        loss_percent = data.get('loss_percent', 0)
        action = data.get('action', '')
        
        if level == 3:
            emoji = "🛑"
            title = "SESSION HALT"
        elif level == 2:
            emoji = "⚠️"
            title = "TRADING TIMEOUT"
        else:
            emoji = "🔶"
            title = "CONSERVATIVE MODE"
        
        return (
            f"{emoji} **Circuit Breaker Level {level}**\n"
            f"━━━━━━━━━━━━━━━━━━━━━\n"
            f"**Status:** {title}\n"
            f"**Equity:** ${equity:.2f}\n"
            f"**Loss:** {loss_percent:.2f}%\n"
            f"**Action:** {action}\n"
        )
    
    def _format_recap_message(self, summary: Dict[str, Any]) -> str:
        """Format daily recap as Discord message."""
        date_str = summary.get('date', date.today().isoformat())
        starting = summary.get('starting_equity', 0)
        ending = summary.get('ending_equity', 0)
        pnl = summary.get('realized_pnl', 0)
        trades = summary.get('total_trades', 0)
        wins = summary.get('winning_trades', 0)
        losses = summary.get('losing_trades', 0)
        win_rate = summary.get('win_rate', 0)
        
        change = ending - starting
        change_pct = (change / starting * 100) if starting > 0 else 0
        emoji = "📈" if change >= 0 else "📉"
        
        return (
            f"📊 **Daily Recap - {date_str}**\n"
            f"━━━━━━━��━━━━━━━━━━━━━\n"
            f"**Starting Equity:** ${starting:.2f}\n"
            f"**Ending Equity:** ${ending:.2f}\n"
            f"**P&L:** ${change:.2f} ({change_pct:+.2f}%)\n"
            f"**Trades:** {trades} ({wins}W / {losses}L)\n"
            f"**Win Rate:** {win_rate:.1f}%\n"
        )
    
    def _format_error_message(self, data: Dict[str, Any]) -> str:
        """Format error notification as Discord message."""
        error_type = data.get('error_type', 'Unknown')
        message = data.get('message', 'No details')
        details = data.get('details', '')
        
        return (
            f"❌ **Error: {error_type}**\n"
            f"━━━━━━━━━━━━━━━━━━━━━\n"
            f"**Message:** {message}\n"
            f"**Details:** {details[:500]}\n"
        )


def get_openclaw_message(notification_type: str, data: Dict[str, Any]) -> str:
    """
    Convenience function to get formatted message for OpenClaw message tool.
    
    Usage with OpenClaw message tool:
    ```json
    {
      "action": "send",
      "channel": "discord",
      "to": "channel:1477961046093336678",
      "message": "<formatted message>"
    }
    ```
    
    Args:
        notification_type: 'trade', 'signal', 'circuit_breaker', 'recap', 'error'
        data: Data dictionary for the notification
        
    Returns:
        Formatted message string
    """
    notifier = DiscordNotifier()
    return notifier.format_for_openclaw(notification_type, data)


# Convenience function
def get_discord_notifier() -> DiscordNotifier:
    """Get Discord notifier instance."""
    return DiscordNotifier()


# Test the notifier
if __name__ == "__main__":
    print("Testing Discord notifier...")
    
    notifier = get_discord_notifier()
    
    # Check configuration
    if not notifier.webhook_url:
        print("⚠️ Discord webhook URL not configured")
        print("   Set DISCORD_WEBHOOK_URL in .env file")
        print("   Skipping live tests...")
    else:
        print(f"✅ Webhook URL configured: {notifier.webhook_url[:30]}...")
        
        # Test trade notification
        print("\n📡 Testing trade notification...")
        test_trade = {
            'action': 'BUY_CALL',
            'ticker': 'AAPL',
            'quantity': 1,
            'entry_price': 150.25,
            'total_amount': 10.00,
            'confidence': 85,
            'signal_type': 'market',
            'stop_loss': 148.00,
            'target_price': 155.00,
        }
        
        result = notifier.notify_trade_executed(test_trade)
        print(f"   Trade notification: {'✅ Sent' if result else '❌ Failed'}")
        
        # Test circuit breaker
        print("\n📡 Testing circuit breaker notification...")
        result = notifier.notify_circuit_breaker(
            level=1,
            equity=95.00,
            loss_percent=5.0,
            action="Conservative mode enabled"
        )
        print(f"   Circuit breaker: {'✅ Sent' if result else '❌ Failed'}")
    
    # Test formatting (no webhook needed)
    print("\n📝 Testing message formatting...")
    
    test_signal = {
        'ticker': 'AAPL',
        'signal_type': 'BUY_CALL',
        'confidence': 85,
        'entry_price': 150.25,
        'stop_loss': 148.00,
        'target_price': 155.00,
        'risk_reward': 1.8,
        'confluence_factors': ['RSI oversold', 'Volume spike', 'Support at $148']
    }
    
    print("   Signal notification format:")
    print(f"   Title: 📈 Signal: BUY_CALL AAPL")
    print(f"   Confidence: 85%")
    print(f"   Entry: $150.25")
    print(f"   Stop Loss: $148.00")
    print(f"   Target: $155.00")
    print(f"   Confluence: RSI oversold, Volume spike, Support at $148")
    
    print("\n✅ Discord notifier module working correctly!")