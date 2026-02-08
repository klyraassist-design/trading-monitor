"""Tests for Portfolio service."""
import pytest
import json
import os
import tempfile
from datetime import datetime, timedelta

from services.portfolio import PortfolioService, Trade, PortfolioStats
from models.token import Token


class TestPortfolioService:
    """Test cases for PortfolioService."""
    
    @pytest.fixture
    def temp_data_dir(self):
        """Create temporary directory for test data."""
        with tempfile.TemporaryDirectory() as tmpdir:
            yield tmpdir
    
    @pytest.fixture
    def portfolio(self, temp_data_dir):
        """Create portfolio with temp directory."""
        return PortfolioService(
            data_dir=temp_data_dir,
            initial_balance=10000.0
        )
    
    @pytest.fixture
    def sample_token(self):
        """Create sample token for testing."""
        return Token(
            address="test123",
            symbol="TEST",
            name="Test Token",
            price_usd=0.001,
            liquidity_usd=100000,
            volume_usd_24h=5000000,
            buy_sell_ratio=2.5,
            price_change_24h=15.0,
            tx_count_24h=100,
            age_hours=72,
            pool_address="pool123",
            base_token_symbol="SOL"
        )
    
    def test_initial_balance(self, portfolio):
        """Test initial balance is set correctly."""
        assert portfolio.get_balance() == 10000.0
    
    def test_open_trade(self, portfolio, sample_token):
        """Test opening a trade."""
        trade = portfolio.open_trade(sample_token, direction="long")
        
        assert trade.token_address == "test123"
        assert trade.symbol == "TEST"
        assert trade.entry_price == 0.001
        assert trade.direction == "long"
        assert trade.status == "open"
        assert trade.exit_price == 0.0
    
    def test_open_trade_short(self, portfolio, sample_token):
        """Test opening a short trade."""
        trade = portfolio.open_trade(sample_token, direction="short")
        
        assert trade.direction == "short"
        assert trade.status == "open"
    
    def test_close_trade_long_profit(self, portfolio, sample_token):
        """Test closing a long trade with profit."""
        trade = portfolio.open_trade(sample_token, direction="long")
        initial_balance = portfolio.get_balance()
        
        closed = portfolio.close_trade(0, exit_price=0.0012)
        
        assert closed.pnl_percentage > 0
        assert portfolio.get_balance() > initial_balance
    
    def test_close_trade_long_loss(self, portfolio, sample_token):
        """Test closing a long trade with loss."""
        trade = portfolio.open_trade(sample_token, direction="long")
        initial_balance = portfolio.get_balance()
        
        closed = portfolio.close_trade(0, exit_price=0.0008)
        
        assert closed.pnl_percentage < 0
        assert portfolio.get_balance() < initial_balance
    
    def test_close_trade_short_profit(self, portfolio, sample_token):
        """Test closing a short trade with profit."""
        trade = portfolio.open_trade(sample_token, direction="short")
        initial_balance = portfolio.get_balance()
        
        # Short profits when price goes down
        closed = portfolio.close_trade(0, exit_price=0.0008)
        
        assert closed.pnl_percentage > 0
        assert portfolio.get_balance() > initial_balance
    
    def test_get_open_trades(self, portfolio, sample_token):
        """Test getting open trades."""
        t1 = portfolio.open_trade(sample_token, direction="long")
        t2 = portfolio.open_trade(sample_token, direction="short")
        
        open_trades = portfolio.get_open_trades()
        
        assert len(open_trades) == 2
    
    def test_get_closed_trades(self, portfolio, sample_token):
        """Test getting closed trades."""
        t1 = portfolio.open_trade(sample_token, direction="long")
        portfolio.close_trade(0, exit_price=0.002)
        
        t2 = portfolio.open_trade(sample_token, direction="short")
        portfolio.close_trade(1, exit_price=0.001)
        
        closed_trades = portfolio.get_closed_trades()
        
        assert len(closed_trades) == 2
    
    def test_calculate_stats_empty(self, portfolio):
        """Test calculating stats with no trades."""
        stats = portfolio.calculate_stats()
        
        assert stats.total_trades == 0
        assert stats.win_rate == 0.0
        assert stats.total_pnl == 0.0
    
    def test_calculate_stats_win_rate(self, portfolio, sample_token):
        """Test win rate calculation."""
        # Win
        t1 = portfolio.open_trade(sample_token, direction="long")
        portfolio.close_trade(0, exit_price=0.002)
        
        # Loss
        t2 = portfolio.open_trade(sample_token, direction="long")
        portfolio.close_trade(1, exit_price=0.0005)
        
        stats = portfolio.calculate_stats()
        
        assert stats.total_trades == 2
        assert stats.winning_trades == 1
        assert stats.losing_trades == 1
        assert stats.win_rate == 50.0
    
    def test_calculate_stats_period_filter(self, portfolio, sample_token):
        """Test period-based stats filtering."""
        # Old trade (won)
        old_trade = portfolio.open_trade(sample_token, direction="long")
        old_trade.entry_timestamp = (datetime.utcnow() - timedelta(days=10)).isoformat()
        
        # Recent trade (lost)
        t2 = portfolio.open_trade(sample_token, direction="long")
        portfolio.close_trade(1, exit_price=0.0005)
        
        # Stats with 5-day filter should only include recent trade
        stats = portfolio.calculate_stats(period_days=5)
        
        assert stats.total_trades == 1
        assert stats.win_rate == 0.0
    
    def test_get_accuracy(self, portfolio, sample_token):
        """Test accuracy calculation."""
        # Win
        t1 = portfolio.open_trade(sample_token, direction="long")
        portfolio.close_trade(0, exit_price=0.002)
        
        # Win
        t2 = portfolio.open_trade(sample_token, direction="long")
        portfolio.close_trade(1, exit_price=0.002)
        
        # Loss
        t3 = portfolio.open_trade(sample_token, direction="long")
        portfolio.close_trade(2, exit_price=0.0005)
        
        accuracy = portfolio.get_accuracy()
        
        assert accuracy == 66.67  # 2 wins out of 3
    
    def test_reset_portfolio(self, portfolio, sample_token):
        """Test portfolio reset."""
        portfolio.open_trade(sample_token, direction="long")
        portfolio.close_trade(0, exit_price=0.002)
        
        portfolio.reset_portfolio()
        
        assert portfolio.get_balance() == 10000.0
        assert len(portfolio.get_closed_trades()) == 0
    
    def test_trade_to_dict(self, sample_token):
        """Test Trade serialization."""
        trade = Trade(
            token_address="test123",
            symbol="TEST",
            entry_price=0.001,
            exit_price=0.0012,
            direction="long",
            pnl_percentage=20.0,
            pnl_usd=200.0,
            entry_timestamp="2024-01-01T00:00:00",
            exit_timestamp="2024-01-01T01:00:00",
            status="closed",
            reasoning="Test"
        )
        
        data = trade.to_dict()
        
        assert data["token_address"] == "test123"
        assert data["pnl_percentage"] == 20.0
    
    def test_export_trades_csv(self, portfolio, sample_token):
        """Test CSV export."""
        portfolio.open_trade(sample_token, direction="long")
        
        export_path = os.path.join(portfolio.data_dir, "test_export.csv")
        result = portfolio.export_trades(export_path)
        
        assert result is True
        assert os.path.exists(export_path)
        
        with open(export_path, "r") as f:
            content = f.read()
        
        assert "TEST" in content
        assert "token_address" in content


