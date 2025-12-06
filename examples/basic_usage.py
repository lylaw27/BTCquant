"""
Basic usage examples for the trading bot.
Run this file to see how to use the various components.
"""

import sys
sys.path.append('..')

from config import Config
from src.client import AlpacaClient
from src.strategies import SMACrossoverStrategy
from src.strategies.rsi_strategy import RSIStrategy


def example_account_info():
    """Example: Get account information."""
    print("\n" + "=" * 50)
    print("Example: Account Information")
    print("=" * 50)
    
    client = AlpacaClient()
    
    # Get account details
    account = client.get_account()
    print(f"Portfolio Value: ${float(account.portfolio_value):,.2f}")
    print(f"Buying Power: ${float(account.buying_power):,.2f}")
    print(f"Cash: ${float(account.cash):,.2f}")


def example_get_positions():
    """Example: Get current positions."""
    print("\n" + "=" * 50)
    print("Example: Current Positions")
    print("=" * 50)
    
    client = AlpacaClient()
    positions = client.get_positions()
    
    if not positions:
        print("No open positions")
    else:
        for pos in positions:
            print(f"{pos.symbol}: {pos.qty} shares @ ${float(pos.avg_entry_price):.2f}")
            print(f"  Current Value: ${float(pos.market_value):,.2f}")
            print(f"  P/L: ${float(pos.unrealized_pl):,.2f} ({float(pos.unrealized_plpc)*100:.2f}%)")


def example_get_historical_data():
    """Example: Get historical price data."""
    print("\n" + "=" * 50)
    print("Example: Historical Data")
    print("=" * 50)
    
    client = AlpacaClient()
    
    # Get daily bars for AAPL
    data = client.get_bars("AAPL", timeframe="1Day", limit=10)
    
    if data is not None:
        print("\nAAPL Last 10 Days:")
        print(data[['open', 'high', 'low', 'close', 'volume']].tail())
    else:
        print("No data available")


def example_sma_strategy():
    """Example: Use SMA Crossover strategy."""
    print("\n" + "=" * 50)
    print("Example: SMA Crossover Strategy")
    print("=" * 50)
    
    client = AlpacaClient()
    strategy = SMACrossoverStrategy(fast_period=10, slow_period=30)
    
    # Get data
    data = client.get_bars("AAPL", timeframe="1Day", limit=100)
    
    if data is not None:
        # Generate signals
        signals = strategy.generate_signals(data)
        print("\nLast 5 rows with signals:")
        print(signals[['close', 'sma_fast', 'sma_slow', 'signal']].tail())
        
        # Get current signal
        signal = strategy.get_signal(data)
        trend = strategy.get_current_trend(data)
        print(f"\nCurrent Signal: {signal}")
        print(f"Current Trend: {trend}")


def example_rsi_strategy():
    """Example: Use RSI strategy."""
    print("\n" + "=" * 50)
    print("Example: RSI Strategy")
    print("=" * 50)
    
    client = AlpacaClient()
    strategy = RSIStrategy(period=14, oversold=30, overbought=70)
    
    # Get data
    data = client.get_bars("AAPL", timeframe="1Day", limit=100)
    
    if data is not None:
        # Generate signals
        signals = strategy.generate_signals(data)
        print("\nLast 5 rows with RSI:")
        print(signals[['close', 'rsi', 'signal']].tail())
        
        # Get current RSI
        rsi = strategy.get_rsi_value(data)
        signal = strategy.get_signal(data)
        print(f"\nCurrent RSI: {rsi:.2f}")
        print(f"Current Signal: {signal}")


def example_submit_order():
    """Example: Submit a market order (commented out for safety)."""
    print("\n" + "=" * 50)
    print("Example: Submit Order")
    print("=" * 50)
    
    client = AlpacaClient()
    
    # UNCOMMENT TO ACTUALLY SUBMIT AN ORDER
    # Be careful - this will execute a real trade!
    
    # order = client.submit_market_order("AAPL", qty=1, side="buy")
    # print(f"Order submitted: {order.id}")
    
    print("Order submission example (commented out for safety)")
    print("Uncomment the code to submit a real order")


if __name__ == "__main__":
    # Make sure API keys are configured
    try:
        Config.validate()
        print(f"Using {'PAPER' if Config.is_paper_trading() else 'LIVE'} trading environment")
    except ValueError as e:
        print(f"Error: {e}")
        print("\nPlease set up your .env file with Alpaca API credentials:")
        print("1. Copy .env.example to .env")
        print("2. Add your API keys from https://app.alpaca.markets/")
        sys.exit(1)
    
    # Run examples
    example_account_info()
    example_get_positions()
    example_get_historical_data()
    example_sma_strategy()
    example_rsi_strategy()
    example_submit_order()
