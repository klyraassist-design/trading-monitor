"""Portfolio tracking service for Trading Monitor."""
import json
import os
from datetime import datetime
from typing import Optional
from dataclasses import dataclass, asdict
from pathlib import Path

from models.token import Token


@dataclass
class Trade:
    """
    Represents a simulated trade.
    
    Attributes:
        token_address: Token contract address
        symbol: Token symbol
        entry_price: Price at trade entry
        exit_price: Price at trade exit
        direction: 'long' or 'short'
        pnl_percentage: Profit/loss percentage
        pnl_usd: Profit/loss in USD
        entry_timestamp: When trade was opened
        exit_timestamp: When trade was closed
        status: 'open', 'closed', or 'cancelled'
        reasoning: Why the trade was made
    """
    token_address: str
    symbol: str
    entry_price: float
    exit_price: float
    direction: str
    pnl_percentage: float
    pnl_usd: float
    entry_timestamp: str
    exit_timestamp: Optional[str]
    status: str
    reasoning: str
    
    def to_dict(self) -> dict:
        """Convert trade to dictionary."""
        return asdict(self)
    
    @classmethod
    def from_dict(cls, data: dict) -> "Trade":
        """Create Trade from dictionary."""
        return cls(**data)


@dataclass
class PortfolioStats:
    """Portfolio statistics."""
    total_trades: int
    winning_trades: int
    losing_trades: int
    win_rate: float
    total_pnl: float
    best_trade: float
    worst_trade: float
    avg_pnl: float
    
    def to_dict(self) -> dict:
        """Convert stats to dictionary."""
        return asdict(self)


