#!/usr/bin/env python3
"""
Trading Monitor - Main Entry Point

Monitors Solana tokens on GeckoTerminal, screens for quality opportunities,
sends notifications, and tracks virtual portfolio performance.

Usage:
    python trading_monitor.py [options]

Options:
    --interval SECONDS    Seconds between screening runs (default: 300)
    --notify CHANNEL      Notification channel: telegram, discord, both (default: both)
    --dry-run            Run without sending notifications
    --verbose            Enable verbose logging
    --config FILE        Path to .env config file
    --help               Show this help message

Examples:
    python trading_monitor.py --interval 600 --notify telegram
    python trading_monitor.py --dry-run --verbose
    python trading_monitor.py --config .env.production
"""

import argparse
import sys
import time
import signal
from typing import Optional

from config import load_config, validate_config
from models.token import Token
from services.geckoterminal import GeckoTerminalClient
from services.notifications import NotificationService
from services.portfolio import PortfolioService
from utils.helpers import setup_logging


class TradingMonitor:
    """
    Main trading monitor application.
    
    Orchestrates token screening, notifications, and portfolio tracking.
    """
    
    def __init__(self, config_path: Optional[str] = None,
                 dry_run: bool = False, verbose: bool = False):
        """
        Initialize trading monitor.
        
        Args:
            config_path: Optional path to config file
            dry_run: If True, don't send notifications
            verbose: Enable verbose logging
        """
        self.logger = setup_logging(verbose)
        self.dry_run = dry_run
        self.is_running = False
        
        # Load configuration
        self.config = load_config(config_path)
        is_valid, errors = validate_config(self.config)
        
        if not is_valid:
            for error in errors:
                self.logger.error(f"Config error: {error}")
            sys.exit(1)
        
        self.logger.info("Configuration loaded successfully")
        
        # Initialize services
        self.gecko_client = GeckoTerminalClient(
            api_url=self.config.api_url,
            network=self.config.network
        )
        
        self.notify_service = NotificationService(
            bot_token=self.config.telegram.bot_token,
            chat_id=self.config.telegram.chat_id,
            webhook_url=self.config.discord.webhook_url
        )
        
        self.portfolio = PortfolioService(
            data_dir="data",
            initial_balance=10000.0
        )
        
        # Track found tokens to avoid duplicates
        self.found_tokens: set[str] = set()
    
    def run(self) -> None:
        """Main application loop."""
        self.is_running = True
        
        # Setup signal handlers for graceful shutdown
        signal.signal(signal.SIGINT, self._signal_handler)
        signal.signal(signal.SIGTERM, self._signal_handler)
        
        self.logger.info("Starting Trading Monitor")
        self.logger.info(f"Network: {self.config.network}")
        self.logger.info(f"Screening interval: {self.config.screening_interval_seconds}s")
        self.logger.info(f"Dry run: {self.dry_run}")
        
        # Initial health check
        if not self.gecko_client.health_check():
            self.logger.warning("GeckoTerminal API health check failed")
        
        # Main loop
        while self.is_running:
            try:
                self._screening_cycle()
            except Exception as e:
                self.logger.error(f"Screening cycle error: {e}")
            
            # Wait for next interval
            for _ in range(self.config.screening_interval_seconds):
                if not self.is_running:
                    break
                time.sleep(1)
        
        self.logger.info("Trading Monitor stopped")
    
    def _signal_handler(self, signum, frame):
        """Handle shutdown signals."""
        self.logger.info("Received shutdown signal")
        self.is_running = False
    
    def _screening_cycle(self) -> None:
        """Execute one token screening cycle."""
        self.logger.info("Starting token screening...")
        
        # Screen tokens
        tokens = self.gecko_client.screen_tokens(
            min_liquidity=self.config.screening.min_liquidity_usd,
            min_volume=self.config.screening.min_volume_usd_24h,
            min_ratio=self.config.screening.min_buy_sell_ratio,
            min_age_hours=self.config.screening.min_token_age_hours
        )
        
        self.logger.info(f"Found {len(tokens)} tokens meeting criteria")
        
        # Process new tokens
        new_count = 0
        for token in tokens:
            if token.address not in self.found_tokens:
                self.found_tokens.add(token.address)
                new_count += 1
                
                # Log token
                self.logger.info(f"New token: {token.symbol} ({token.name})")
                self.logger.info(f"  Price: ${token.price_usd}")
                self.logger.info(f"  Volume: ${token.volume_usd_24h:,.0f}")
                self.logger.info(f"  Liquidity: ${token.liquidity_usd:,.0f}")
                self.logger.info(f"  Buy/Sell Ratio: {token.buy_sell_ratio:.2f}")
                
                # Send notification (unless dry run)
                if not self.dry_run:
                    channel = self.config.default_notify
                    self.notify_service.notify_token(token, channel)
                
                # Open virtual trade (simulate 10% position)
                reasoning = (
                    f"Liquidity: ${token.liquidity_usd:,.0f}, "
                    f"Volume: ${token.volume_usd_24h:,.0f}, "
                    f"BS Ratio: {token.buy_sell_ratio:.2f}"
                )
                self.portfolio.open_trade(token, direction="long", 
                                         reasoning=reasoning)
        
        if new_count > 0:
            self.logger.info(f"Notified {new_count} new tokens")
    
    def check_api_health(self) -> bool:
        """Check GeckoTerminal API health."""
        return self.gecko_client.health_check()
    
    def test_notifications(self) -> dict:
        """Test notification channels."""
        results = {}
        
        if self.config.telegram.is_configured():
            results["telegram"] = self.notify_service.test_telegram()
        else:
            results["telegram"] = None
            self.logger.warning("Telegram not configured")
        
        if self.config.discord.is_configured():
            results["discord"] = self.notify_service.test_discord()
        else:
            results["discord"] = None
            self.logger.warning("Discord not configured")
        
        return results
    
    def get_portfolio_status(self) -> dict:
        """Get current portfolio status."""
        stats = self.portfolio.calculate_stats()
        return {
            "balance": self.portfolio.get_balance(),
            "open_trades": len(self.portfolio.get_open_trades()),
            "closed_trades": stats.total_trades,
            "win_rate": stats.win_rate,
            "total_pnl": stats.total_pnl
        }


