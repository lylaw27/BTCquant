"""
Base strategy class that all strategies should inherit from.
"""

from abc import ABC, abstractmethod
import pandas as pd
from typing import Optional, Dict, Any


class BaseStrategy(ABC):
    """Abstract base class for trading strategies."""
    
    def __init__(self, name: str = "BaseStrategy"):
        """
        Initialize the strategy.
        
        Args:
            name: Name of the strategy
        """
        self.name = name
        self.parameters: Dict[str, Any] = {}
    
    @abstractmethod
    def generate_signals(self, data: pd.DataFrame) -> pd.DataFrame:
        """
        Generate trading signals based on the data.
        
        Args:
            data: DataFrame with OHLCV data
        
        Returns:
            DataFrame with added signal column(s)
        """
        pass
    
    @abstractmethod
    def get_signal(self, data: pd.DataFrame) -> Optional[str]:
        """
        Get the current trading signal.
        
        Args:
            data: DataFrame with OHLCV data
        
        Returns:
            'buy', 'sell', or None
        """
        pass
    
    def calculate_position_size(self, portfolio_value: float, risk_per_trade: float,
                               entry_price: float, stop_loss_price: float) -> int:
        """
        Calculate position size based on risk management.
        
        Args:
            portfolio_value: Total portfolio value
            risk_per_trade: Fraction of portfolio to risk (e.g., 0.02 for 2%)
            entry_price: Entry price for the trade
            stop_loss_price: Stop loss price
        
        Returns:
            Number of shares to buy
        """
        if entry_price <= stop_loss_price:
            return 0
        
        risk_amount = portfolio_value * risk_per_trade
        risk_per_share = abs(entry_price - stop_loss_price)
        
        if risk_per_share == 0:
            return 0
        
        shares = int(risk_amount / risk_per_share)
        return max(shares, 0)
    
    def __repr__(self):
        return f"{self.name}(parameters={self.parameters})"
