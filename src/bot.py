"""
Main trading bot class that orchestrates trading operations.
"""

import logging
from datetime import datetime
from typing import List, Optional, Dict

from src.client import AlpacaClient
from src.strategies.base import BaseStrategy
from config import Config

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


class TradingBot:
    """Main trading bot class."""
    
    def __init__(self, strategy: BaseStrategy, symbols: List[str] = None):
        """
        Initialize the trading bot.
        
        Args:
            strategy: Trading strategy to use
            symbols: List of symbols to trade
        """
        self.client = AlpacaClient()
        self.strategy = strategy
        self.symbols = symbols or Config.DEFAULT_SYMBOLS
        self.active = False
        
        logger.info(f"Initialized TradingBot with {strategy.name}")
        logger.info(f"Trading symbols: {self.symbols}")
        logger.info(f"Paper trading: {Config.is_paper_trading()}")
    
    def get_account_summary(self) -> Dict:
        """Get account summary information."""
        account = self.client.get_account()
        return {
            "portfolio_value": float(account.portfolio_value),
            "buying_power": float(account.buying_power),
            "cash": float(account.cash),
            "equity": float(account.equity),
            "last_equity": float(account.last_equity),
            "day_change": float(account.equity) - float(account.last_equity),
            "day_change_pct": ((float(account.equity) / float(account.last_equity)) - 1) * 100
        }
    
    def analyze_symbol(self, symbol: str) -> Dict:
        """
        Analyze a symbol and get trading signal.
        
        Args:
            symbol: Stock symbol to analyze
        
        Returns:
            Dictionary with analysis results
        """
        logger.info(f"Analyzing {symbol}...")
        
        # Get historical data
        data = self.client.get_bars(symbol, Config.DEFAULT_TIMEFRAME, Config.LOOKBACK_PERIOD)
        
        if data is None or len(data) == 0:
            logger.warning(f"No data available for {symbol}")
            return {"symbol": symbol, "signal": None, "error": "No data available"}
        
        # Get current price
        current_price = self.client.get_latest_price(symbol)
        
        # Generate signal
        signal = self.strategy.get_signal(data)
        
        # Get current position
        position = self.client.get_position(symbol)
        has_position = position is not None
        
        return {
            "symbol": symbol,
            "current_price": current_price,
            "signal": signal,
            "has_position": has_position,
            "position_qty": float(position.qty) if has_position else 0,
            "position_value": float(position.market_value) if has_position else 0,
            "timestamp": datetime.now().isoformat()
        }
    
    def execute_signal(self, symbol: str, signal: str, 
                       position_size: Optional[int] = None) -> Optional[Dict]:
        """
        Execute a trading signal.
        
        Args:
            symbol: Stock symbol
            signal: 'buy' or 'sell'
            position_size: Number of shares (optional, will calculate if not provided)
        
        Returns:
            Order information or None
        """
        if signal not in ['buy', 'sell']:
            logger.warning(f"Invalid signal: {signal}")
            return None
        
        # Check existing position
        position = self.client.get_position(symbol)
        has_position = position is not None
        
        if signal == 'buy':
            if has_position:
                logger.info(f"Already have position in {symbol}, skipping buy")
                return None
            
            # Calculate position size if not provided
            if position_size is None:
                portfolio_value = self.client.get_portfolio_value()
                current_price = self.client.get_latest_price(symbol)
                
                # Simple position sizing: use max position size from config
                max_position_value = portfolio_value * Config.MAX_POSITION_SIZE
                position_size = int(max_position_value / current_price)
            
            if position_size <= 0:
                logger.warning(f"Calculated position size is 0 for {symbol}")
                return None
            
            logger.info(f"Submitting BUY order for {position_size} shares of {symbol}")
            order = self.client.submit_market_order(symbol, position_size, 'buy')
            return {"order_id": str(order.id), "symbol": symbol, "side": "buy", "qty": position_size}
        
        elif signal == 'sell':
            if not has_position:
                logger.info(f"No position in {symbol}, skipping sell")
                return None
            
            logger.info(f"Closing position in {symbol}")
            order = self.client.close_position(symbol)
            return {"symbol": symbol, "side": "sell", "action": "closed_position"}
        
        return None
    
    def run_once(self) -> List[Dict]:
        """
        Run a single iteration of the trading bot.
        
        Returns:
            List of executed trades
        """
        logger.info("Running trading bot iteration...")
        executed_trades = []
        
        for symbol in self.symbols:
            try:
                # Analyze symbol
                analysis = self.analyze_symbol(symbol)
                logger.info(f"{symbol} analysis: signal={analysis['signal']}, "
                           f"price={analysis.get('current_price')}, "
                           f"has_position={analysis['has_position']}")
                
                # Execute signal if present
                if analysis['signal']:
                    result = self.execute_signal(symbol, analysis['signal'])
                    if result:
                        executed_trades.append(result)
                        logger.info(f"Executed trade: {result}")
            
            except Exception as e:
                logger.error(f"Error processing {symbol}: {e}")
        
        return executed_trades
    
    def run_scheduled(self, interval_minutes: int = 5):
        """
        Run the bot on a schedule.
        
        Args:
            interval_minutes: Minutes between iterations
        """
        import schedule
        import time
        
        logger.info(f"Starting scheduled trading bot (interval: {interval_minutes} minutes)")
        self.active = True
        
        # Schedule the job
        schedule.every(interval_minutes).minutes.do(self.run_once)
        
        # Run immediately once
        self.run_once()
        
        # Keep running
        while self.active:
            schedule.run_pending()
            time.sleep(1)
    
    def stop(self):
        """Stop the scheduled bot."""
        self.active = False
        logger.info("Trading bot stopped")
