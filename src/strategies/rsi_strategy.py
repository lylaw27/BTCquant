"""
RSI (Relative Strength Index) Mean Reversion Strategy.
"""

import pandas as pd
import numpy as np
from typing import Optional
from .base import BaseStrategy


class RSIStrategy(BaseStrategy):
    """
    RSI Mean Reversion Strategy.
    
    Generates buy signals when RSI is oversold (below lower threshold),
    and short signals when RSI is overbought (above upper threshold).
    
    Signal values:
        1 = Long (RSI < oversold, expecting bounce up)
       -1 = Short (RSI > overbought, expecting pullback)
        0 = Neutral (RSI in middle zone)
    
    The strategy maintains position until the opposite extreme is reached,
    or RSI returns to neutral zone (configurable).
    """
    
    def __init__(self, period: int = 14, oversold: float = 30, overbought: float = 70, 
                 allow_short: bool = True, exit_on_neutral: bool = False):
        """
        Initialize the RSI Strategy.
        
        Args:
            period: RSI calculation period
            oversold: Oversold threshold (buy/long signal)
            overbought: Overbought threshold (sell/short signal)
            allow_short: Whether to generate short signals (default: True)
            exit_on_neutral: Whether to exit position when RSI returns to neutral zone (default: False)
        """
        super().__init__(name="RSI Strategy")
        self.period = period
        self.oversold = oversold
        self.overbought = overbought
        self.allow_short = allow_short
        self.exit_on_neutral = exit_on_neutral
        self.neutral_low = 40  # Lower bound of neutral zone
        self.neutral_high = 60  # Upper bound of neutral zone
        self.parameters = {
            "period": period,
            "oversold": oversold,
            "overbought": overbought,
            "allow_short": allow_short,
            "exit_on_neutral": exit_on_neutral
        }
    
    def _calculate_rsi(self, prices: pd.Series) -> pd.Series:
        """Calculate RSI from price series."""
        delta = prices.diff()
        
        gain = delta.where(delta > 0, 0)
        loss = (-delta).where(delta < 0, 0)
        
        avg_gain = gain.rolling(window=self.period).mean()
        avg_loss = loss.rolling(window=self.period).mean()
        
        rs = avg_gain / avg_loss
        rsi = 100 - (100 / (1 + rs))
        
        return rsi
    
    def generate_signals(self, data: pd.DataFrame) -> pd.DataFrame:
        """
        Generate trading signals based on RSI with position tracking.
        
        Args:
            data: DataFrame with OHLCV data (must have 'close' column)
        
        Returns:
            DataFrame with added RSI and signal columns
            
        Signal values:
            1 = Long position
           -1 = Short position (if allow_short=True)
            0 = Flat/no position
        """
        df = data.copy()
        
        # Calculate RSI
        df['rsi'] = self._calculate_rsi(df['close'])
        
        # Initialize signal column
        df['signal'] = 0
        
        # Track position state through the data
        position = 0  # 0 = flat, 1 = long, -1 = short
        signals = []
        
        for i, row in df.iterrows():
            rsi = row['rsi']
            
            if pd.isna(rsi):
                signals.append(0)
                continue
            
            # Check for entry signals
            if rsi < self.oversold:
                # Oversold - go long
                position = 1
            elif rsi > self.overbought:
                # Overbought - go short (or exit long if shorting disabled)
                if self.allow_short:
                    position = -1
                else:
                    position = 0  # Just exit, don't short
            elif self.exit_on_neutral:
                # Exit on neutral zone
                if self.neutral_low <= rsi <= self.neutral_high:
                    position = 0
            
            signals.append(position)
        
        df['signal'] = signals
        
        return df
    
    def get_signal(self, data: pd.DataFrame) -> Optional[str]:
        """
        Get the current trading signal.
        
        Args:
            data: DataFrame with OHLCV data
        
        Returns:
            'buy' (go long), 'sell' (exit long), 'short' (go short), or None
        """
        if len(data) < self.period + 1:
            return None
        
        df = self.generate_signals(data)
        current_signal = df['signal'].iloc[-1]
        prev_signal = df['signal'].iloc[-2] if len(df) > 1 else 0
        
        # Detect signal changes
        if current_signal == 1 and prev_signal != 1:
            return 'buy'  # Enter long
        elif current_signal == -1 and prev_signal != -1:
            return 'short' if self.allow_short else 'sell'  # Enter short or just sell
        elif current_signal == 0 and prev_signal == 1:
            return 'sell'  # Exit long
        elif current_signal == 0 and prev_signal == -1:
            return 'cover'  # Exit short (buy to cover)
        
        return None
    
    def get_rsi_value(self, data: pd.DataFrame) -> Optional[float]:
        """
        Get the current RSI value.
        
        Args:
            data: DataFrame with OHLCV data
        
        Returns:
            Current RSI value or None
        """
        if len(data) < self.period + 1:
            return None
        
        df = self.generate_signals(data)
        return df['rsi'].iloc[-1]
