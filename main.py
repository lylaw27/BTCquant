"""
Main entry point for the trading bot.
"""

import argparse
import logging
from datetime import datetime

from config import Config
from src.bot import TradingBot
from src.strategies import SMACrossoverStrategy
from src.strategies.rsi_strategy import RSIStrategy

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.StreamHandler(),
        logging.FileHandler(f'logs/trading_{datetime.now().strftime("%Y%m%d")}.log')
    ]
)
logger = logging.getLogger(__name__)


def main():
    """Main function to run the trading bot."""
    parser = argparse.ArgumentParser(description='Algorithmic Trading Bot')
    parser.add_argument('--strategy', type=str, default='sma', 
                       choices=['sma', 'rsi'],
                       help='Trading strategy to use')
    parser.add_argument('--symbols', type=str, nargs='+', 
                       default=None,
                       help='Symbols to trade')
    parser.add_argument('--mode', type=str, default='once',
                       choices=['once', 'scheduled'],
                       help='Run mode: once or scheduled')
    parser.add_argument('--interval', type=int, default=5,
                       help='Interval in minutes for scheduled mode')
    
    args = parser.parse_args()
    
    # Validate configuration
    try:
        Config.validate()
    except ValueError as e:
        logger.error(f"Configuration error: {e}")
        logger.error("Please set up your .env file with Alpaca API credentials")
        return
    
    # Select strategy
    if args.strategy == 'sma':
        strategy = SMACrossoverStrategy(fast_period=10, slow_period=30)
    elif args.strategy == 'rsi':
        strategy = RSIStrategy(period=14, oversold=30, overbought=70)
    else:
        strategy = SMACrossoverStrategy()
    
    # Initialize bot
    symbols = args.symbols or Config.DEFAULT_SYMBOLS
    bot = TradingBot(strategy=strategy, symbols=symbols)
    
    # Print account summary
    summary = bot.get_account_summary()
    logger.info("=" * 50)
    logger.info("Account Summary:")
    logger.info(f"  Portfolio Value: ${summary['portfolio_value']:,.2f}")
    logger.info(f"  Buying Power: ${summary['buying_power']:,.2f}")
    logger.info(f"  Cash: ${summary['cash']:,.2f}")
    logger.info(f"  Day Change: ${summary['day_change']:,.2f} ({summary['day_change_pct']:.2f}%)")
    logger.info("=" * 50)
    
    # Run bot
    if args.mode == 'once':
        logger.info("Running single iteration...")
        trades = bot.run_once()
        logger.info(f"Executed {len(trades)} trades")
    else:
        logger.info(f"Starting scheduled mode (interval: {args.interval} minutes)")
        try:
            bot.run_scheduled(interval_minutes=args.interval)
        except KeyboardInterrupt:
            logger.info("Received shutdown signal")
            bot.stop()
    
    logger.info("Trading bot finished")


if __name__ == "__main__":
    main()
