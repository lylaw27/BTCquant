"""
Backtesting engine for trading strategies.
"""

import pandas as pd
import numpy as np
from datetime import datetime
from typing import Optional, Dict, List, Tuple
from dataclasses import dataclass, field

from src.strategies.base import BaseStrategy


@dataclass
class Trade:
    """Represents a single trade."""
    entry_date: datetime
    entry_price: float
    side: str  # 'long' or 'short'
    size: float
    exit_date: Optional[datetime] = None
    exit_price: Optional[float] = None
    pnl: float = 0.0
    pnl_pct: float = 0.0
    
    @property
    def is_closed(self) -> bool:
        return self.exit_date is not None


@dataclass
class BacktestResult:
    """Results from a backtest run."""
    # Basic metrics
    initial_capital: float
    final_capital: float
    total_return: float
    total_return_pct: float
    
    # Trade statistics
    total_trades: int
    winning_trades: int
    losing_trades: int
    win_rate: float
    
    # Risk metrics
    max_drawdown: float
    max_drawdown_pct: float
    sharpe_ratio: float
    sortino_ratio: float
    
    # Average trade metrics
    avg_trade_pnl: float
    avg_winning_trade: float
    avg_losing_trade: float
    profit_factor: float
    
    # Time series
    equity_curve: pd.Series = field(default_factory=pd.Series)
    trades: List[Trade] = field(default_factory=list)
    
    def summary(self) -> str:
        """Return a formatted summary of results."""
        return f"""
========================================
           BACKTEST RESULTS
========================================
Initial Capital:     ${self.initial_capital:,.2f}
Final Capital:       ${self.final_capital:,.2f}
Total Return:        ${self.total_return:,.2f} ({self.total_return_pct:.2f}%)

TRADE STATISTICS
----------------
Total Trades:        {self.total_trades}
Winning Trades:      {self.winning_trades}
Losing Trades:       {self.losing_trades}
Win Rate:            {self.win_rate:.2f}%

RISK METRICS
------------
Max Drawdown:        ${self.max_drawdown:,.2f} ({self.max_drawdown_pct:.2f}%)
Sharpe Ratio:        {self.sharpe_ratio:.2f}
Sortino Ratio:       {self.sortino_ratio:.2f}

TRADE METRICS
-------------
Avg Trade P/L:       ${self.avg_trade_pnl:,.2f}
Avg Winning Trade:   ${self.avg_winning_trade:,.2f}
Avg Losing Trade:    ${self.avg_losing_trade:,.2f}
Profit Factor:       {self.profit_factor:.2f}
========================================
"""