class PortfolioService:
    """
    Manages virtual portfolio and trade history.
    """
    
    def __init__(self, data_dir: str = "data", initial_balance: float = 10000.0):
        """
        Initialize portfolio service.
        
        Args:
            data_dir: Directory for storing trade history
            initial_balance: Starting balance for virtual trading
        """
        self.data_dir = Path(data_dir)
        self.data_dir.mkdir(parents=True, exist_ok=True)
        self.trades_file = self.data_dir / "trades.json"
        self.initial_balance = initial_balance
        
        # Load existing trades
        self.trades: list[Trade] = self._load_trades()
        
        # Current virtual balance
        self.balance = initial_balance
    
    def _load_trades(self) -> list[Trade]:
        """Load trades from file."""
        if self.trades_file.exists():
            try:
                with open(self.trades_file, "r") as f:
                    data = json.load(f)
                    return [Trade.from_dict(t) for t in data]
            except (json.JSONDecodeError, KeyError) as e:
                print(f"Error loading trades: {e}")
        return []
    
    def _save_trades(self) -> None:
        """Save trades to file."""
        with open(self.trades_file, "w") as f:
            json.dump([t.to_dict() for t in self.trades], f, indent=2)
    
    def open_trade(self, token: Token, direction: str = "long",
                   reasoning: str = "") -> Trade:
        """
        Open a simulated trade.
        
        Args:
            token: Token to trade
            direction: 'long' or 'short'
            reasoning: Why trade was made
            
        Returns:
            Trade instance
        """
        trade = Trade(
            token_address=token.address,
            symbol=token.symbol,
            entry_price=token.price_usd,
            exit_price=0.0,
            direction=direction,
            pnl_percentage=0.0,
            pnl_usd=0.0,
            entry_timestamp=datetime.utcnow().isoformat(),
            exit_timestamp=None,
            status="open",
            reasoning=reasoning
        )
        
        self.trades.append(trade)
        self._save_trades()
        
        return trade
    
    def close_trade(self, trade_id: int, exit_price: float) -> Optional[Trade]:
        """
        Close an open trade.
        
        Args:
            trade_id: Index of trade to close
            exit_price: Exit price
            
        Returns:
            Updated Trade instance or None
        """
        if trade_id < 0 or trade_id >= len(self.trades):
            return None
        
        trade = self.trades[trade_id]
        
        if trade.status != "open":
            return None
        
        # Calculate P&L
        if trade.direction == "long":
            trade.pnl_percentage = ((exit_price - trade.entry_price) / 
                                   trade.entry_price) * 100
        else:  # short
            trade.pnl_percentage = ((trade.entry_price - exit_price) / 
                                   trade.entry_price) * 100
        
        # Simulate position size (10% of balance)
        position_size = self.balance * 0.10
        trade.pnl_usd = position_size * (trade.pnl_percentage / 100)
        
        # Update balance
        self.balance += trade.pnl_usd
        
        trade.exit_price = exit_price
        trade.exit_timestamp = datetime.utcnow().isoformat()
        trade.status = "closed"
        
        self._save_trades()
        
        return trade
    
    def get_open_trades(self) -> list[Trade]:
        """Get all open trades."""
        return [t for t in self.trades if t.status == "open"]
    
    def get_closed_trades(self) -> list[Trade]:
        """Get all closed trades."""
        return [t for t in self.trades if t.status == "closed"]
    
    def calculate_stats(self, period_days: Optional[int] = None) -> PortfolioStats:
        """
        Calculate portfolio statistics.
        
        Args:
            period_days: Optional limit to recent trades
            
        Returns:
            PortfolioStats instance
        """
        closed_trades = self.get_closed_trades()
        
        # Filter by period if specified
        if period_days:
            cutoff = datetime.utcnow().timestamp() - (period_days * 86400)
            closed_trades = [
                t for t in closed_trades
                if datetime.fromisoformat(t.entry_timestamp).timestamp() > cutoff
            ]
        
        if not closed_trades:
            return PortfolioStats(
                total_trades=0,
                winning_trades=0,
                losing_trades=0,
                win_rate=0.0,
                total_pnl=0.0,
                best_trade=0.0,
                worst_trade=0.0,
                avg_pnl=0.0
            )
        
        winning = [t for t in closed_trades if t.pnl_percentage > 0]
        losing = [t for t in closed_trades if t.pnl_percentage <= 0]
        
        total_pnl = sum(t.pnl_percentage for t in closed_trades)
        avg_pnl = total_pnl / len(closed_trades) if closed_trades else 0
        
        best = max(t.pnl_percentage for t in closed_trades) if closed_trades else 0
        worst = min(t.pnl_percentage for t in closed_trades) if closed_trades else 0
        
        win_rate = (len(winning) / len(closed_trades) * 100) if closed_trades else 0
        
        return PortfolioStats(
            total_trades=len(closed_trades),
            winning_trades=len(winning),
            losing_trades=len(losing),
            win_rate=win_rate,
            total_pnl=total_pnl,
            best_trade=best,
            worst_trade=worst,
            avg_pnl=avg_pnl
        )
    
    def get_accuracy(self, period_days: Optional[int] = None) -> float:
        """
        Calculate trading accuracy (win rate).
        
        Args:
            period_days: Optional limit to recent trades
            
        Returns:
            Win rate percentage
        """
        stats = self.calculate_stats(period_days)
        return stats.win_rate
    
    def get_trade_history(self, limit: int = 50) -> list[dict]:
        """
        Get recent trade history.
        
        Args:
            limit: Maximum number of trades to return
            
        Returns:
            List of trade dictionaries
        """
        recent = sorted(
            self.trades,
            key=lambda t: t.entry_timestamp,
            reverse=True
        )[:limit]
        
        return [t.to_dict() for t in recent]
    
    def get_balance(self) -> float:
        """Get current virtual balance."""
        return self.balance
    
    def reset_portfolio(self) -> None:
        """Reset portfolio to initial state."""
        self.trades = []
        self.balance = self.initial_balance
        self._save_trades()
    
    def export_trades(self, filepath: str) -> bool:
        """
        Export trades to CSV file.
        
        Args:
            filepath: Output file path
            
        Returns:
            True if successful
        """
        try:
            with open(filepath, "w") as f:
                f.write("token_address,symbol,entry_price,exit_price,direction,")
                f.write("pnl_percentage,pnl_usd,entry_timestamp,exit_timestamp,")
                f.write("status,reasoning\n")
                
                for t in self.trades:
                    f.write(f"{t.token_address},{t.symbol},{t.entry_price},")
                    f.write(f"{t.exit_price},{t.direction},{t.pnl_percentage},")
                    f.write(f"{t.pnl_usd},{t.entry_timestamp},{t.exit_timestamp},")
                    f.write(f"{t.status},{t.reasoning}\n")
            
            return True
        except IOError as e:
            print(f"Export failed: {e}")
            return False
