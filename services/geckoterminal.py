"""GeckoTerminal API client for Trading Monitor."""
import time
from typing import Optional
import requests

from models.token import Token


class GeckoTerminalClient:
    """
    Client for interacting with GeckoTerminal API.
    
    Provides methods to fetch token data and liquidity pools
    from the GeckoTerminal API.
    """
    
    def __init__(self, api_url: str = "https://api.geckoterminal.com/api", 
                 network: str = "solana"):
        """
        Initialize GeckoTerminal client.
        
        Args:
            api_url: Base URL for GeckoTerminal API
            network: Network to monitor (e.g., 'solana')
        """
        self.api_url = api_url.rstrip("/")
        self.network = network
        self.session = requests.Session()
        self.session.headers.update({
            "Accept": "application/json",
            "User-Agent": "TradingMonitor/1.0"
        })
    
    def get_network_pools(self, page: int = 1, 
                         per_page: int = 20) -> dict:
        """
        Fetch pools for the configured network.
        
        Args:
            page: Page number for pagination
            per_page: Number of results per page
            
        Returns:
            API response dictionary
        """
        url = f"{self.api_url}/networks/{self.network}/pools"
        params = {
            "page": page,
            "page_size": per_page
        }
        
        try:
            response = self.session.get(url, params=params, timeout=30)
            response.raise_for_status()
            return response.json()
        except requests.RequestException as e:
            print(f"Error fetching pools: {e}")
            return {}
    
    def get_pool_info(self, pool_address: str) -> Optional[dict]:
        """
        Fetch detailed information for a specific pool.
        
        Args:
            pool_address: Address of the liquidity pool
            
        Returns:
            Pool information dictionary or None
        """
        url = f"{self.api_url}/pools/{self.network}/{pool_address}"
        
        try:
            response = self.session.get(url, timeout=30)
            response.raise_for_status()
            data = response.json()
            return data.get("data", {}).get("attributes", {})
        except requests.RequestException as e:
            print(f"Error fetching pool {pool_address}: {e}")
            return None
    
    def get_token_data(self, token_address: str) -> Optional[Token]:
        """
        Get token data and convert to Token model.
        
        Args:
            token_address: Token contract address
            
        Returns:
            Token instance or None
        """
        pools = self.get_network_pools(per_page=50)
        
        for pool in pools.get("data", []):
            attrs = pool.get("attributes", {})
            base_token = attrs.get("base_token", {})
            
            if base_token.get("address", "").lower() == token_address.lower():
                return self._parse_pool_to_token(attrs)
        
        return None
    
    def _parse_pool_to_token(self, attrs: dict) -> Token:
        """
        Parse pool attributes into Token model.
        
        Args:
            attrs: Pool attributes from API
            
        Returns:
            Token instance
        """
        # Calculate token age in hours
        pool_created_at = attrs.get("pool_created_at", "")
        age_hours = 0.0
        if pool_created_at:
            try:
                from datetime import datetime
                created = datetime.fromisoformat(pool_created_at.replace("Z", "+00:00"))
                age_hours = (datetime.utcnow() - created).total_seconds() / 3600
            except (ValueError, TypeError):
                age_hours = 0.0
        
        # Extract trading metrics
        base_token = attrs.get("base_token", {})
        
        # Calculate buy/sell ratio
        buys = attrs.get("buyers_24h", 0)
        sellers = attrs.get("sellers_24h", 0)
        buy_sell_ratio = buys / sellers if sellers > 0 else buys
        
        return Token(
            address=base_token.get("address", ""),
            symbol=base_token.get("symbol", ""),
            name=base_token.get("name", ""),
            price_usd=float(attrs.get("price_usd", 0) or 0),
            liquidity_usd=float(attrs.get("reserve_in_usd", 0) or 0),
            volume_usd_24h=float(attrs.get("volume_usd_24h", 0) or 0),
            buy_sell_ratio=buy_sell_ratio,
            price_change_24h=float(attrs.get("price_change_percentage", {}).get("h24", 0) or 0),
            tx_count_24h=attrs.get("txns_24h", {}).get("buyers", 0) + 
                        attrs.get("txns_24h", {}).get("sellers", 0),
            age_hours=age_hours,
            pool_address=attrs.get("address", ""),
            base_token_symbol=attrs.get("quote_token", {}).get("symbol", "SOL")
        )
    
    def screen_tokens(self, min_liquidity: float, min_volume: float,
                     min_ratio: float, min_age_hours: int,
                     max_pools: int = 100) -> list[Token]:
        """
        Screen tokens based on criteria.
        
        Args:
            min_liquidity: Minimum liquidity in USD
            min_volume: Minimum 24h volume in USD
            min_ratio: Minimum buy/sell ratio
            min_age_hours: Minimum token age in hours
            max_pools: Maximum number of pools to check
            
        Returns:
            List of Token objects meeting criteria
        """
        found_tokens = []
        page = 1
        
        while len(found_tokens) < max_pools:
            pools = self.get_network_pools(page=page, per_page=50)
            data = pools.get("data", [])
            
            if not data:
                break
            
            for pool in data:
                attrs = pool.get("attributes", {})
                token = self._parse_pool_to_token(attrs)
                
                if token.meets_screening_criteria(
                    min_liquidity, min_volume, min_ratio, min_age_hours
                ):
                    found_tokens.append(token)
                
                if len(found_tokens) >= max_pools:
                    break
            
            # Rate limiting
            time.sleep(0.5)
            page += 1
            
            # Safety check
            if page > 50:
                break
        
        return found_tokens
    
    def health_check(self) -> bool:
        """
        Check if GeckoTerminal API is accessible.
        
        Returns:
            True if API is reachable
        """
        try:
            response = self.session.get(
                f"{self.api_url}/networks/{self.network}/pools",
                params={"page_size": 1},
                timeout=10
            )
            return response.status_code == 200
        except requests.RequestException:
            return False
