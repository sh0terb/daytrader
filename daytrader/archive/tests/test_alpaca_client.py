#!/usr/bin/env python3
"""
Tests for Alpaca Client Module
Uses mocking to test without live API calls.
"""

import pytest
import sys
import os
from datetime import datetime
from unittest.mock import Mock, patch, MagicMock

# Add parent directory to path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


class MockAccount:
    """Mock Alpaca Account object."""
    id = "test-account-id"
    status = "ACTIVE"
    currency = "USD"
    buying_power = "100.00"
    regt_buying_power = "100.00"
    daytrading_buying_power = "400.00"
    cash = "100.00"
    portfolio_value = "100.00"
    pattern_day_trader = False
    trading_blocked = False
    transfers_blocked = False
    account_blocked = False
    shorting_enabled = True
    equity = "100.00"
    last_equity = "100.00"
    multiplier = "4"


class MockPosition:
    """Mock Alpaca Position object."""
    def __init__(self, symbol="AAPL", qty=10, side="long"):
        self.symbol = symbol
        self.qty = str(qty)
        self.side = side
        self.market_value = "1500.00"
        self.cost_basis = "1500.00"
        self.unrealized_pl = "50.00"
        self.unrealized_plpc = "0.0333"
        self.unrealized_intraday_pl = "10.00"
        self.unrealized_intraday_plpc = "0.0067"
        self.current_price = "155.00"
        self.avg_entry_price = "150.00"
        self.change_today = "0.02"
        self.asset_class = "us_equity"
        self.asset_id = "test-asset-id"


class MockOrder:
    """Mock Alpaca Order object."""
    def __init__(self, order_id="test-order-id"):
        self.id = order_id
        self.client_order_id = "client-test-id"
        self.symbol = "AAPL"
        self.qty = "10"
        self.side = "buy"
        self.type = "market"
        self.time_in_force = "day"
        self.status = "filled"
        self.filled_qty = "10"
        self.filled_avg_price = "150.00"
        self.limit_price = None
        self.stop_price = None
        self.created_at = datetime.now()
        self.updated_at = datetime.now()


class MockQuote:
    """Mock Alpaca Quote object."""
    def __init__(self, bid=150.00, ask=150.50):
        self.bid_price = str(bid)
        self.ask_price = str(ask)
        self.bid_size = 100
        self.ask_size = 200
        self.timestamp = datetime.now()


class MockTrade:
    """Mock Alpaca Trade object."""
    def __init__(self, price=150.25):
        self.price = str(price)
        self.size = 10
        self.timestamp = datetime.now()


class MockBar:
    """Mock Alpaca Bar object."""
    def __init__(self):
        self.t = datetime.now()
        self.o = 150.0
        self.h = 152.0
        self.l = 149.0
        self.c = 151.0
        self.v = 1000000
        self.vw = 150.5


class MockClock:
    """Mock Alpaca Clock object."""
    is_open = True
    next_open = datetime.now()
    next_close = datetime.now()


