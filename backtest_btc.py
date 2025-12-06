"""
Backtest trading strategies on BTC/USD data.
"""

import sys
from datetime import datetime, timedelta

from src.data_downloader import DataDownloader
from src.backtester import Backtester
from src.strategies.sma_crossover import SMACrossoverStrategy
from src.strategies.rsi_strategy import RSIStrategy


def main():
    """Run backtest on BTC/USD."""
    print("=" * 60)
    print("BTC/USD BACKTEST")
    print("=" * 60)
    
    # Initialize data downloader
    downloader = DataDownloader()
    
    # Download BTC/USD data (1 year of daily data)
    print("\n1. Downloading BTC/USD data...")
    btc_data = downloader.download_crypto(
        symbol="BTC/USD",
        timeframe="1day",
        days_back=365,
        save=True
    )
    
    if btc_data.empty:
        print("Failed to download data. Exiting.")
        return
    
    print(f"\nData range: {btc_data.index[0]} to {btc_data.index[-1]}")
    print(f"Total bars: {len(btc_data)}")
    print(f"\nData sample:")
    print(btc_data.tail())
    
    # Initialize backtester (Long only)
    backtester_long = Backtester(
        initial_capital=100000,
        commission=0.001,      # 0.1% commission
        slippage=0.0005,       # 0.05% slippage
        position_size=0.95,    # Use 95% of capital per trade
        allow_short=False      # Long only
    )
    
    # Initialize backtester (Long + Short)
    backtester_short = Backtester(
        initial_capital=100000,
        commission=0.001,
        slippage=0.0005,
        position_size=0.95,
        allow_short=True       # Enable shorting
    )
    
    # Test SMA Crossover Strategy (Long Only)
    print("\n" + "=" * 60)
    print("2. Testing SMA Crossover Strategy (10/30) - LONG ONLY")
    print("=" * 60)
    
    sma_strategy = SMACrossoverStrategy(fast_period=10, slow_period=30, allow_short=False)
    sma_result = backtester_long.run(sma_strategy, btc_data)
    print(sma_result.summary())
    
    try:
        backtester_long.plot_results(sma_result, title="BTC/USD - SMA Crossover (10/30) Long Only", price_data=btc_data)
    except Exception as e:
        print(f"Could not generate plot: {e}")
    
    # Test SMA Crossover Strategy (Long + Short)
    print("\n" + "=" * 60)
    print("3. Testing SMA Crossover Strategy (10/30) - LONG + SHORT")
    print("=" * 60)
    
    sma_strategy_short = SMACrossoverStrategy(fast_period=10, slow_period=30, allow_short=True)
    sma_short_result = backtester_short.run(sma_strategy_short, btc_data)
    print(sma_short_result.summary())
    
    try:
        backtester_short.plot_results(sma_short_result, title="BTC/USD - SMA Crossover (10/30) Long+Short", price_data=btc_data)
    except Exception as e:
        print(f"Could not generate plot: {e}")
    
    # Test RSI Strategy (Long Only)
    print("\n" + "=" * 60)
    print("4. Testing RSI Strategy (14, 30/70) - LONG ONLY")
    print("=" * 60)
    
    rsi_strategy = RSIStrategy(period=14, oversold=30, overbought=70, allow_short=False)
    rsi_result = backtester_long.run(rsi_strategy, btc_data)
    print(rsi_result.summary())
    
    try:
        backtester_long.plot_results(rsi_result, title="BTC/USD - RSI Strategy (14, 30/70) Long Only", price_data=btc_data)
    except Exception as e:
        print(f"Could not generate plot: {e}")
    
    # Test RSI Strategy (Long + Short)
    print("\n" + "=" * 60)
    print("5. Testing RSI Strategy (14, 30/70) - LONG + SHORT")
    print("=" * 60)
    
    rsi_strategy_short = RSIStrategy(period=14, oversold=30, overbought=70, allow_short=True)
    rsi_short_result = backtester_short.run(rsi_strategy_short, btc_data)
    print(rsi_short_result.summary())
    
    try:
        backtester_short.plot_results(rsi_short_result, title="BTC/USD - RSI Strategy (14, 30/70) Long+Short", price_data=btc_data)
    except Exception as e:
        print(f"Could not generate plot: {e}")
    
    # Test different SMA parameters
    print("\n" + "=" * 60)
    print("6. Parameter Optimization - SMA Crossover (Long Only)")
    print("=" * 60)
    
    best_return = float('-inf')
    best_params = None
    
    param_results = []
    
    for fast in [5, 10, 15, 20]:
        for slow in [20, 30, 40, 50]:
            if fast >= slow:
                continue
            
            strategy = SMACrossoverStrategy(fast_period=fast, slow_period=slow, allow_short=False)
            result = backtester_long.run(strategy, btc_data)
            
            param_results.append({
                'fast': fast,
                'slow': slow,
                'return_pct': result.total_return_pct,
                'sharpe': result.sharpe_ratio,
                'win_rate': result.win_rate,
                'trades': result.total_trades
            })
            
            if result.total_return_pct > best_return:
                best_return = result.total_return_pct
                best_params = (fast, slow)
    
    # Sort by return
    param_results.sort(key=lambda x: x['return_pct'], reverse=True)
    
    print("\nTop 5 Parameter Combinations:")
    print("-" * 70)
    print(f"{'Fast':<8}{'Slow':<8}{'Return %':<12}{'Sharpe':<10}{'Win Rate':<12}{'Trades':<8}")
    print("-" * 70)
    
    for p in param_results[:5]:
        print(f"{p['fast']:<8}{p['slow']:<8}{p['return_pct']:<12.2f}{p['sharpe']:<10.2f}{p['win_rate']:<12.1f}{p['trades']:<8}")
    
    print(f"\nBest parameters: Fast={best_params[0]}, Slow={best_params[1]}")
    
    # Run best strategy and plot
    print("\n" + "=" * 60)
    print("7. Running Best Strategy and Generating Plot")
    print("=" * 60)
    
    best_strategy = SMACrossoverStrategy(fast_period=best_params[0], slow_period=best_params[1], allow_short=False)
    best_result = backtester_long.run(best_strategy, btc_data)
    
    try:
        backtester_long.plot_results(
            best_result, 
            title=f"BTC/USD - SMA Crossover ({best_params[0]}/{best_params[1]})",
            price_data=btc_data
        )
    except Exception as e:
        print(f"Could not generate plot: {e}")
        print("(This might happen in non-GUI environments)")
    
    # Compare with buy and hold
    print("\n" + "=" * 60)
    print("8. Comparison Summary")
    print("=" * 60)
    
    buy_hold_return = (btc_data['close'].iloc[-1] / btc_data['close'].iloc[0] - 1) * 100
    
    print(f"\n{'Strategy':<40}{'Return %':<15}{'Sharpe':<10}")
    print("-" * 65)
    print(f"{'Buy & Hold':<40}{buy_hold_return:<15.2f}{'N/A':<10}")
    print(f"{'SMA (10/30) Long Only':<40}{sma_result.total_return_pct:<15.2f}{sma_result.sharpe_ratio:<10.2f}")
    print(f"{'SMA (10/30) Long+Short':<40}{sma_short_result.total_return_pct:<15.2f}{sma_short_result.sharpe_ratio:<10.2f}")
    print(f"{'RSI (14) Long Only':<40}{rsi_result.total_return_pct:<15.2f}{rsi_result.sharpe_ratio:<10.2f}")
    print(f"{'RSI (14) Long+Short':<40}{rsi_short_result.total_return_pct:<15.2f}{rsi_short_result.sharpe_ratio:<10.2f}")
    print(f"{'Best SMA ({best_params[0]}/{best_params[1]}) Long Only':<40}{best_result.total_return_pct:<15.2f}{best_result.sharpe_ratio:<10.2f}")
    
    print("\n" + "=" * 60)
    print("Backtest Complete!")
    print("=" * 60)


if __name__ == "__main__":
    main()
