"""
Tests for trading strategies.
"""

import pytest
import pandas as pd
import numpy as np
from datetime import datetime, timedelta

import sys
sys.path.append('..')

from src.strategies.sma_crossover import SMACrossoverStrategy
from src.strategies.rsi_strategy import RSIStrategy


def create_sample_data(length: int = 100, trend: str = 'up') -> pd.DataFrame:
    """Create sample OHLCV data for testing."""
    dates = pd.date_range(end=datetime.now(), periods=length, freq='D')
    
    if trend == 'up':
        base_price = 100 + np.cumsum(np.random.randn(length) * 0.5 + 0.1)
    elif trend == 'down':
        base_price = 100 + np.cumsum(np.random.randn(length) * 0.5 - 0.1)
    else:
        base_price = 100 + np.cumsum(np.random.randn(length) * 0.5)
    
    data = pd.DataFrame({
        'open': base_price + np.random.randn(length) * 0.5,
        'high': base_price + abs(np.random.randn(length)) * 1,
        'low': base_price - abs(np.random.randn(length)) * 1,
        'close': base_price,
        'volume': np.random.randint(1000000, 10000000, length)
    }, index=dates)
    
    return data


class TestSMACrossoverStrategy:
    """Tests for SMA Crossover Strategy."""
    
    def test_initialization(self):
        """Test strategy initialization."""
        strategy = SMACrossoverStrategy(fast_period=10, slow_period=30)
        assert strategy.fast_period == 10
        assert strategy.slow_period == 30
        assert strategy.name == "SMA Crossover"
    
    def test_generate_signals(self):
        """Test signal generation."""
        strategy = SMACrossoverStrategy(fast_period=5, slow_period=10)
        data = create_sample_data(50)
        
        signals = strategy.generate_signals(data)
        
        assert 'sma_fast' in signals.columns
        assert 'sma_slow' in signals.columns
        assert 'signal' in signals.columns
        assert 'crossover' in signals.columns
    
    def test_get_signal_insufficient_data(self):
        """Test signal with insufficient data."""
        strategy = SMACrossoverStrategy(fast_period=10, slow_period=30)
        data = create_sample_data(20)  # Less than slow_period + 1
        
        signal = strategy.get_signal(data)
        assert signal is None
    
    def test_get_current_trend(self):
        """Test trend detection."""
        strategy = SMACrossoverStrategy(fast_period=5, slow_period=10)
        data = create_sample_data(50, trend='up')
        
        trend = strategy.get_current_trend(data)
        assert trend in ['bullish', 'bearish', 'neutral']


class TestRSIStrategy:
    """Tests for RSI Strategy."""
    
    def test_initialization(self):
        """Test strategy initialization."""
        strategy = RSIStrategy(period=14, oversold=30, overbought=70)
        assert strategy.period == 14
        assert strategy.oversold == 30
        assert strategy.overbought == 70
        assert strategy.name == "RSI Strategy"
    
    def test_generate_signals(self):
        """Test signal generation."""
        strategy = RSIStrategy(period=14)
        data = create_sample_data(50)
        
        signals = strategy.generate_signals(data)
        
        assert 'rsi' in signals.columns
        assert 'signal' in signals.columns
    
    def test_rsi_range(self):
        """Test that RSI values are within valid range."""
        strategy = RSIStrategy(period=14)
        data = create_sample_data(100)
        
        signals = strategy.generate_signals(data)
        valid_rsi = signals['rsi'].dropna()
        
        assert all(valid_rsi >= 0)
        assert all(valid_rsi <= 100)
    
    def test_get_rsi_value(self):
        """Test getting current RSI value."""
        strategy = RSIStrategy(period=14)
        data = create_sample_data(50)
        
        rsi = strategy.get_rsi_value(data)
        
        assert rsi is not None
        assert 0 <= rsi <= 100


class TestPositionSizing:
    """Tests for position sizing."""
    
    def test_calculate_position_size(self):
        """Test position size calculation."""
        strategy = SMACrossoverStrategy()
        
        # Test with typical values
        portfolio_value = 100000
        risk_per_trade = 0.02  # 2%
        entry_price = 150
        stop_loss_price = 145
        
        shares = strategy.calculate_position_size(
            portfolio_value, risk_per_trade, entry_price, stop_loss_price
        )
        
        # Risk = $2000, Risk per share = $5, Shares = 400
        assert shares == 400
    
    def test_position_size_invalid_stop_loss(self):
        """Test position sizing with invalid stop loss."""
        strategy = SMACrossoverStrategy()
        
        # Stop loss above entry price
        shares = strategy.calculate_position_size(
            portfolio_value=100000,
            risk_per_trade=0.02,
            entry_price=150,
            stop_loss_price=155  # Invalid
        )
        
        assert shares == 0


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
