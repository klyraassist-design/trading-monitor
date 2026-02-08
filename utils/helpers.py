"""Utility functions for Trading Monitor."""
import os
import sys
import logging
from datetime import datetime
from typing import Any


def setup_logging(verbose: bool = False) -> logging.Logger:
    """
    Configure application logging.
    
    Args:
        verbose: Enable verbose (debug) logging
        
    Returns:
        Configured logger instance
    """
    level = logging.DEBUG if verbose else logging.INFO
    format_str = "%(asctime)s - %(name)s - %(levelname)s - %(message)s"
    
    logging.basicConfig(
        level=level,
        format=format_str,
        handlers=[
            logging.StreamHandler(sys.stdout)
        ]
    )
    
    logger = logging.getLogger("TradingMonitor")
    return logger


def format_currency(value: float, decimals: int = 2) -> str:
    """
    Format value as currency string.
    
    Args:
        value: Numeric value
        decimals: Number of decimal places
        
    Returns:
        Formatted currency string
    """
    if abs(value) >= 1_000_000:
        return f"${value/1_000_000:.2f}M"
    elif abs(value) >= 1_000:
        return f"${value/1_000:.2f}K"
    else:
        return f"${value:.{decimals}f}"


def format_percentage(value: float, decimals: int = 2) -> str:
    """
    Format value as percentage string.
    
    Args:
        value: Numeric value
        decimals: Number of decimal places
        
    Returns:
        Formatted percentage string
    """
    sign = "+" if value >= 0 else ""
    return f"{sign}{value:.{decimals}f}%"


def get_timestamp() -> str:
    """Get current UTC timestamp as ISO string."""
    return datetime.utcnow().isoformat()


def parse_bool(value: str) -> bool:
    """
    Parse boolean value from string.
    
    Args:
        value: String like 'true', 'false', '1', '0', 'yes', 'no'
        
    Returns:
        Boolean value
    """
    return value.lower() in ("true", "1", "yes", "on")


def check_file_exists(filepath: str) -> bool:
    """
    Check if file exists and is readable.
    
    Args:
        filepath: Path to file
        
    Returns:
        True if file exists
    """
    return os.path.exists(filepath) and os.path.isfile(filepath)


def ensure_dir_exists(directory: str) -> None:
    """
    Create directory if it doesn't exist.
    
    Args:
        directory: Directory path
    """
    os.makedirs(directory, exist_ok=True)


def calculate_age_hours(created_at: str) -> float:
    """
    Calculate age in hours from timestamp.
    
    Args:
        created_at: ISO format timestamp
        
    Returns:
        Age in hours
    """
    try:
        created = datetime.fromisoformat(created_at.replace("Z", "+00:00"))
        now = datetime.utcnow()
        return (now - created).total_seconds() / 3600
    except (ValueError, AttributeError):
        return 0.0


class RateLimiter:
    """Simple rate limiter for API calls."""
    
    def __init__(self, calls_per_second: float = 2):
        """
        Initialize rate limiter.
        
        Args:
            calls_per_second: Maximum calls per second
        """
        self.min_interval = 1.0 / calls_per_second
        self.last_call = 0.0
    
    def wait(self) -> None:
        """Wait if necessary to respect rate limit."""
        import time
        elapsed = time.time() - self.last_call
        if elapsed < self.min_interval:
            time.sleep(self.min_interval - elapsed)
        self.last_call = time.time()


def retry_on_failure(max_retries: int = 3, delay: float = 1.0):
    """
    Decorator for retrying failed functions.
    
    Args:
        max_retries: Maximum retry attempts
        delay: Delay between retries (seconds)
    """
    def decorator(func):
        import time
        
        def wrapper(*args, **kwargs):
            for attempt in range(max_retries):
                try:
                    return func(*args, **kwargs)
                except Exception as e:
                    if attempt == max_retries - 1:
                        raise
                    time.sleep(delay * (attempt + 1))
            return None
        return wrapper
    return decorator
