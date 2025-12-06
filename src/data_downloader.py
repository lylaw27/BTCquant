"""
Data downloader module for fetching historical data from Alpaca API.
Supports both stocks and crypto assets.
"""

import os
import pandas as pd
from datetime import datetime, timedelta
from typing import Optional, List

from alpaca.data.historical import CryptoHistoricalDataClient, StockHistoricalDataClient
from alpaca.data.requests import CryptoBarsRequest, StockBarsRequest
from alpaca.data.timeframe import TimeFrame, TimeFrameUnit

from config import Config


class DataDownloader:
    """Download and manage historical market data."""
    
    def __init__(self):
        """Initialize data clients."""
        # Crypto client doesn't require API keys for historical data
        self.crypto_client = CryptoHistoricalDataClient()
        
        # Stock client requires API keys
        if Config.ALPACA_API_KEY and Config.ALPACA_SECRET_KEY:
            self.stock_client = StockHistoricalDataClient(
                api_key=Config.ALPACA_API_KEY,
                secret_key=Config.ALPACA_SECRET_KEY
            )
        else:
            self.stock_client = None
        
        self.data_dir = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'data')
        os.makedirs(self.data_dir, exist_ok=True)
    
    def _parse_timeframe(self, timeframe: str) -> TimeFrame:
        """Parse timeframe string to Alpaca TimeFrame object."""
        tf_map = {
            "1Min": TimeFrame(1, TimeFrameUnit.Minute),
            "5Min": TimeFrame(5, TimeFrameUnit.Minute),
            "15Min": TimeFrame(15, TimeFrameUnit.Minute),
            "30Min": TimeFrame(30, TimeFrameUnit.Minute),
            "1Hour": TimeFrame(1, TimeFrameUnit.Hour),
            "4Hour": TimeFrame(4, TimeFrameUnit.Hour),
            "1Day": TimeFrame(1, TimeFrameUnit.Day),
            "1Week": TimeFrame(1, TimeFrameUnit.Week),
        }
        return tf_map.get(timeframe, TimeFrame(1, TimeFrameUnit.Day))
    
    def download_crypto(
        self,
        symbol: str = "BTC/USD",
        timeframe: str = "1Day",
        start: Optional[datetime] = datetime(2023, 1, 1),
        end: Optional[datetime] = None,
        days_back: int = 365,
        save: bool = True
    ) -> pd.DataFrame:
        """
        Download cryptocurrency historical data.
        
        Args:
            symbol: Crypto symbol (e.g., 'BTC/USD', 'ETH/USD')
            timeframe: Timeframe string (e.g., '1Min', '1Hour', '1Day')
            start: Start datetime (optional)
            end: End datetime (optional, defaults to now)
            days_back: Number of days to fetch if start not specified
            save: Whether to save data to CSV
        
        Returns:
            DataFrame with OHLCV data
        """
        if end is None:
            end = datetime.now()
        
        if start is None:
            start = end - timedelta(days=days_back)
        
        tf = self._parse_timeframe(timeframe)
        
        print(f"Downloading {symbol} data from {start.date()} to {end.date()}...")
        
        request = CryptoBarsRequest(
            symbol_or_symbols=symbol,
            timeframe=tf,
            start=start,
            end=end
        )
        
        try:
            bars = self.crypto_client.get_crypto_bars(request)
        except Exception as e:
            print(f"Error fetching data: {e}")
            return pd.DataFrame()
        
        # Handle response - get DataFrame
        try:
            if hasattr(bars, 'df') and not bars.df.empty:
                df = bars.df.copy()
                
                # Handle multi-index (symbol, timestamp)
                if isinstance(df.index, pd.MultiIndex):
                    # Reset index to get symbol and timestamp as columns
                    df = df.reset_index()
                    # Filter to the requested symbol
                    if 'symbol' in df.columns:
                        df = df[df['symbol'] == symbol]
                        df = df.drop(columns=['symbol'])
                    # Set timestamp as index
                    if 'timestamp' in df.columns:
                        df = df.set_index('timestamp')
                
                # Rename columns to lowercase
                df.columns = [col.lower() for col in df.columns]
                
                # Remove timezone info for easier handling
                if df.index.tz is not None:
                    df.index = df.index.tz_localize(None)
                
            else:
                print(f"No data found for {symbol}")
                return pd.DataFrame()
                
        except Exception as e:
            print(f"Error processing data: {e}")
            import traceback
            traceback.print_exc()
            return pd.DataFrame()
        
        print(f"Downloaded {len(df)} bars")
        
        if save and len(df) > 0:
            filename = self._get_filename(symbol, timeframe)
            filepath = os.path.join(self.data_dir, filename)
            df.to_csv(filepath)
            print(f"Saved to {filepath}")
        
        return df
    
    def download_stock(
        self,
        symbol: str,
        timeframe: str = "1Day",
        start: Optional[datetime] = None,
        end: Optional[datetime] = None,
        days_back: int = 365,
        save: bool = True
    ) -> pd.DataFrame:
        """
        Download stock historical data.
        
        Args:
            symbol: Stock symbol (e.g., 'AAPL', 'MSFT')
            timeframe: Timeframe string
            start: Start datetime
            end: End datetime
            days_back: Number of days to fetch if start not specified
            save: Whether to save data to CSV
        
        Returns:
            DataFrame with OHLCV data
        """
        if self.stock_client is None:
            raise ValueError("Stock client requires API keys. Please configure .env file.")
        
        if end is None:
            end = datetime.now()
        
        if start is None:
            start = end - timedelta(days=days_back)
        
        tf = self._parse_timeframe(timeframe)
        
        print(f"Downloading {symbol} data from {start.date()} to {end.date()}...")
        
        request = StockBarsRequest(
            symbol_or_symbols=symbol,
            timeframe=tf,
            start=start,
            end=end
        )
        
        try:
            bars = self.stock_client.get_stock_bars(request)
        except Exception as e:
            print(f"Error fetching data: {e}")
            return pd.DataFrame()
        
        # Handle response
        try:
            if hasattr(bars, 'df') and not bars.df.empty:
                df = bars.df.copy()
                
                # Handle multi-index
                if isinstance(df.index, pd.MultiIndex):
                    df = df.reset_index()
                    if 'symbol' in df.columns:
                        df = df[df['symbol'] == symbol]
                        df = df.drop(columns=['symbol'])
                    if 'timestamp' in df.columns:
                        df = df.set_index('timestamp')
                
                df.columns = [col.lower() for col in df.columns]
                
                if df.index.tz is not None:
                    df.index = df.index.tz_localize(None)
            else:
                print(f"No data found for {symbol}")
                return pd.DataFrame()
                
        except Exception as e:
            print(f"Error processing data: {e}")
            return pd.DataFrame()
        
        print(f"Downloaded {len(df)} bars")
        
        if save and len(df) > 0:
            filename = self._get_filename(symbol, timeframe)
            filepath = os.path.join(self.data_dir, filename)
            df.to_csv(filepath)
            print(f"Saved to {filepath}")
        
        return df
    
    def _get_filename(self, symbol: str, timeframe: str) -> str:
        """Generate filename for saving data."""
        safe_symbol = symbol.replace("/", "_")
        return f"{safe_symbol}_{timeframe}.csv"
    
    def load_data(self, symbol: str, timeframe: str = "1Day") -> Optional[pd.DataFrame]:
        """
        Load data from saved CSV file.
        
        Args:
            symbol: Symbol to load
            timeframe: Timeframe of the data
        
        Returns:
            DataFrame or None if not found
        """
        filename = self._get_filename(symbol, timeframe)
        filepath = os.path.join(self.data_dir, filename)
        
        if not os.path.exists(filepath):
            print(f"Data file not found: {filepath}")
            return None
        
        df = pd.read_csv(filepath, index_col=0, parse_dates=True)
        print(f"Loaded {len(df)} bars from {filepath}")
        return df
    
    def list_saved_data(self) -> List[str]:
        """List all saved data files."""
        files = [f for f in os.listdir(self.data_dir) if f.endswith('.csv')]
        return files


if __name__ == "__main__":
    # Example usage
    downloader = DataDownloader()
    
    # Download BTC/USD data
    btc_data = downloader.download_crypto(
        symbol="BTC/USD",
        timeframe="1Day",
        days_back=365
    )
    
    if not btc_data.empty:
        print("\nBTC/USD Data Sample:")
        print(btc_data.tail())
