# Algorithmic Trading Bot with Alpaca API

A Python-based algorithmic trading system using the Alpaca API for paper and live trading.

## Features

- 📈 **Multiple Trading Strategies**: SMA Crossover, RSI Mean Reversion
- 🔄 **Automated Trading**: Run once or on a schedule
- 📊 **Historical Data Analysis**: Fetch and analyze market data
- 💰 **Risk Management**: Position sizing based on risk parameters
- 📝 **Comprehensive Logging**: Track all trading activity
- 🧪 **Paper Trading**: Test strategies without risking real money

## Project Structure

```
quant/
├── config.py              # Configuration and settings
├── main.py                # Main entry point
├── requirements.txt       # Python dependencies
├── .env.example           # Environment variables template
├── src/
│   ├── __init__.py
│   ├── client.py          # Alpaca API client wrapper
│   ├── bot.py             # Main trading bot class
│   ├── utils.py           # Utility functions
│   └── strategies/
│       ├── __init__.py
│       ├── base.py        # Base strategy class
│       ├── sma_crossover.py   # SMA Crossover strategy
│       └── rsi_strategy.py    # RSI strategy
├── examples/
│   └── basic_usage.py     # Usage examples
├── tests/
│   └── test_strategies.py # Strategy tests
├── logs/                  # Trading logs
└── data/                  # Data storage
```

## Quick Start

### 1. Install Dependencies

```bash
cd quant
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
pip install -r requirements.txt
```

### 2. Configure API Keys

1. Get your API keys from [Alpaca](https://app.alpaca.markets/)
2. Copy the example environment file:
   ```bash
   cp .env.example .env
   ```
3. Edit `.env` and add your API keys:
   ```
   ALPACA_API_KEY=your_api_key_here
   ALPACA_SECRET_KEY=your_secret_key_here
   ALPACA_BASE_URL=https://paper-api.alpaca.markets
   ```

### 3. Run the Bot

```bash
# Run once with default settings
python main.py

# Run with specific strategy
python main.py --strategy rsi

# Run with specific symbols
python main.py --symbols AAPL MSFT GOOGL

# Run on a schedule (every 5 minutes)
python main.py --mode scheduled --interval 5
```

## Usage Examples

### Basic API Usage

```python
from src.client import AlpacaClient

client = AlpacaClient()

# Get account info
account = client.get_account()
print(f"Portfolio Value: ${float(account.portfolio_value):,.2f}")

# Get historical data
data = client.get_bars("AAPL", timeframe="1Day", limit=100)

# Submit an order
order = client.submit_market_order("AAPL", qty=10, side="buy")
```

### Using Strategies

```python
from src.strategies import SMACrossoverStrategy
from src.client import AlpacaClient

client = AlpacaClient()
strategy = SMACrossoverStrategy(fast_period=10, slow_period=30)

# Get data and generate signals
data = client.get_bars("AAPL", timeframe="1Day", limit=100)
signal = strategy.get_signal(data)

if signal == 'buy':
    print("Buy signal detected!")
elif signal == 'sell':
    print("Sell signal detected!")
```

### Running the Trading Bot

```python
from src.bot import TradingBot
from src.strategies import SMACrossoverStrategy

strategy = SMACrossoverStrategy(fast_period=10, slow_period=30)
bot = TradingBot(strategy=strategy, symbols=["AAPL", "MSFT"])

# Run single iteration
trades = bot.run_once()

# Or run on schedule
bot.run_scheduled(interval_minutes=5)
```

## Available Strategies

### SMA Crossover
- **Buy Signal**: Fast SMA crosses above Slow SMA
- **Sell Signal**: Fast SMA crosses below Slow SMA
- **Parameters**: `fast_period`, `slow_period`

### RSI Mean Reversion
- **Buy Signal**: RSI below oversold threshold (default: 30)
- **Sell Signal**: RSI above overbought threshold (default: 70)
- **Parameters**: `period`, `oversold`, `overbought`

## Creating Custom Strategies

```python
from src.strategies.base import BaseStrategy
import pandas as pd

class MyStrategy(BaseStrategy):
    def __init__(self):
        super().__init__(name="My Custom Strategy")
    
    def generate_signals(self, data: pd.DataFrame) -> pd.DataFrame:
        # Implement your signal generation logic
        df = data.copy()
        # ... your logic here
        return df
    
    def get_signal(self, data: pd.DataFrame) -> str:
        # Return 'buy', 'sell', or None
        pass
```

## Configuration

Edit `config.py` to adjust:

- `DEFAULT_SYMBOLS`: Default list of symbols to trade
- `MAX_POSITION_SIZE`: Maximum position size as fraction of portfolio (default: 10%)
- `RISK_PER_TRADE`: Risk per trade as fraction of portfolio (default: 2%)
- `DEFAULT_TIMEFRAME`: Default data timeframe
- `LOOKBACK_PERIOD`: Number of bars to fetch for analysis

## Testing

```bash
# Run all tests
pytest tests/ -v

# Run specific test file
pytest tests/test_strategies.py -v
```

## Important Notes

⚠️ **Risk Warning**: Algorithmic trading involves substantial risk. Always:
- Start with paper trading
- Test thoroughly before using real money
- Never risk more than you can afford to lose
- Monitor your bot's activity

## License

MIT License