class Backtester:
    """
    Backtesting engine for evaluating trading strategies.
    
    Supports:
    - Long-only or long/short strategies
    - Commission and slippage
    - Position sizing
    - Detailed trade tracking
    """
    
    def __init__(
        self,
        initial_capital: float = 100000,
        commission: float = 0.001,  # 0.1% per trade
        slippage: float = 0.0005,   # 0.05% slippage
        position_size: float = 1.0,  # Fraction of capital per trade
        allow_short: bool = False
    ):
        """
        Initialize the backtester.
        
        Args:
            initial_capital: Starting capital
            commission: Commission rate per trade (as decimal)
            slippage: Slippage rate per trade (as decimal)
            position_size: Fraction of capital to use per trade
            allow_short: Whether to allow short positions
        """
        self.initial_capital = initial_capital
        self.commission = commission
        self.slippage = slippage
        self.position_size = position_size
        self.allow_short = allow_short
    
    def run(
        self,
        strategy: BaseStrategy,
        data: pd.DataFrame,
        price_col: str = 'close'
    ) -> BacktestResult:
        """
        Run a backtest on historical data.
        
        Args:
            strategy: Trading strategy to test
            data: DataFrame with OHLCV data
            price_col: Column to use for trade prices
        
        Returns:
            BacktestResult with performance metrics
        """
        # Generate signals
        signals_df = strategy.generate_signals(data)
        
        # Initialize tracking variables
        capital = self.initial_capital
        position = 0  # Current position: positive for long, negative for short
        entry_price = 0
        entry_date = None
        
        trades: List[Trade] = []
        equity_curve = []
        
        # Iterate through data
        for i in range(1, len(signals_df)):
            current_date = signals_df.index[i]
            current_price = signals_df[price_col].iloc[i]
            signal = signals_df['signal'].iloc[i]
            prev_signal = signals_df['signal'].iloc[i-1]
            
            # Check for signal change (crossover)
            signal_changed = signal != prev_signal
            
            # Calculate current equity
            if position > 0:  # Long position
                unrealized_pnl = (current_price - entry_price) * position
                current_equity = capital + unrealized_pnl
            elif position < 0:  # Short position
                unrealized_pnl = (entry_price - current_price) * abs(position)
                current_equity = capital + unrealized_pnl
            else:
                current_equity = capital
            
            equity_curve.append({'date': current_date, 'equity': current_equity})
            
            # Trading logic
            if signal_changed:
                # Close existing position
                if position != 0:
                    exit_price = current_price * (1 - self.slippage if position > 0 else 1 + self.slippage)
                    
                    if position > 0:  # Closing long
                        pnl = (exit_price - entry_price) * position
                    else:  # Closing short
                        pnl = (entry_price - exit_price) * abs(position)
                    
                    # Apply commission
                    pnl -= abs(position) * exit_price * self.commission
                    
                    # Record trade
                    trades[-1].exit_date = current_date
                    trades[-1].exit_price = exit_price
                    trades[-1].pnl = pnl
                    trades[-1].pnl_pct = (pnl / (entry_price * abs(position))) * 100
                    
                    capital += pnl
                    position = 0
                
                # Open new position
                if signal == 1:  # Buy signal - go long
                    entry_price = current_price * (1 + self.slippage)
                    position_value = capital * self.position_size
                    position = position_value / entry_price
                    entry_date = current_date
                    
                    # Apply commission
                    capital -= position * entry_price * self.commission
                    
                    trades.append(Trade(
                        entry_date=entry_date,
                        entry_price=entry_price,
                        side='long',
                        size=position
                    ))
                
                elif signal == -1 and self.allow_short:  # Sell signal - go short
                    entry_price = current_price * (1 - self.slippage)
                    position_value = capital * self.position_size
                    position = -position_value / entry_price
                    entry_date = current_date
                    
                    # Apply commission
                    capital -= abs(position) * entry_price * self.commission
                    
                    trades.append(Trade(
                        entry_date=entry_date,
                        entry_price=entry_price,
                        side='short',
                        size=abs(position)
                    ))
        
        # Close any remaining position at the end
        if position != 0:
            final_price = signals_df[price_col].iloc[-1]
            exit_price = final_price * (1 - self.slippage if position > 0 else 1 + self.slippage)
            
            if position > 0:
                pnl = (exit_price - entry_price) * position
            else:
                pnl = (entry_price - exit_price) * abs(position)
            
            pnl -= abs(position) * exit_price * self.commission
            
            if trades:
                trades[-1].exit_date = signals_df.index[-1]
                trades[-1].exit_price = exit_price
                trades[-1].pnl = pnl
                trades[-1].pnl_pct = (pnl / (entry_price * abs(position))) * 100
            
            capital += pnl
        
        # Create equity curve DataFrame
        equity_df = pd.DataFrame(equity_curve).set_index('date')
        
        # Calculate metrics
        return self._calculate_metrics(capital, equity_df, trades)
    
    def _calculate_metrics(
        self,
        final_capital: float,
        equity_curve: pd.DataFrame,
        trades: List[Trade]
    ) -> BacktestResult:
        """Calculate performance metrics."""
        
        # Basic returns
        total_return = final_capital - self.initial_capital
        total_return_pct = (total_return / self.initial_capital) * 100
        
        # Trade statistics
        closed_trades = [t for t in trades if t.is_closed]
        total_trades = len(closed_trades)
        
        if total_trades > 0:
            winning_trades = len([t for t in closed_trades if t.pnl > 0])
            losing_trades = len([t for t in closed_trades if t.pnl <= 0])
            win_rate = (winning_trades / total_trades) * 100
            
            # P/L statistics
            pnls = [t.pnl for t in closed_trades]
            avg_trade_pnl = np.mean(pnls)
            
            winning_pnls = [t.pnl for t in closed_trades if t.pnl > 0]
            losing_pnls = [t.pnl for t in closed_trades if t.pnl <= 0]
            
            avg_winning_trade = np.mean(winning_pnls) if winning_pnls else 0
            avg_losing_trade = np.mean(losing_pnls) if losing_pnls else 0
            
            gross_profit = sum(winning_pnls) if winning_pnls else 0
            gross_loss = abs(sum(losing_pnls)) if losing_pnls else 1
            profit_factor = gross_profit / gross_loss if gross_loss > 0 else float('inf')
        else:
            winning_trades = 0
            losing_trades = 0
            win_rate = 0
            avg_trade_pnl = 0
            avg_winning_trade = 0
            avg_losing_trade = 0
            profit_factor = 0
        
        # Drawdown calculation
        if len(equity_curve) > 0:
            equity = equity_curve['equity']
            rolling_max = equity.cummax()
            drawdown = equity - rolling_max
            max_drawdown = drawdown.min()
            max_drawdown_pct = (max_drawdown / rolling_max[drawdown.idxmin()]) * 100 if max_drawdown < 0 else 0
            
            # Returns for Sharpe/Sortino
            returns = equity.pct_change().dropna()
            
            if len(returns) > 0 and returns.std() > 0:
                # Annualized Sharpe (assuming daily data)
                sharpe_ratio = np.sqrt(252) * returns.mean() / returns.std()
                
                # Sortino (downside deviation)
                downside_returns = returns[returns < 0]
                if len(downside_returns) > 0 and downside_returns.std() > 0:
                    sortino_ratio = np.sqrt(252) * returns.mean() / downside_returns.std()
                else:
                    sortino_ratio = float('inf') if returns.mean() > 0 else 0
            else:
                sharpe_ratio = 0
                sortino_ratio = 0
        else:
            max_drawdown = 0
            max_drawdown_pct = 0
            sharpe_ratio = 0
            sortino_ratio = 0
        
        return BacktestResult(
            initial_capital=self.initial_capital,
            final_capital=final_capital,
            total_return=total_return,
            total_return_pct=total_return_pct,
            total_trades=total_trades,
            winning_trades=winning_trades,
            losing_trades=losing_trades,
            win_rate=win_rate,
            max_drawdown=abs(max_drawdown),
            max_drawdown_pct=abs(max_drawdown_pct),
            sharpe_ratio=sharpe_ratio,
            sortino_ratio=sortino_ratio,
            avg_trade_pnl=avg_trade_pnl,
            avg_winning_trade=avg_winning_trade,
            avg_losing_trade=avg_losing_trade,
            profit_factor=profit_factor,
            equity_curve=equity_curve['equity'] if len(equity_curve) > 0 else pd.Series(),
            trades=trades
        )
    
    def plot_results(self, result: BacktestResult, title: str = "Backtest Results", price_data: pd.DataFrame = None):
        """
        Plot backtest results.
        
        Args:
            result: BacktestResult object
            title: Plot title
            price_data: DataFrame with OHLCV data for candlestick chart
        """
        import matplotlib.pyplot as plt
        import matplotlib.dates as mdates
        from matplotlib.patches import Rectangle
        
        # Determine layout based on whether we have price data
        if price_data is not None:
            fig = plt.figure(figsize=(16, 14))
            gs = fig.add_gridspec(3, 2, height_ratios=[1.5, 1, 1], hspace=0.3, wspace=0.25)
            ax_candle = fig.add_subplot(gs[0, :])  # Candlestick spans full width
            ax1 = fig.add_subplot(gs[1, 0])  # Equity curve
            ax2 = fig.add_subplot(gs[1, 1])  # Drawdown
            ax3 = fig.add_subplot(gs[2, 0])  # Trade P/L
            ax4 = fig.add_subplot(gs[2, 1])  # Summary stats
        else:
            fig, axes = plt.subplots(2, 2, figsize=(14, 10))
            ax1 = axes[0, 0]
            ax2 = axes[0, 1]
            ax3 = axes[1, 0]
            ax4 = axes[1, 1]
        
        fig.suptitle(title, fontsize=14, fontweight='bold')
        
        # 0. Candlestick Chart with Trade Markers (if price data provided)
        if price_data is not None:
            df = price_data.copy()
            df = df.reset_index()
            
            # Determine the date column name
            date_col = None
            for col in ['datetime', 'timestamp', 'date', 'index']:
                if col in df.columns:
                    date_col = col
                    break
            if date_col is None:
                date_col = df.columns[0]
            
            df['date_num'] = mdates.date2num(pd.to_datetime(df[date_col]))
            
            # Plot candlesticks
            width = 0.6
            up = df[df['close'] >= df['open']]
            down = df[df['close'] < df['open']]
            
            # Up candles (green)
            ax_candle.bar(up['date_num'], up['close'] - up['open'], width, 
                         bottom=up['open'], color='green', alpha=0.8)
            ax_candle.bar(up['date_num'], up['high'] - up['close'], width/5, 
                         bottom=up['close'], color='green', alpha=0.8)
            ax_candle.bar(up['date_num'], up['low'] - up['open'], width/5, 
                         bottom=up['open'], color='green', alpha=0.8)
            
            # Down candles (red)
            ax_candle.bar(down['date_num'], down['close'] - down['open'], width, 
                         bottom=down['open'], color='red', alpha=0.8)
            ax_candle.bar(down['date_num'], down['high'] - down['open'], width/5, 
                         bottom=down['open'], color='red', alpha=0.8)
            ax_candle.bar(down['date_num'], down['low'] - down['close'], width/5, 
                         bottom=down['close'], color='red', alpha=0.8)
            
            # Plot buy/sell markers from trades
            if result.trades:
                buy_dates = []
                buy_prices = []
                sell_dates = []
                sell_prices = []
                
                for trade in result.trades:
                    # Entry (buy for long, sell for short)
                    if trade.side == 'long':
                        buy_dates.append(mdates.date2num(trade.entry_date))
                        buy_prices.append(trade.entry_price)
                    else:
                        sell_dates.append(mdates.date2num(trade.entry_date))
                        sell_prices.append(trade.entry_price)
                    
                    # Exit
                    if trade.is_closed and trade.exit_date is not None:
                        if trade.side == 'long':
                            sell_dates.append(mdates.date2num(trade.exit_date))
                            sell_prices.append(trade.exit_price)
                        else:
                            buy_dates.append(mdates.date2num(trade.exit_date))
                            buy_prices.append(trade.exit_price)
                
                # Plot markers
                if buy_dates:
                    ax_candle.scatter(buy_dates, buy_prices, marker='^', color='lime', 
                                     s=150, edgecolors='darkgreen', linewidths=1.5, 
                                     zorder=5, label='Buy')
                if sell_dates:
                    ax_candle.scatter(sell_dates, sell_prices, marker='v', color='red', 
                                     s=150, edgecolors='darkred', linewidths=1.5, 
                                     zorder=5, label='Sell')
                
                ax_candle.legend(loc='upper left')
            
            ax_candle.set_title('Price Chart with Trade Signals')
            ax_candle.set_xlabel('Date')
            ax_candle.set_ylabel('Price ($)')
            ax_candle.xaxis.set_major_formatter(mdates.DateFormatter('%Y-%m-%d'))
            ax_candle.xaxis.set_major_locator(mdates.AutoDateLocator())
            plt.setp(ax_candle.xaxis.get_majorticklabels(), rotation=45, ha='right')
            ax_candle.grid(True, alpha=0.3)
        
        # 1. Equity Curve
        result.equity_curve.plot(ax=ax1, color='blue', linewidth=1.5)
        ax1.axhline(y=self.initial_capital, color='gray', linestyle='--', alpha=0.7)
        ax1.set_title('Equity Curve')
        ax1.set_xlabel('Date')
        ax1.set_ylabel('Portfolio Value ($)')
        ax1.grid(True, alpha=0.3)
        
        # 2. Drawdown
        equity = result.equity_curve
        rolling_max = equity.cummax()
        drawdown = (equity - rolling_max) / rolling_max * 100
        drawdown.plot(ax=ax2, color='red', linewidth=1.5)
        ax2.fill_between(drawdown.index, drawdown.values, 0, color='red', alpha=0.3)
        ax2.set_title('Drawdown')
        ax2.set_xlabel('Date')
        ax2.set_ylabel('Drawdown (%)')
        ax2.grid(True, alpha=0.3)
        
        # 3. Trade P/L Distribution
        if result.trades:
            pnls = [t.pnl for t in result.trades if t.is_closed]
            colors = ['green' if p > 0 else 'red' for p in pnls]
            ax3.bar(range(len(pnls)), pnls, color=colors, alpha=0.7)
            ax3.axhline(y=0, color='black', linewidth=0.5)
            ax3.set_title('Trade P/L')
            ax3.set_xlabel('Trade #')
            ax3.set_ylabel('P/L ($)')
        ax3.grid(True, alpha=0.3)
        
        # 4. Summary Statistics
        ax4.axis('off')
        
        stats_text = f"""
        Performance Summary
        ─────────────────────────────
        Total Return:     ${result.total_return:,.2f} ({result.total_return_pct:.1f}%)
        Win Rate:         {result.win_rate:.1f}%
        Total Trades:     {result.total_trades}
        
        Risk Metrics
        ─────────────────────────────
        Max Drawdown:     {result.max_drawdown_pct:.1f}%
        Sharpe Ratio:     {result.sharpe_ratio:.2f}
        Sortino Ratio:    {result.sortino_ratio:.2f}
        Profit Factor:    {result.profit_factor:.2f}
        
        Trade Statistics
        ─────────────────────────────
        Avg Trade:        ${result.avg_trade_pnl:,.2f}
        Avg Winner:       ${result.avg_winning_trade:,.2f}
        Avg Loser:        ${result.avg_losing_trade:,.2f}
        """
        
        ax4.text(0.1, 0.9, stats_text, transform=ax4.transAxes, fontsize=11,
                verticalalignment='top', fontfamily='monospace',
                bbox=dict(boxstyle='round', facecolor='wheat', alpha=0.5))
        
        plt.subplots_adjust(top=0.93, hspace=0.35, wspace=0.25)
        
        # Generate unique filename based on title
        safe_title = title.replace(" ", "_").replace("/", "_").replace("(", "").replace(")", "").replace(",", "")
        filename = f'data/backtest_{safe_title}.png'
        plt.savefig(filename, dpi=150, bbox_inches='tight')
        plt.show()
        print(f"\nPlot saved to {filename}")
        
        # Generate interactive candlestick chart if price data provided
        if price_data is not None:
            self.plot_interactive_chart(result, price_data, title)
    
    def plot_interactive_chart(self, result: BacktestResult, price_data: pd.DataFrame, title: str = "Interactive Chart"):
        """
        Create an interactive candlestick chart with trade markers using Plotly.
        Supports zooming, panning, and hover information.
        
        Args:
            result: BacktestResult object
            price_data: DataFrame with OHLCV data
            title: Chart title
        """
        import plotly.graph_objects as go
        from plotly.subplots import make_subplots
        
        df = price_data.copy()
        df = df.reset_index()
        
        # Determine the date column name
        date_col = None
        for col in ['datetime', 'timestamp', 'date', 'index']:
            if col in df.columns:
                date_col = col
                break
        if date_col is None:
            date_col = df.columns[0]
        
        df['date'] = pd.to_datetime(df[date_col])
        
        # Create subplots: candlestick + volume, equity curve, drawdown
        fig = make_subplots(
            rows=3, cols=1,
            shared_xaxes=True,
            vertical_spacing=0.05,
            row_heights=[0.5, 0.25, 0.25],
            subplot_titles=('Price Chart with Trade Signals', 'Equity Curve', 'Drawdown %')
        )
        
        # 1. Candlestick chart
        fig.add_trace(
            go.Candlestick(
                x=df['date'],
                open=df['open'],
                high=df['high'],
                low=df['low'],
                close=df['close'],
                name='Price',
                increasing_line_color='green',
                decreasing_line_color='red',
                increasing_fillcolor='green',
                decreasing_fillcolor='red'
            ),
            row=1, col=1
        )
        
        # Add buy/sell markers
        if result.trades:
            buy_dates = []
            buy_prices = []
            buy_texts = []
            sell_dates = []
            sell_prices = []
            sell_texts = []
            
            for i, trade in enumerate(result.trades):
                # Entry
                if trade.side == 'long':
                    buy_dates.append(trade.entry_date)
                    buy_prices.append(trade.entry_price)
                    buy_texts.append(f"BUY #{i+1}<br>Price: ${trade.entry_price:,.2f}")
                else:
                    sell_dates.append(trade.entry_date)
                    sell_prices.append(trade.entry_price)
                    sell_texts.append(f"SHORT #{i+1}<br>Price: ${trade.entry_price:,.2f}")
                
                # Exit
                if trade.is_closed and trade.exit_date is not None:
                    pnl_text = f"P/L: ${trade.pnl:,.2f} ({trade.pnl_pct:.1f}%)"
                    if trade.side == 'long':
                        sell_dates.append(trade.exit_date)
                        sell_prices.append(trade.exit_price)
                        sell_texts.append(f"SELL #{i+1}<br>Price: ${trade.exit_price:,.2f}<br>{pnl_text}")
                    else:
                        buy_dates.append(trade.exit_date)
                        buy_prices.append(trade.exit_price)
                        buy_texts.append(f"COVER #{i+1}<br>Price: ${trade.exit_price:,.2f}<br>{pnl_text}")
            
            # Buy markers
            if buy_dates:
                fig.add_trace(
                    go.Scatter(
                        x=buy_dates,
                        y=buy_prices,
                        mode='markers',
                        marker=dict(
                            symbol='triangle-up',
                            size=15,
                            color='lime',
                            line=dict(color='darkgreen', width=2)
                        ),
                        name='Buy',
                        text=buy_texts,
                        hoverinfo='text+x'
                    ),
                    row=1, col=1
                )
            
            # Sell markers
            if sell_dates:
                fig.add_trace(
                    go.Scatter(
                        x=sell_dates,
                        y=sell_prices,
                        mode='markers',
                        marker=dict(
                            symbol='triangle-down',
                            size=15,
                            color='red',
                            line=dict(color='darkred', width=2)
                        ),
                        name='Sell',
                        text=sell_texts,
                        hoverinfo='text+x'
                    ),
                    row=1, col=1
                )
        
        # 2. Equity Curve
        fig.add_trace(
            go.Scatter(
                x=result.equity_curve.index,
                y=result.equity_curve.values,
                mode='lines',
                name='Equity',
                line=dict(color='blue', width=2),
                hovertemplate='Date: %{x}<br>Equity: $%{y:,.2f}<extra></extra>'
            ),
            row=2, col=1
        )
        
        # Add initial capital line
        fig.add_hline(
            y=self.initial_capital,
            line_dash="dash",
            line_color="gray",
            annotation_text=f"Initial: ${self.initial_capital:,}",
            row=2, col=1
        )
        
        # 3. Drawdown
        equity = result.equity_curve
        rolling_max = equity.cummax()
        drawdown = (equity - rolling_max) / rolling_max * 100
        
        fig.add_trace(
            go.Scatter(
                x=drawdown.index,
                y=drawdown.values,
                mode='lines',
                name='Drawdown',
                line=dict(color='red', width=2),
                fill='tozeroy',
                fillcolor='rgba(255,0,0,0.2)',
                hovertemplate='Date: %{x}<br>Drawdown: %{y:.2f}%<extra></extra>'
            ),
            row=3, col=1
        )
        
        # Update layout
        fig.update_layout(
            title=dict(
                text=f"{title}<br><sub>Total Return: ${result.total_return:,.2f} ({result.total_return_pct:.1f}%) | "
                     f"Win Rate: {result.win_rate:.1f}% | Sharpe: {result.sharpe_ratio:.2f} | "
                     f"Max DD: {result.max_drawdown_pct:.1f}%</sub>",
                font=dict(size=16)
            ),
            height=900,
            showlegend=True,
            legend=dict(
                yanchor="top",
                y=0.99,
                xanchor="left",
                x=0.01,
                bgcolor="rgba(255,255,255,0.8)"
            ),
            hovermode='x unified',
            xaxis_rangeslider_visible=False,
            
            # Enable zoom and pan
            dragmode='zoom',  # Default to zoom mode
        )
        
        # Update y-axes
        fig.update_yaxes(title_text="Price ($)", row=1, col=1)
        fig.update_yaxes(title_text="Equity ($)", row=2, col=1)
        fig.update_yaxes(title_text="Drawdown (%)", row=3, col=1)
        
        # Update x-axis for the bottom chart
        fig.update_xaxes(title_text="Date", row=3, col=1)
        
        # Add range selector buttons
        fig.update_xaxes(
            rangeselector=dict(
                buttons=list([
                    dict(count=1, label="1M", step="month", stepmode="backward"),
                    dict(count=3, label="3M", step="month", stepmode="backward"),
                    dict(count=6, label="6M", step="month", stepmode="backward"),
                    dict(count=1, label="YTD", step="year", stepmode="todate"),
                    dict(count=1, label="1Y", step="year", stepmode="backward"),
                    dict(step="all", label="All")
                ]),
                bgcolor="lightgray",
                activecolor="gray"
            ),
            row=1, col=1
        )
        
        # Add modebar buttons for zoom/pan
        config = {
            'scrollZoom': True,  # Enable scroll to zoom
            'displayModeBar': True,
            'modeBarButtonsToAdd': ['drawline', 'drawopenpath', 'eraseshape'],
            'modeBarButtonsToRemove': ['lasso2d', 'select2d'],
            'displaylogo': False
        }
        
        # Save interactive HTML
        safe_title = title.replace(" ", "_").replace("/", "_").replace("(", "").replace(")", "").replace(",", "")
        html_filename = f'data/backtest_{safe_title}_interactive.html'
        fig.write_html(html_filename, config=config)
        print(f"Interactive chart saved to {html_filename}")
        
        # Show the interactive chart
        fig.show(config=config)