def parse_args():
    """Parse command line arguments."""
    parser = argparse.ArgumentParser(
        description="Trading Monitor - Solana Token Screener",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=__doc__
    )
    
    parser.add_argument(
        "--interval",
        type=int,
        default=300,
        help="Seconds between screening runs (default: 300)"
    )
    
    parser.add_argument(
        "--notify",
        type=str,
        choices=["telegram", "discord", "both"],
        default="both",
        help="Notification channel (default: both)"
    )
    
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Run without sending notifications"
    )
    
    parser.add_argument(
        "--verbose",
        action="store_true",
        help="Enable verbose logging"
    )
    
    parser.add_argument(
        "--config",
        type=str,
        help="Path to .env config file"
    )
    
    parser.add_argument(
        "--status",
        action="store_true",
        help="Show portfolio status and exit"
    )
    
    parser.add_argument(
        "--test",
        action="store_true",
        help="Test API and notification connections"
    )
    
    return parser.parse_args()


def main():
    """Main entry point."""
    args = parse_args()
    
    # Override config with CLI args
    if args.interval != 300:
        os.environ["SCREENING_INTERVAL_SECONDS"] = str(args.interval)
    if args.notify != "both":
        os.environ["DEFAULT_NOTIFY"] = args.notify
    
    # Initialize monitor
    monitor = TradingMonitor(
        config_path=args.config,
        dry_run=args.dry_run,
        verbose=args.verbose
    )
    
    # Handle one-shot commands
    if args.status:
        status = monitor.get_portfolio_status()
        print("\n=== Portfolio Status ===")
        print(f"Balance: ${status['balance']:,.2f}")
        print(f"Open Trades: {status['open_trades']}")
        print(f"Closed Trades: {status['closed_trades']}")
        print(f"Win Rate: {status['win_rate']:.1f}%")
        print(f"Total P&L: {status['total_pnl']:+.2f}%")
        return
    
    if args.test:
        print("=== Connection Tests ===")
        
        api_ok = monitor.check_api_health()
        print(f"GeckoTerminal API: {'OK' if api_ok else 'FAILED'}")
        
        notify_results = monitor.test_notifications()
        print(f"Telegram: {'OK' if notify_results.get('telegram') else 'FAILED'}")
        print(f"Discord: {'OK' if notify_results.get('discord') else 'FAILED'}")
        return
    
    # Run main loop
    monitor.run()


if __name__ == "__main__":
    import os
    main()
