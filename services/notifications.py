"""Notification services for Trading Monitor."""
import json
from typing import Optional
from datetime import datetime
import requests

from models.token import Token


class NotificationService:
    """
    Handles sending notifications via Telegram and Discord.
    """
    
    def __init__(self, bot_token: str = "", chat_id: str = "",
                 webhook_url: str = ""):
        """
        Initialize notification service.
        
        Args:
            bot_token: Telegram bot token
            chat_id: Telegram chat ID
            webhook_url: Discord webhook URL
        """
        self.telegram_token = bot_token
        self.telegram_chat_id = chat_id
        self.discord_webhook_url = webhook_url
        
        self.telegram_session = requests.Session()
        self.telegram_session.headers.update({
            "Content-Type": "application/json"
        })
    
    def _send_telegram(self, message: str) -> bool:
        """
        Send message via Telegram.
        
        Args:
            message: Message text to send
            
        Returns:
            True if successful
        """
        if not self.telegram_token or not self.telegram_chat_id:
            print("Telegram not configured, skipping notification")
            return False
        
        url = f"https://api.telegram.org/bot{self.telegram_token}/sendMessage"
        payload = {
            "chat_id": self.telegram_chat_id,
            "text": message,
            "parse_mode": "Markdown",
            "disable_web_page_preview": True
        }
        
        try:
            response = self.telegram_session.post(url, json=payload, timeout=10)
            response.raise_for_status()
            return True
        except requests.RequestException as e:
            print(f"Telegram send failed: {e}")
            return False
    
    def _send_discord(self, message: str) -> bool:
        """
        Send message via Discord webhook.
        
        Args:
            message: Message text to send
            
        Returns:
            True if successful
        """
        if not self.discord_webhook_url:
            print("Discord not configured, skipping notification")
            return False
        
        payload = {"content": message}
        
        try:
            response = self.telegram_session.post(
                self.discord_webhook_url,
                json=payload,
                timeout=10
            )
            response.raise_for_status()
            return True
        except requests.RequestException as e:
            print(f"Discord send failed: {e}")
            return False
    
    def notify_token(self, token: Token, channel: str = "both") -> dict:
        """
        Send token notification.
        
        Args:
            token: Token to notify about
            channel: 'telegram', 'discord', or 'both'
            
        Returns:
            Dict with send results per channel
        """
        message = token.to_notification_message()
        results = {"telegram": False, "discord": False}
        
        if channel in ("telegram", "both"):
            results["telegram"] = self._send_telegram(message)
        
        if channel in ("discord", "both"):
            results["discord"] = self._send_discord(message)
        
        return results
    
    def notify_trade(self, trade_data: dict, channel: str = "both") -> dict:
        """
        Send trade notification.
        
        Args:
            trade_data: Trade information dict
            channel: 'telegram', 'discord', or 'both'
            
        Returns:
            Dict with send results per channel
        """
        direction_emoji = "🟢" if trade_data["direction"] == "long" else "🔴"
        
        message = (
            f"{direction_emoji} **TRADE SIGNAL**\n\n"
            f"**Token:** {trade_data['symbol']}\n"
            f"**Direction:** {trade_data['direction'].upper()}\n"
            f"**Entry Price:** ${trade_data['entry_price']:,.6f}\n"
            f"**Exit Price:** ${trade_data['exit_price']:,.6f}\n"
            f"**P&L:** {trade_data['pnl_percentage']:+.2f}%\n"
            f"**Timestamp:** {trade_data['timestamp']}"
        )
        
        results = {"telegram": False, "discord": False}
        
        if channel in ("telegram", "both"):
            results["telegram"] = self._send_telegram(message)
        
        if channel in ("discord", "both"):
            results["discord"] = self._send_discord(message)
        
        return results
    
    def notify_summary(self, stats: dict, channel: str = "both") -> dict:
        """
        Send portfolio summary notification.
        
        Args:
            stats: Portfolio statistics dict
            channel: 'telegram', 'discord', or 'both'
            
        Returns:
            Dict with send results per channel
        """
        message = (
            f"📊 **PORTFOLIO SUMMARY**\n\n"
            f"**Total Trades:** {stats['total_trades']}\n"
            f"**Win Rate:** {stats['win_rate']:.1f}%\n"
            f"**Total P&L:** {stats['total_pnl']:+.2f}%\n"
            f"**Best Trade:** {stats['best_trade']:+.2f}%\n"
            f"**Worst Trade:** {stats['worst_trade']:+.2f}%\n"
            f"**Avg P&L:** {stats['avg_pnl']:+.2f}%"
        )
        
        results = {"telegram": False, "discord": False}
        
        if channel in ("telegram", "both"):
            results["telegram"] = self._send_telegram(message)
        
        if channel in ("discord", "both"):
            results["discord"] = self._send_discord(message)
        
        return results
    
    def test_telegram(self) -> bool:
        """
        Test Telegram configuration.
        
        Returns:
            True if test message sent successfully
        """
        return self._send_telegram("✅ Trading Monitor connection test successful!")
    
    def test_discord(self) -> bool:
        """
        Test Discord configuration.
        
        Returns:
            True if test message sent successfully
        """
        return self._send_discord("✅ Trading Monitor connection test successful!")