class TestAlpacaClient:
    """Tests for the Alpaca client module."""
    
    @patch('utils.alpaca_client.REST')
    def test_client_initialization(self, mock_rest):
        """Test client initialization."""
        from utils.alpaca_client import AlpacaClient
        
        client = AlpacaClient(
            api_key="test_key",
            secret_key="test_secret",
            base_url="https://test.api"
        )
        
        assert client.api_key == "test_key"
        assert client.secret_key == "test_secret"
        mock_rest.assert_called_once()
    
    @patch('utils.alpaca_client.REST')
    def test_get_account(self, mock_rest):
        """Test getting account information."""
        from utils.alpaca_client import AlpacaClient
        
        # Setup mock
        mock_api = MagicMock()
        mock_api.get_account.return_value = MockAccount()
        mock_rest.return_value = mock_api
        
        client = AlpacaClient(api_key="test", secret_key="test")
        account = client.get_account()
        
        assert account['id'] == "test-account-id"
        assert account['status'] == "ACTIVE"
        assert account['buying_power'] == 100.0
        assert account['equity'] == 100.0
        mock_api.get_account.assert_called_once()
    
    @patch('utils.alpaca_client.REST')
    def test_get_positions(self, mock_rest):
        """Test getting positions."""
        from utils.alpaca_client import AlpacaClient
        
        # Setup mock
        mock_api = MagicMock()
        mock_api.list_positions.return_value = [MockPosition("AAPL", 10), MockPosition("MSFT", 5)]
        mock_rest.return_value = mock_api
        
        client = AlpacaClient(api_key="test", secret_key="test")
        positions = client.get_positions()
        
        assert len(positions) == 2
        assert positions[0]['symbol'] == "AAPL"
        assert positions[1]['symbol'] == "MSFT"
        mock_api.list_positions.assert_called_once()
    
    @patch('utils.alpaca_client.REST')
    def test_get_position(self, mock_rest):
        """Test getting a single position."""
        from utils.alpaca_client import AlpacaClient
        
        # Setup mock
        mock_api = MagicMock()
        mock_api.get_position.return_value = MockPosition("AAPL", 10)
        mock_rest.return_value = mock_api
        
        client = AlpacaClient(api_key="test", secret_key="test")
        position = client.get_position("AAPL")
        
        assert position is not None
        assert position['symbol'] == "AAPL"
        assert position['qty'] == 10.0
    
    @patch('utils.alpaca_client.REST')
    def test_get_position_not_found(self, mock_rest):
        """Test getting a position that doesn't exist."""
        from utils.alpaca_client import AlpacaClient
        
        # Setup mock
        mock_api = MagicMock()
        mock_api.get_position.side_effect = Exception("Position not found")
        mock_rest.return_value = mock_api
        
        client = AlpacaClient(api_key="test", secret_key="test")
        position = client.get_position("NONEXISTENT")
        
        assert position is None
    
    @patch('utils.alpaca_client.REST')
    def test_place_order(self, mock_rest):
        """Test placing an order."""
        from utils.alpaca_client import AlpacaClient
        
        # Setup mock
        mock_api = MagicMock()
        mock_api.submit_order.return_value = MockOrder()
        mock_rest.return_value = mock_api
        
        client = AlpacaClient(api_key="test", secret_key="test")
        order = client.place_order(
            symbol="AAPL",
            qty=10,
            side="buy",
            order_type="market"
        )
        
        assert order['id'] == "test-order-id"
        assert order['symbol'] == "AAPL"
        assert order['status'] == "filled"
        mock_api.submit_order.assert_called_once()
    
    @patch('utils.alpaca_client.REST')
    def test_place_stock_order(self, mock_rest):
        """Test placing a stock order."""
        from utils.alpaca_client import AlpacaClient
        
        # Setup mock
        mock_api = MagicMock()
        mock_api.submit_order.return_value = MockOrder()
        mock_rest.return_value = mock_api
        
        client = AlpacaClient(api_key="test", secret_key="test")
        order = client.place_stock_order("AAPL", 10, "buy", "market")
        
        assert order['symbol'] == "AAPL"
        assert order['qty'] == 10.0
    
    @patch('utils.alpaca_client.REST')
    def test_cancel_order(self, mock_rest):
        """Test cancelling an order."""
        from utils.alpaca_client import AlpacaClient
        
        # Setup mock
        mock_api = MagicMock()
        mock_api.cancel_order.return_value = None
        mock_rest.return_value = mock_api
        
        client = AlpacaClient(api_key="test", secret_key="test")
        result = client.cancel_order("test-order-id")
        
        assert result == True
        mock_api.cancel_order.assert_called_once_with("test-order-id")
    
    @patch('utils.alpaca_client.REST')
    def test_cancel_all_orders(self, mock_rest):
        """Test cancelling all orders."""
        from utils.alpaca_client import AlpacaClient
        
        # Setup mock
        mock_api = MagicMock()
        mock_api.cancel_all_orders.return_value = None
        mock_rest.return_value = mock_api
        
        client = AlpacaClient(api_key="test", secret_key="test")
        result = client.cancel_all_orders()
        
        assert result == True
        mock_api.cancel_all_orders.assert_called_once()
    
    @patch('utils.alpaca_client.REST')
    def test_get_orders(self, mock_rest):
        """Test getting orders."""
        from utils.alpaca_client import AlpacaClient
        
        # Setup mock
        mock_api = MagicMock()
        mock_api.list_orders.return_value = [MockOrder("order-1"), MockOrder("order-2")]
        mock_rest.return_value = mock_api
        
        client = AlpacaClient(api_key="test", secret_key="test")
        orders = client.get_orders()
        
        assert len(orders) == 2
        assert orders[0]['id'] == "order-1"
    
    @patch('utils.alpaca_client.REST')
    def test_get_latest_quote(self, mock_rest):
        """Test getting latest quote."""
        from utils.alpaca_client import AlpacaClient
        
        # Setup mock
        mock_api = MagicMock()
        mock_api.get_latest_quote.return_value = MockQuote(150.00, 150.50)
        mock_rest.return_value = mock_api
        
        client = AlpacaClient(api_key="test", secret_key="test")
        quote = client.get_latest_quote("AAPL")
        
        assert quote['bid'] == 150.0
        assert quote['ask'] == 150.5
        mock_api.get_latest_quote.assert_called_once_with("AAPL")
    
    @patch('utils.alpaca_client.REST')
    def test_get_latest_trade(self, mock_rest):
        """Test getting latest trade."""
        from utils.alpaca_client import AlpacaClient
        
        # Setup mock
        mock_api = MagicMock()
        mock_api.get_latest_trade.return_value = MockTrade(150.25)
        mock_rest.return_value = mock_api
        
        client = AlpacaClient(api_key="test", secret_key="test")
        trade = client.get_latest_trade("AAPL")
        
        assert trade['price'] == 150.25
        mock_api.get_latest_trade.assert_called_once_with("AAPL")
    
    @patch('utils.alpaca_client.REST')
    def test_get_current_price(self, mock_rest):
        """Test getting current price."""
        from utils.alpaca_client import AlpacaClient
        
        # Setup mock
        mock_api = MagicMock()
        mock_api.get_latest_quote.return_value = MockQuote(150.00, 150.50)
        mock_rest.return_value = mock_api
        
        client = AlpacaClient(api_key="test", secret_key="test")
        price = client.get_current_price("AAPL")
        
        # Should be midpoint of bid-ask
        assert price == 150.25
    
    @patch('utils.alpaca_client.REST')
    def test_is_market_open(self, mock_rest):
        """Test checking if market is open."""
        from utils.alpaca_client import AlpacaClient
        
        # Setup mock
        mock_api = MagicMock()
        mock_api.get_clock.return_value = MockClock()
        mock_rest.return_value = mock_api
        
        client = AlpacaClient(api_key="test", secret_key="test")
        is_open = client.is_market_open()
        
        assert is_open == True
        mock_api.get_clock.assert_called_once()
    
    @patch('utils.alpaca_client.REST')
    def test_get_account_value(self, mock_rest):
        """Test getting account value."""
        from utils.alpaca_client import AlpacaClient
        
        # Setup mock
        mock_api = MagicMock()
        mock_api.get_account.return_value = MockAccount()
        mock_rest.return_value = mock_api
        
        client = AlpacaClient(api_key="test", secret_key="test")
        value = client.get_account_value()
        
        assert value == 100.0
    
    @patch('utils.alpaca_client.REST')
    def test_get_buying_power(self, mock_rest):
        """Test getting buying power."""
        from utils.alpaca_client import AlpacaClient
        
        # Setup mock
        mock_api = MagicMock()
        mock_api.get_account.return_value = MockAccount()
        mock_rest.return_value = mock_api
        
        client = AlpacaClient(api_key="test", secret_key="test")
        power = client.get_buying_power()
        
        assert power == 100.0
    
    @patch('utils.alpaca_client.REST')
    def test_get_cash(self, mock_rest):
        """Test getting cash balance."""
        from utils.alpaca_client import AlpacaClient
        
        # Setup mock
        mock_api = MagicMock()
        mock_api.get_account.return_value = MockAccount()
        mock_rest.return_value = mock_api
        
        client = AlpacaClient(api_key="test", secret_key="test")
        cash = client.get_cash()
        
        assert cash == 100.0
    
    @patch('utils.alpaca_client.REST')
    def test_get_total_position_value(self, mock_rest):
        """Test getting total position value."""
        from utils.alpaca_client import AlpacaClient
        
        # Setup mock
        mock_api = MagicMock()
        mock_api.list_positions.return_value = [
            MockPosition("AAPL", 10),  # market_value = 1500
            MockPosition("MSFT", 5)    # market_value = 1500
        ]
        mock_rest.return_value = mock_api
        
        client = AlpacaClient(api_key="test", secret_key="test")
        total = client.get_total_position_value()
        
        assert total == 3000.0


if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])