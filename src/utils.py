"""
Utility functions for the trading bot.
"""

import pandas as pd
import numpy as np
from datetime import datetime, timedelta
from typing import Optional


def calculate_returns(prices: pd.Series) -> pd.Series:
    """Calculate simple returns from price series."""
    return prices.pct_change()


def calculate_log_returns(prices: pd.Series) -> pd.Series:
    """Calculate log returns from price series."""
    return np.log(prices / prices.shift(1))


def calculate_volatility(returns: pd.Series, window: int = 20) -> pd.Series:
    """Calculate rolling volatility (standard deviation of returns)."""
    return returns.rolling(window=window).std()


def calculate_sharpe_ratio(returns: pd.Series, risk_free_rate: float = 0.02, 
                          periods_per_year: int = 252) -> float:
    """
    Calculate annualized Sharpe ratio.
    
    Args:
        returns: Series of returns
        risk_free_rate: Annual risk-free rate
        periods_per_year: Number of trading periods per year
    
    Returns:
        Sharpe ratio
    """
    excess_returns = returns - (risk_free_rate / periods_per_year)
    return np.sqrt(periods_per_year) * excess_returns.mean() / returns.std()


def calculate_max_drawdown(prices: pd.Series) -> float:
    """
    Calculate maximum drawdown.
    
    Args:
        prices: Series of prices
    
    Returns:
        Maximum drawdown as a decimal (e.g., 0.15 for 15%)
    """
    cumulative_max = prices.cummax()
    drawdown = (prices - cumulative_max) / cumulative_max
    return drawdown.min()


def calculate_cagr(start_value: float, end_value: float, years: float) -> float:
    """
    Calculate Compound Annual Growth Rate.
    
    Args:
        start_value: Initial portfolio value
        end_value: Final portfolio value
        years: Number of years
    
    Returns:
        CAGR as a decimal
    """
    if start_value <= 0 or years <= 0:
        return 0
    return (end_value / start_value) ** (1 / years) - 1


def format_currency(value: float) -> str:
    """Format a number as currency."""
    return f"${value:,.2f}"


def format_percentage(value: float, decimals: int = 2) -> str:
    """Format a decimal as percentage."""
    return f"{value * 100:.{decimals}f}%"


def is_market_open() -> bool:
    """
    Check if US stock market is currently open.
    Simple check - doesn't account for holidays.
    """
    now = datetime.now()
    
    # Check if weekend
    if now.weekday() >= 5:
        return False
    
    # Market hours: 9:30 AM - 4:00 PM ET
    # This is a simplified check
    market_open = now.replace(hour=9, minute=30, second=0, microsecond=0)
    market_close = now.replace(hour=16, minute=0, second=0, microsecond=0)
    
    return market_open <= now <= market_close


def get_trading_days(start_date: datetime, end_date: datetime) -> int:
    """
    Estimate number of trading days between two dates.
    
    Args:
        start_date: Start date
        end_date: End date
    
    Returns:
        Estimated number of trading days
    """
    total_days = (end_date - start_date).days
    # Rough estimate: ~252 trading days per 365 calendar days
    return int(total_days * (252 / 365))


class PerformanceTracker:
    """Track trading performance over time."""
    
    def __init__(self, initial_value: float):
        """
        Initialize the performance tracker.
        
        Args:
            initial_value: Starting portfolio value
        """
        self.initial_value = initial_value
        self.history = []
        self.trades = []
    
    def record_value(self, value: float, timestamp: Optional[datetime] = None):
        """Record a portfolio value."""
        if timestamp is None:
            timestamp = datetime.now()
        self.history.append({"timestamp": timestamp, "value": value})
    
    def record_trade(self, symbol: str, side: str, qty: float, 
                    price: float, timestamp: Optional[datetime] = None):
        """Record a trade."""
        if timestamp is None:
            timestamp = datetime.now()
        self.trades.append({
            "timestamp": timestamp,
            "symbol": symbol,
            "side": side,
            "qty": qty,
            "price": price,
            "value": qty * price
        })
    
    def get_total_return(self) -> float:
        """Get total return as a decimal."""
        if not self.history:
            return 0
        current_value = self.history[-1]["value"]
        return (current_value - self.initial_value) / self.initial_value
    
    def get_history_df(self) -> pd.DataFrame:
        """Get history as DataFrame."""
        return pd.DataFrame(self.history)
    
    def get_trades_df(self) -> pd.DataFrame:
        """Get trades as DataFrame."""
        return pd.DataFrame(self.trades)
    
    def get_summary(self) -> dict:
        """Get performance summary."""
        if not self.history:
            return {}
        
        df = self.get_history_df()
        df['value'] = df['value'].astype(float)
        
        current_value = df['value'].iloc[-1]
        
        return {
            "initial_value": self.initial_value,
            "current_value": current_value,
            "total_return": self.get_total_return(),
            "max_drawdown": calculate_max_drawdown(df['value']),
            "total_trades": len(self.trades),
            "start_date": df['timestamp'].iloc[0],
            "end_date": df['timestamp'].iloc[-1]
        }
