"""Configuration module for Trading Monitor."""
import os
from typing import Optional
from dataclasses import dataclass, field


@dataclass
class ScreeningConfig:
    """Token screening configuration."""
    min_liquidity_usd: float = 50000.0
    min_volume_usd_24h: float = 1000000.0
    min_buy_sell_ratio: float = 2.0
    min_token_age_hours: int = 48


@dataclass
class TelegramConfig:
    """Telegram notification configuration."""
    bot_token: str = ""
    chat_id: str = ""
    
    def is_configured(self) -> bool:
        return bool(self.bot_token and self.chat_id)


@dataclass
class DiscordConfig:
    """Discord notification configuration."""
    webhook_url: str = ""
    
    def is_configured(self) -> bool:
        return bool(self.webhook_url)


@dataclass
class AppConfig:
    """Main application configuration."""
    api_url: str = "https://api.geckoterminal.com/api"
    network: str = "solana"
    screening_interval_seconds: int = 300
    default_notify: str = "both"
    
    screening: ScreeningConfig = field(default_factory=ScreeningConfig)
    telegram: TelegramConfig = field(default_factory=TelegramConfig)
    discord: DiscordConfig = field(default_factory=DiscordConfig)


def load_config(config_path: Optional[str] = None) -> AppConfig:
    """
    Load configuration from environment variables.
    
    Args:
        config_path: Optional path to .env file
        
    Returns:
        AppConfig instance with all settings
    """
    # Load from .env file if provided
    if config_path:
        from dotenv import load_dotenv
        load_dotenv(config_path)
    
    config = AppConfig()
    
    # API settings
    config.api_url = os.getenv("GECKOTERMINAL_API_URL", config.api_url)
    config.network = os.getenv("NETWORK", config.network)
    
    # Screening criteria
    config.screening.min_liquidity_usd = float(
        os.getenv("MIN_LIQUIDITY_USD", config.screening.min_liquidity_usd)
    )
    config.screening.min_volume_usd_24h = float(
        os.getenv("MIN_VOLUME_USD_24H", config.screening.min_volume_usd_24h)
    )
    config.screening.min_buy_sell_ratio = float(
        os.getenv("MIN_BUY_SELL_RATIO", config.screening.min_buy_sell_ratio)
    )
    config.screening.min_token_age_hours = int(
        os.getenv("MIN_TOKEN_AGE_HOURS", config.screening.min_token_age_hours)
    )
    
    # Telegram
    config.telegram.bot_token = os.getenv("TELEGRAM_BOT_TOKEN", "")
    config.telegram.chat_id = os.getenv("TELEGRAM_CHAT_ID", "")
    
    # Discord
    config.discord.webhook_url = os.getenv("DISCORD_WEBHOOK_URL", "")
    
    # App settings
    config.screening_interval_seconds = int(
        os.getenv("SCREENING_INTERVAL_SECONDS", config.screening_interval_seconds)
    )
    config.default_notify = os.getenv("DEFAULT_NOTIFY", config.default_notify)
    
    return config


def validate_config(config: AppConfig) -> tuple[bool, list[str]]:
    """
    Validate configuration settings.
    
    Args:
        config: AppConfig instance
        
    Returns:
        Tuple of (is_valid, list of errors)
    """
    errors = []
    
    if config.screening.min_liquidity_usd < 0:
        errors.append("MIN_LIQUIDITY_USD must be non-negative")
    if config.screening.min_volume_usd_24h < 0:
        errors.append("MIN_VOLUME_USD_24H must be non-negative")
    if config.screening.min_buy_sell_ratio < 0:
        errors.append("MIN_BUY_SELL_RATIO must be non-negative")
    if config.screening.min_token_age_hours < 0:
        errors.append("MIN_TOKEN_AGE_HOURS must be non-negative")
    if config.screening_interval_seconds < 60:
        errors.append("SCREENING_INTERVAL_SECONDS must be at least 60")
    
    return len(errors) == 0, errors
