# Trading Monitor

Automated Solana token screener that monitors GeckoTerminal API, screens for quality opportunities, sends notifications, and tracks virtual portfolio performance.

## Features

- **Token Screening**: Automatically monitors Solana tokens meeting criteria:
  - Liquidity > $50,000
  - 24h Volume > $1,000,000
  - Buy/Sell Ratio > 2:1
  - Token Age > 48 hours

- **Notifications**: Real-time alerts via:
  - Telegram Bot
  - Discord Webhook

- **Virtual Portfolio**: Track simulated trades with:
  - P&L calculation
  - Win rate tracking
  - Historical trade logging

## Installation

```bash
# Clone the repository
git clone https://github.com/klyra_soul/trading-monitor.git
cd trading-monitor

# Create virtual environment
python3 -m venv venv
source venv/bin/activate  # Linux/Mac
# or
.\venv\Scripts\activate   # Windows

# Install dependencies
pip install -r requirements.txt
```

## Configuration

1. Copy the example environment file:
```bash
cp .env.example .env
```

2. Edit `.env` with your settings:

```env
# GeckoTerminal API
GECKOTERMINAL_API_URL=https://api.geckoterminal.com/api
NETWORK=solana

# Screening Criteria
MIN_LIQUIDITY_USD=50000
MIN_VOLUME_USD_24H=1000000
MIN_BUY_SELL_RATIO=2.0
MIN_TOKEN_AGE_HOURS=48

# Telegram (optional)
TELEGRAM_BOT_TOKEN=your_bot_token
TELEGRAM_CHAT_ID=your_chat_id

# Discord (optional)
DISCORD_WEBHOOK_URL=your_webhook_url

# Settings
SCREENING_INTERVAL_SECONDS=300
DEFAULT_NOTIFY=both
```

## Usage

### Basic Usage

```bash
# Run with default settings
python trading_monitor.py

# Run with custom interval (10 minutes)
python trading_monitor.py --interval 600

# Dry run (no notifications)
python trading_monitor.py --dry-run

# Verbose logging
python trading_monitor.py --verbose
```

### Notification Options

```bash
# Telegram only
python trading_monitor.py --notify telegram

# Discord only
python trading_monitor.py --notify discord

# Both (default)
python trading_monitor.py --notify both
```

### Other Commands

```bash
# Show portfolio status
python trading_monitor.py --status

# Test API and notification connections
python trading_monitor.py --test

# Use custom config file
python trading_monitor.py --config .env.production
```

## Project Structure

```
trading_monitor/
├── README.md              # This file
├── requirements.txt       # Python dependencies
├── .env.example           # Configuration template
├── trading_monitor.py     # Main entry point
├── config.py              # Configuration loading
├── models/
│   └── token.py          # Token data model
├── services/
│   ├── geckoterminal.py  # GeckoTerminal API client
│   ├── notifications.py   # Telegram & Discord notifications
│   └── portfolio.py      # Virtual portfolio tracking
├── utils/
│   └── helpers.py        # Utility functions
├── data/
│   └── trades.json       # Trade history (auto-generated)
└── tests/
    ├── test_geckoterminal.py
    └── test_portfolio.py
```

## Trade Simulation

The virtual portfolio automatically:

1. Opens a simulated long position when a token meets criteria
2. Tracks entry price and position size (10% of balance)
3. Logs trade details including reasoning
4. Allows manual closing for P&L calculation

### Manual Trade Commands

```python
from services.portfolio import PortfolioService

portfolio = PortfolioService()

# Get status
print(f"Balance: {portfolio.get_balance()}")
print(f"Open Trades: {len(portfolio.get_open_trades())}")

# Get stats
stats = portfolio.calculate_stats()
print(f"Win Rate: {stats.win_rate:.1f}%")
print(f"Total P&L: {stats.total_pnl:+.2f}%")
```

## API Integration

### GeckoTerminal Endpoints Used

- `GET /api/networks/{network}/pools` - List network pools
- `GET /api/pools/{network}/{address}` - Pool details

### Supported Networks

- `solana` (default)

## Testing

```bash
# Run all tests
pytest tests/ -v

# Run with coverage
pytest tests/ --cov=. --cov-report=term-missing

# Run specific test file
pytest tests/test_geckoterminal.py -v
```

## Notifications Format

### Token Alert
```
🚀 **TOKEN ALERT**

**Token Name (SYMBOL)**
💰 Price: $0.001234
📊 24h Volume: $5,000,000
💧 Liquidity: $500,000
🛒 Buy/Sell Ratio: 3.50
📈 24h Change: +15.2%
⏰ Age: 72.5 hours
🔗 [View on GeckoTerminal]
```

### Trade Signal
```
🟢 **TRADE SIGNAL**

Token: SYMBOL
Direction: LONG
Entry Price: $0.001000
Exit Price: $0.001200
P&L: +20.0%
```

## Docker (Optional)

```dockerfile
FROM python:3.10-slim

WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY . .
CMD ["python", "trading_monitor.py"]
```

## License

MIT License - See LICENSE file for details.

## Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Run tests: `pytest tests/ -v`
5. Submit a pull request

## Support

For issues and feature requests, please open a GitHub issue.
