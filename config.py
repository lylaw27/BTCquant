"""
Configuration module for the trading bot.
Loads environment variables and provides configuration settings.
"""

import os
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()


class Config:
    """Trading bot configuration."""
    
    # Alpaca API Configuration
    ALPACA_API_KEY = os.getenv("ALPACA_API_KEY")
    ALPACA_SECRET_KEY = os.getenv("ALPACA_SECRET_KEY")
    ALPACA_BASE_URL = os.getenv("ALPACA_BASE_URL", "https://paper-api.alpaca.markets")
    
    # Trading Parameters
    DEFAULT_SYMBOLS = ["AAPL", "MSFT", "GOOGL", "AMZN", "TSLA"]
    MAX_POSITION_SIZE = 0.1  # Maximum 10% of portfolio per position
    RISK_PER_TRADE = 0.02   # Risk 2% per trade
    
    # Data Settings
    DEFAULT_TIMEFRAME = "1Day"
    LOOKBACK_PERIOD = 100  # Number of bars to fetch for analysis
    
    @classmethod
    def validate(cls):
        """Validate that required configuration is present."""
        if not cls.ALPACA_API_KEY:
            raise ValueError("ALPACA_API_KEY is not set in environment variables")
        if not cls.ALPACA_SECRET_KEY:
            raise ValueError("ALPACA_SECRET_KEY is not set in environment variables")
        return True
    
    @classmethod
    def is_paper_trading(cls):
        """Check if using paper trading environment."""
        return "paper" in cls.ALPACA_BASE_URL.lower()