class TestTradeCalculations:
    """Test P&L calculations for different scenarios."""
    
    @pytest.fixture
    def temp_dir(self):
        """Create temp directory."""
        with tempfile.TemporaryDirectory() as tmpdir:
            yield tmpdir
    
    def test_long_profit_calculation(self, temp_dir):
        """Test long position profit calculation."""
        portfolio = PortfolioService(data_dir=temp_dir)
        token = Token(
            address="t1", symbol="T", name="T",
            price_usd=100, liquidity_usd=50000,
            volume_usd_24h=1000000, buy_sell_ratio=2.5,
            price_change_24h=0, tx_count_24h=50,
            age_hours=100, pool_address="p1",
            base_token_symbol="SOL"
        )
        
        trade = portfolio.open_trade(token, direction="long")
        closed = portfolio.close_trade(0, exit_price=110)
        
        # (110-100)/100 = 10%
        assert closed.pnl_percentage == pytest.approx(10.0, rel=0.01)
    
    def test_long_loss_calculation(self, temp_dir):
        """Test long position loss calculation."""
        portfolio = PortfolioService(data_dir=temp_dir)
        token = Token(
            address="t1", symbol="T", name="T",
            price_usd=100, liquidity_usd=50000,
            volume_usd_24h=1000000, buy_sell_ratio=2.5,
            price_change_24h=0, tx_count_24h=50,
            age_hours=100, pool_address="p1",
            base_token_symbol="SOL"
        )
        
        trade = portfolio.open_trade(token, direction="long")
        closed = portfolio.close_trade(0, exit_price=90)
        
        # (90-100)/100 = -10%
        assert closed.pnl_percentage == pytest.approx(-10.0, rel=0.01)
    
    def test_short_profit_calculation(self, temp_dir):
        """Test short position profit calculation."""
        portfolio = PortfolioService(data_dir=temp_dir)
        token = Token(
            address="t1", symbol="T", name="T",
            price_usd=100, liquidity_usd=50000,
            volume_usd_24h=1000000, buy_sell_ratio=2.5,
            price_change_24h=0, tx_count_24h=50,
            age_hours=100, pool_address="p1",
            base_token_symbol="SOL"
        )
        
        trade = portfolio.open_trade(token, direction="short")
        closed = portfolio.close_trade(0, exit_price=90)
        
        # (100-90)/100 = 10%
        assert closed.pnl_percentage == pytest.approx(10.0, rel=0.01)
    
    def test_short_loss_calculation(self, temp_dir):
        """Test short position loss calculation."""
        portfolio = PortfolioService(data_dir=temp_dir)
        token = Token(
            address="t1", symbol="T", name="T",
            price_usd=100, liquidity_usd=50000,
            volume_usd_24h=1000000, buy_sell_ratio=2.5,
            price_change_24h=0, tx_count_24h=50,
            age_hours=100, pool_address="p1",
            base_token_symbol="SOL"
        )
        
        trade = portfolio.open_trade(token, direction="short")
        closed = portfolio.close_trade(0, exit_price=110)
        
        # (100-110)/100 = -10%
        assert closed.pnl_percentage == pytest.approx(-10.0, rel=0.01)
