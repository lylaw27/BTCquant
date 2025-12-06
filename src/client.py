"""
Alpaca API client wrapper for trading operations.
"""

from alpaca.trading.client import TradingClient
from alpaca.trading.requests import MarketOrderRequest, LimitOrderRequest, StopLossRequest
from alpaca.trading.enums import OrderSide, TimeInForce, OrderType
from alpaca.data.historical import StockHistoricalDataClient
from alpaca.data.requests import StockBarsRequest
from alpaca.data.timeframe import TimeFrame, TimeFrameUnit

from config import Config


class AlpacaClient:
    """Wrapper class for Alpaca API interactions."""
    
    def __init__(self):
        """Initialize Alpaca clients."""
        Config.validate()
        
        # Trading client for orders and account info
        self.trading_client = TradingClient(
            api_key=Config.ALPACA_API_KEY,
            secret_key=Config.ALPACA_SECRET_KEY,
            paper=Config.is_paper_trading()
        )
        
        # Data client for historical data
        self.data_client = StockHistoricalDataClient(
            api_key=Config.ALPACA_API_KEY,
            secret_key=Config.ALPACA_SECRET_KEY
        )
    
    # ==================== Account Methods ====================
    
    def get_account(self):
        """Get account information."""
        return self.trading_client.get_account()
    
    def get_buying_power(self):
        """Get available buying power."""
        account = self.get_account()
        return float(account.buying_power)
    
    def get_portfolio_value(self):
        """Get total portfolio value."""
        account = self.get_account()
        return float(account.portfolio_value)
    
    def get_cash(self):
        """Get available cash."""
        account = self.get_account()
        return float(account.cash)
    
    # ==================== Position Methods ====================
    
    def get_positions(self):
        """Get all open positions."""
        return self.trading_client.get_all_positions()
    
    def get_position(self, symbol: str):
        """Get position for a specific symbol."""
        try:
            return self.trading_client.get_open_position(symbol)
        except Exception:
            return None
    
    def close_position(self, symbol: str):
        """Close a position for a specific symbol."""
        return self.trading_client.close_position(symbol)
    
    def close_all_positions(self):
        """Close all open positions."""
        return self.trading_client.close_all_positions(cancel_orders=True)
    
    # ==================== Order Methods ====================
    
    def submit_market_order(self, symbol: str, qty: float, side: str):
        """
        Submit a market order.
        
        Args:
            symbol: Stock symbol
            qty: Number of shares
            side: 'buy' or 'sell'
        """
        order_side = OrderSide.BUY if side.lower() == 'buy' else OrderSide.SELL
        
        request = MarketOrderRequest(
            symbol=symbol,
            qty=qty,
            side=order_side,
            time_in_force=TimeInForce.DAY
        )
        return self.trading_client.submit_order(request)
    
    def submit_limit_order(self, symbol: str, qty: float, side: str, limit_price: float):
        """
        Submit a limit order.
        
        Args:
            symbol: Stock symbol
            qty: Number of shares
            side: 'buy' or 'sell'
            limit_price: Limit price for the order
        """
        order_side = OrderSide.BUY if side.lower() == 'buy' else OrderSide.SELL
        
        request = LimitOrderRequest(
            symbol=symbol,
            qty=qty,
            side=order_side,
            time_in_force=TimeInForce.DAY,
            limit_price=limit_price
        )
        return self.trading_client.submit_order(request)
    
    def submit_bracket_order(self, symbol: str, qty: float, side: str, 
                            take_profit_price: float, stop_loss_price: float):
        """
        Submit a bracket order with take profit and stop loss.
        
        Args:
            symbol: Stock symbol
            qty: Number of shares
            side: 'buy' or 'sell'
            take_profit_price: Take profit price
            stop_loss_price: Stop loss price
        """
        order_side = OrderSide.BUY if side.lower() == 'buy' else OrderSide.SELL
        
        request = MarketOrderRequest(
            symbol=symbol,
            qty=qty,
            side=order_side,
            time_in_force=TimeInForce.DAY,
            order_class="bracket",
            take_profit={"limit_price": take_profit_price},
            stop_loss={"stop_price": stop_loss_price}
        )
        return self.trading_client.submit_order(request)
    
    def get_orders(self, status: str = "open"):
        """Get orders by status."""
        from alpaca.trading.requests import GetOrdersRequest
        from alpaca.trading.enums import QueryOrderStatus
        
        status_map = {
            "open": QueryOrderStatus.OPEN,
            "closed": QueryOrderStatus.CLOSED,
            "all": QueryOrderStatus.ALL
        }
        
        request = GetOrdersRequest(status=status_map.get(status, QueryOrderStatus.OPEN))
        return self.trading_client.get_orders(request)
    
    def cancel_order(self, order_id: str):
        """Cancel a specific order."""
        return self.trading_client.cancel_order_by_id(order_id)
    
    def cancel_all_orders(self):
        """Cancel all open orders."""
        return self.trading_client.cancel_orders()
    
    # ==================== Data Methods ====================
    
    def get_bars(self, symbol: str, timeframe: str = "1Day", limit: int = 100):
        """
        Get historical bar data for a symbol.
        
        Args:
            symbol: Stock symbol
            timeframe: Timeframe string (e.g., '1Min', '5Min', '1Hour', '1Day')
            limit: Number of bars to fetch
        
        Returns:
            DataFrame with OHLCV data
        """
        from datetime import datetime, timedelta
        
        # Parse timeframe
        tf_map = {
            "1Min": TimeFrame(1, TimeFrameUnit.Minute),
            "5Min": TimeFrame(5, TimeFrameUnit.Minute),
            "15Min": TimeFrame(15, TimeFrameUnit.Minute),
            "30Min": TimeFrame(30, TimeFrameUnit.Minute),
            "1Hour": TimeFrame(1, TimeFrameUnit.Hour),
            "1Day": TimeFrame(1, TimeFrameUnit.Day),
        }
        
        tf = tf_map.get(timeframe, TimeFrame(1, TimeFrameUnit.Day))
        
        # Calculate start date based on limit
        end = datetime.now()
        if "Day" in timeframe:
            start = end - timedelta(days=limit * 2)
        elif "Hour" in timeframe:
            start = end - timedelta(hours=limit * 2)
        else:
            start = end - timedelta(minutes=limit * 2)
        
        request = StockBarsRequest(
            symbol_or_symbols=symbol,
            timeframe=tf,
            start=start,
            end=end,
            limit=limit
        )
        
        bars = self.data_client.get_stock_bars(request)
        return bars[symbol].df if symbol in bars else None
    
    def get_latest_price(self, symbol: str):
        """Get the latest price for a symbol."""
        from alpaca.data.requests import StockLatestQuoteRequest
        
        request = StockLatestQuoteRequest(symbol_or_symbols=symbol)
        quotes = self.data_client.get_stock_latest_quote(request)
        
        if symbol in quotes:
            quote = quotes[symbol]
            return (quote.ask_price + quote.bid_price) / 2
        return None
