"""
Simple Moving Average Crossover Strategy.
"""

import pandas as pd
from typing import Optional
from .base import BaseStrategy


class SMACrossoverStrategy(BaseStrategy):
    """
    SMA Crossover Strategy.
    
    Generates buy signals when fast SMA crosses above slow SMA,
    and sell/short signals when fast SMA crosses below slow SMA.
    
    Signal values:
        1 = Long (bullish - fast SMA > slow SMA)
       -1 = Short (bearish - fast SMA < slow SMA)
        0 = Neutral (no clear trend)
    """
    
    def __init__(self, fast_period: int = 10, slow_period: int = 30, allow_short: bool = True):
        """
        Initialize the SMA Crossover Strategy.
        
        Args:
            fast_period: Period for fast moving average
            slow_period: Period for slow moving average
            allow_short: Whether to generate short signals (default: True)
        """
        super().__init__(name="SMA Crossover")
        self.fast_period = fast_period
        self.slow_period = slow_period
        self.allow_short = allow_short
        self.parameters = {
            "fast_period": fast_period,
            "slow_period": slow_period,
            "allow_short": allow_short
        }
    
    def generate_signals(self, data: pd.DataFrame) -> pd.DataFrame:
        """
        Generate trading signals based on SMA crossover.
        
        Args:
            data: DataFrame with OHLCV data (must have 'close' column)
        
        Returns:
            DataFrame with added SMA and signal columns
            
        Signal values:
            1 = Long position (fast SMA > slow SMA)
           -1 = Short position (fast SMA < slow SMA) - only if allow_short=True
            0 = Flat/no position
        """
        df = data.copy()
        
        # Calculate SMAs
        df['sma_fast'] = df['close'].rolling(window=self.fast_period).mean()
        df['sma_slow'] = df['close'].rolling(window=self.slow_period).mean()
        
        # Generate signals
        df['signal'] = 0
        df.loc[df['sma_fast'] > df['sma_slow'], 'signal'] = 1  # Bullish - Go Long
        
        if self.allow_short:
            df.loc[df['sma_fast'] < df['sma_slow'], 'signal'] = -1  # Bearish - Go Short
        # If allow_short=False, bearish periods remain 0 (flat)
        
        # Generate crossover signals (for detecting signal changes)
        df['crossover'] = df['signal'].diff()
        
        return df
    
    def get_signal(self, data: pd.DataFrame) -> Optional[str]:
        """
        Get the current trading signal.
        
        Args:
            data: DataFrame with OHLCV data
        
        Returns:
            'buy', 'sell', or None
        """
        if len(data) < self.slow_period + 1:
            return None
        
        df = self.generate_signals(data)
        
        # Get the latest crossover signal
        latest_crossover = df['crossover'].iloc[-1]
        
        if latest_crossover == 2:  # Crossed above (from -1 to 1)
            return 'buy'
        elif latest_crossover == -2:  # Crossed below (from 1 to -1)
            return 'sell'
        
        return None
    
    def get_current_trend(self, data: pd.DataFrame) -> str:
        """
        Get the current trend direction.
        
        Args:
            data: DataFrame with OHLCV data
        
        Returns:
            'bullish', 'bearish', or 'neutral'
        """
        if len(data) < self.slow_period:
            return 'neutral'
        
        df = self.generate_signals(data)
        current_signal = df['signal'].iloc[-1]
        
        if current_signal == 1:
            return 'bullish'
        elif current_signal == -1:
            return 'bearish'
        
        return 'neutral'
