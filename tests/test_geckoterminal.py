"""Tests for GeckoTerminal API client."""
import pytest
from unittest.mock import Mock, patch, MagicMock
from datetime import datetime

from services.geckoterminal import GeckoTerminalClient
from models.token import Token


class TestGeckoTerminalClient:
    """Test cases for GeckoTerminalClient."""
    
    @pytest.fixture
    def client(self):
        """Create client for testing."""
        return GeckoTerminalClient(
            api_url="https://api.geckoterminal.com/api",
            network="solana"
        )
    
    @pytest.fixture
    def sample_pool_attrs(self):
        """Sample pool attributes from API."""
        return {
            "address": "EpX5i7qL5JQx1jf9JfjV1K3XzY9example",
            "name": "Token / SOL",
            "base_token": {
                "address": "Token1111111111111111111111111111111111111",
                "symbol": "TEST",
                "name": "Test Token"
            },
            "quote_token": {
                "symbol": "SOL"
            },
            "price_usd": "0.001234",
            "reserve_in_usd": "100000",
            "volume_usd_24h": "2500000",
            "buyers_24h": 150,
            "sellers_24h": 50,
            "price_change_percentage": {"h24": 15.5},
            "txns_24h": {"buyers": 100, "sellers": 50},
            "pool_created_at": datetime.utcnow().isoformat()
        }
    
    def test_init(self, client):
        """Test client initialization."""
        assert client.api_url == "https://api.geckoterminal.com/api"
        assert client.network == "solana"
        assert client.session.headers["User-Agent"] == "TradingMonitor/1.0"
    
    @patch("services.geckoterminal.requests.Session")
    def test_get_network_pools(self, mock_session_class, client):
        """Test fetching network pools."""
        mock_session = Mock()
        mock_response = Mock()
        mock_response.json.return_value = {"data": []}
        mock_response.raise_for_status = Mock()
        mock_session.get.return_value = mock_response
        client.session = mock_session
        
        result = client.get_network_pools(page=1, per_page=20)
        
        mock_session.get.assert_called_once()
        assert result == {"data": []}
    
    @patch("services.geckoterminal.requests.Session")
    def test_get_pool_info(self, mock_session_class, client):
        """Test fetching pool info."""
        mock_session = Mock()
        mock_response = Mock()
        mock_response.json.return_value = {
            "data": {
                "attributes": {"address": "pool123"}
            }
        }
        mock_response.raise_for_status = Mock()
        mock_session.get.return_value = mock_response
        client.session = mock_session
        
        result = client.get_pool_info("pool123")
        
        assert result == {"address": "pool123"}
    
    def test_parse_pool_to_token(self, client, sample_pool_attrs):
        """Test parsing pool attributes to Token."""
        token = client._parse_pool_to_token(sample_pool_attrs)
        
        assert isinstance(token, Token)
        assert token.symbol == "TEST"
        assert token.name == "Test Token"
        assert token.price_usd == 0.001234
        assert token.liquidity_usd == 100000
        assert token.volume_usd_24h == 2500000
        assert token.buy_sell_ratio == 3.0  # 150/50
        assert token.price_change_24h == 15.5
        assert token.base_token_symbol == "SOL"
    
    def test_token_meets_criteria(self, client, sample_pool_attrs):
        """Test token screening criteria."""
        token = client._parse_pool_to_token(sample_pool_attrs)
        
        # Should meet criteria
        assert token.meets_screening_criteria(
            min_liquidity=50000,
            min_volume=1000000,
            min_ratio=2.0,
            min_age_hours=0
        )
        
        # Should not meet higher criteria
        assert not token.meets_screening_criteria(
            min_liquidity=500000,
            min_volume=10000000,
            min_ratio=5.0,
            min_age_hours=100
        )
    
    @patch("services.geckoterminal.requests.Session")
    def test_screen_tokens(self, mock_session_class, client, sample_pool_attrs):
        """Test token screening."""
        mock_session = Mock()
        mock_response = Mock()
        mock_response.json.return_value = {
            "data": [{"attributes": sample_pool_attrs}]
        }
        mock_response.raise_for_status = Mock()
        mock_session.get.return_value = mock_response
        client.session = mock_session
        
        tokens = client.screen_tokens(
            min_liquidity=50000,
            min_volume=1000000,
            min_ratio=2.0,
            min_age_hours=0,
            max_pools=10
        )
        
        assert len(tokens) == 1
        assert tokens[0].symbol == "TEST"
    
    @patch("services.geckoterminal.requests.Session")
    def test_health_check_success(self, mock_session_class, client):
        """Test API health check success."""
        mock_session = Mock()
        mock_response = Mock()
        mock_response.status_code = 200
        mock_session.get.return_value = mock_response
        client.session = mock_session
        
        assert client.health_check() is True
    
    @patch("services.geckoterminal.requests.Session")
    def test_health_check_failure(self, mock_session_class, client):
        """Test API health check failure."""
        import requests
        mock_session = Mock()
        mock_response = Mock()
        mock_response.get.side_effect = requests.RequestException("Connection failed")
        client.session = mock_session
        
        assert client.health_check() is False


class TestTokenModel:
    """Test cases for Token model."""
    
    def test_token_creation(self):
        """Test Token instantiation."""
        token = Token(
            address="test123",
            symbol="TEST",
            name="Test Token",
            price_usd=0.001,
            liquidity_usd=100000,
            volume_usd_24h=500000,
            buy_sell_ratio=2.5,
            price_change_24h=10.0,
            tx_count_24h=100,
            age_hours=72,
            pool_address="pool123",
            base_token_symbol="SOL"
        )
        
        assert token.address == "test123"
        assert token.symbol == "TEST"
        assert token.buy_sell_ratio == 2.5
    
    def test_token_to_dict(self):
        """Test Token serialization."""
        token = Token(
            address="test123",
            symbol="TEST",
            name="Test Token",
            price_usd=0.001,
            liquidity_usd=100000,
            volume_usd_24h=500000,
            buy_sell_ratio=2.5,
            price_change_24h=10.0,
            tx_count_24h=100,
            age_hours=72,
            pool_address="pool123",
            base_token_symbol="SOL"
        )
        
        data = token.to_dict()
        
        assert data["address"] == "test123"
        assert data["symbol"] == "TEST"
        assert "timestamp" in data
    
    def test_token_notification_message(self):
        """Test notification message generation."""
        token = Token(
            address="test123",
            symbol="TEST",
            name="Test Token",
            price_usd=0.001234,
            liquidity_usd=100000,
            volume_usd_24h=5000000,
            buy_sell_ratio=2.5,
            price_change_24h=15.0,
            tx_count_24h=100,
            age_hours=72,
            pool_address="pool123",
            base_token_symbol="SOL"
        )
        
        message = token.to_notification_message()
        
        assert "TEST" in message
        assert "Test Token" in message
        assert "$0.001234" in message or "$0.001" in message
        assert "2.5" in message
