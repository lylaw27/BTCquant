"""
Example: How to use the backtesting module.
"""

import sys
sys.path.append('..')

from src.data_downloader import DataDownloader
from src.backtester import Backtester
from src.strategies.sma_crossover import SMACrossoverStrategy
from src.strategies.rsi_strategy import RSIStrategy


def example_download_data():
    """Example: Download historical data."""
    print("\n" + "=" * 50)
    print("Example: Download Data")
    print("=" * 50)
    
    downloader = DataDownloader()
    
    # Download crypto data (no API keys needed!)
    btc_data = downloader.download_crypto(
        symbol="BTC/USD",
        timeframe="1Day",
        days_back=180,
        save=True
    )
    
    print(f"\nDownloaded {len(btc_data)} bars of BTC/USD data")
    print("\nLast 5 rows:")
    print(btc_data.tail())
    
    return btc_data


def example_simple_backtest(data):
    """Example: Run a simple backtest."""
    print("\n" + "=" * 50)
    print("Example: Simple Backtest")
    print("=" * 50)
    
    # Create strategy
    strategy = SMACrossoverStrategy(fast_period=10, slow_period=30)
    
    # Create backtester
    backtester = Backtester(
        initial_capital=10000,  # $10,000 starting capital
        commission=0.001,       # 0.1% commission per trade
        slippage=0.0005,        # 0.05% slippage
        position_size=1.0,      # Use 100% of capital
        allow_short=False       # Long only
    )
    
    # Run backtest
    result = backtester.run(strategy, data)
    
    # Print summary
    print(result.summary())
    
    return result


def example_compare_strategies(data):
    """Example: Compare multiple strategies."""
    print("\n" + "=" * 50)
    print("Example: Compare Strategies")
    print("=" * 50)
    
    backtester = Backtester(
        initial_capital=10000,
        commission=0.001,
        position_size=1.0
    )
    
    strategies = [
        ("SMA 10/30", SMACrossoverStrategy(10, 30)),
        ("SMA 20/50", SMACrossoverStrategy(20, 50)),
        ("RSI 14", RSIStrategy(14, 30, 70)),
        ("RSI 7 (aggressive)", RSIStrategy(7, 25, 75)),
    ]
    
    print(f"\n{'Strategy':<25}{'Return %':<12}{'Sharpe':<10}{'Win Rate':<12}{'Trades':<8}")
    print("-" * 67)
    
    for name, strategy in strategies:
        result = backtester.run(strategy, data)
        print(f"{name:<25}{result.total_return_pct:<12.2f}{result.sharpe_ratio:<10.2f}"
              f"{result.win_rate:<12.1f}{result.total_trades:<8}")


def example_analyze_trades(data):
    """Example: Analyze individual trades."""
    print("\n" + "=" * 50)
    print("Example: Analyze Trades")
    print("=" * 50)
    
    strategy = SMACrossoverStrategy(fast_period=10, slow_period=30)
    backtester = Backtester(initial_capital=10000)
    result = backtester.run(strategy, data)
    
    print(f"\nTotal trades: {len(result.trades)}")
    print("\nTrade Details:")
    print("-" * 90)
    print(f"{'#':<4}{'Entry Date':<20}{'Exit Date':<20}{'Side':<8}{'P/L $':<12}{'P/L %':<10}")
    print("-" * 90)
    
    for i, trade in enumerate(result.trades[:10], 1):  # Show first 10 trades
        if trade.is_closed:
            print(f"{i:<4}{str(trade.entry_date)[:19]:<20}{str(trade.exit_date)[:19]:<20}"
                  f"{trade.side:<8}{trade.pnl:<12.2f}{trade.pnl_pct:<10.2f}")
    
    if len(result.trades) > 10:
        print(f"... and {len(result.trades) - 10} more trades")


def example_load_saved_data():
    """Example: Load previously saved data."""
    print("\n" + "=" * 50)
    print("Example: Load Saved Data")
    print("=" * 50)
    
    downloader = DataDownloader()
    
    # List available data files
    files = downloader.list_saved_data()
    print(f"\nAvailable data files: {files}")
    
    # Load data
    data = downloader.load_data("BTC/USD", "1Day")
    
    if data is not None:
        print(f"\nLoaded data shape: {data.shape}")
        print(data.tail())
    
    return data


if __name__ == "__main__":
    # Download data
    btc_data = example_download_data()
    
    if btc_data is not None and len(btc_data) > 0:
        # Run examples
        example_simple_backtest(btc_data)
        example_compare_strategies(btc_data)
        example_analyze_trades(btc_data)
        example_load_saved_data()
    else:
        print("No data available. Check your internet connection.")
