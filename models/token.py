"""Token data models for Trading Monitor."""
from dataclasses import dataclass, field
from datetime import datetime
from typing import Optional


@dataclass
class Token:
    """
    Represents a cryptocurrency token on Solana.
    
    Attributes:
        address: Token contract address
        symbol: Token symbol (e.g., SOL, BTC)
        name: Full token name
        price_usd: Current price in USD
        liquidity_usd: Total liquidity in USD
        volume_usd_24h: 24-hour trading volume in USD
        buy_sell_ratio: Ratio of buys to sells (>1 means more buys)
        price_change_24h: 24-hour price change percentage
        tx_count_24h: Number of transactions in 24h
        age_hours: Token age in hours
        pool_address: Associated liquidity pool address
        base_token_symbol: Base token symbol (e.g., SOL)
        timestamp: Data retrieval timestamp
    """
    address: str
    symbol: str
    name: str
    price_usd: float
    liquidity_usd: float
    volume_usd_24h: float
    buy_sell_ratio: float
    price_change_24h: float
    tx_count_24h: int
    age_hours: float
    pool_address: str
    base_token_symbol: str
    timestamp: datetime = field(default_factory=datetime.utcnow)
    
    def meets_screening_criteria(
        self,
        min_liquidity: float,
        min_volume: float,
        min_ratio: float,
        min_age_hours: int
    ) -> bool:
        """
        Check if token meets screening criteria.
        
        Args:
            min_liquidity: Minimum liquidity in USD
            min_volume: Minimum 24h volume in USD
            min_ratio: Minimum buy/sell ratio
            min_age_hours: Minimum token age in hours
            
        Returns:
            True if all criteria are met
        """
        return (
            self.liquidity_usd >= min_liquidity and
            self.volume_usd_24h >= min_volume and
            self.buy_sell_ratio >= min_ratio and
            self.age_hours >= min_age_hours
        )
    
    def to_notification_message(self) -> str:
        """Generate notification message for token."""
        return (
            f"🚀 **TOKEN ALERT**\n\n"
            f"**{self.name}** ({self.symbol})\n"
            f"💰 Price: ${self.price_usd:,.6f}\n"
            f"📊 24h Volume: ${self.volume_usd_24h:,.0f}\n"
            f"💧 Liquidity: ${self.liquidity_usd:,.0f}\n"
            f"🛒 Buy/Sell Ratio: {self.buy_sell_ratio:.2f}\n"
            f"📈 24h Change: {self.price_change_24h:+.2f}%\n"
            f"⏰ Age: {self.age_hours:.1f} hours\n"
            f"🔗 [View on GeckoTerminal](https://www.geckoterminal.com/"
            f"{self.base_token_symbol.lower()}/pools/{self.pool_address})"
        )
    
    def to_dict(self) -> dict:
        """Convert token to dictionary for JSON serialization."""
        return {
            "address": self.address,
            "symbol": self.symbol,
            "name": self.name,
            "price_usd": self.price_usd,
            "liquidity_usd": self.liquidity_usd,
            "volume_usd_24h": self.volume_usd_24h,
            "buy_sell_ratio": self.buy_sell_ratio,
            "price_change_24h": self.price_change_24h,
            "tx_count_24h": self.tx_count_24h,
            "age_hours": self.age_hours,
            "pool_address": self.pool_address,
            "base_token_symbol": self.base_token_symbol,
            "timestamp": self.timestamp.isoformat()
        }
    
    @classmethod
    def from_dict(cls, data: dict) -> "Token":
        """Create Token from dictionary."""
        return cls(
            address=data["address"],
            symbol=data["symbol"],
            name=data["name"],
            price_usd=data["price_usd"],
            liquidity_usd=data["liquidity_usd"],
            volume_usd_24h=data["volume_usd_24h"],
            buy_sell_ratio=data["buy_sell_ratio"],
            price_change_24h=data["price_change_24h"],
            tx_count_24h=data["tx_count_24h"],
            age_hours=data["age_hours"],
            pool_address=data["pool_address"],
            base_token_symbol=data["base_token_symbol"],
            timestamp=datetime.fromisoformat(data["timestamp"])
        )
