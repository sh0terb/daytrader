"""
Tests for AlpacaBroker class.
"""
import pytest
from unittest.mock import Mock, patch, MagicMock
from datetime import datetime, timedelta
import pandas as pd
import numpy as np

from broker import AlpacaBroker


class TestAlpacaBrokerInit:
    """Tests for AlpacaBroker initialization."""
    
    @patch('broker.REST')
    def test_init_paper_mode(self, mock_rest):
        """Test initialization in paper trading mode."""
        broker = AlpacaBroker(paper=True)
        
        assert broker.paper is True
        mock_rest.assert_called_once()
        assert broker.api is not None
    
    @patch('broker.REST')
    def test_init_live_mode(self, mock_rest):
        """Test initialization in live trading mode."""
        broker = AlpacaBroker(paper=False)
        
        assert broker.paper is False


class TestIsCrypto:
    """Tests for cryptocurrency symbol detection."""
    
    @patch('broker.REST')
    def test_is_crypto_btc(self, mock_rest):
        """Test BTC is detected as crypto."""
        broker = AlpacaBroker()
        assert broker._is_crypto('BTC') is True
    
    @patch('broker.REST')
    def test_is_crypto_eth(self, mock_rest):
        """Test ETH is detected as crypto."""
        broker = AlpacaBroker()
        assert broker._is_crypto('ETH') is True
    
    @patch('broker.REST')
    def test_is_crypto_stock(self, mock_rest):
        """Test stock symbol is not detected as crypto."""
        broker = AlpacaBroker()
        assert broker._is_crypto('AAPL') is False
    
    @patch('broker.REST')
    def test_is_crypto_with_usd_suffix(self, mock_rest):
        """Test crypto with USD suffix is detected."""
        broker = AlpacaBroker()
        assert broker._is_crypto('BTC-USD') is True
    
    @patch('broker.REST')
    def test_is_crypto_lowercase(self, mock_rest):
        """Test lowercase crypto symbol is detected."""
        broker = AlpacaBroker()
        assert broker._is_crypto('btc') is True


class TestGetAccount:
    """Tests for get_account method."""
    
    @patch('broker.REST')
    def test_get_account_success(self, mock_rest):
        """Test successful account retrieval."""
        # Mock account response
        mock_account = Mock()
        mock_account.buying_power = '100000.00'
        mock_account.cash = '50000.00'
        mock_account.portfolio_value = '150000.00'
        mock_account.equity = '150000.00'
        mock_account.last_equity = '148000.00'
        mock_account.daytrade_count = 0
        
        mock_api = Mock()
        mock_api.get_account.return_value = mock_account
        mock_rest.return_value = mock_api
        
        broker = AlpacaBroker()
        
        import asyncio
        result = asyncio.run(broker.get_account())
        
        assert result['buying_power'] == 100000.0
        assert result['cash'] == 50000.0
        assert result['portfolio_value'] == 150000.0
    
    @patch('broker.REST')
    def test_get_account_api_error(self, mock_rest):
        """Test account retrieval with API error."""
        from alpaca_trade_api.rest import APIError
        
        mock_api = Mock()
        mock_api.get_account.side_effect = APIError('Connection error')
        mock_rest.return_value = mock_api
        
        broker = AlpacaBroker()
        
        import asyncio
        result = asyncio.run(broker.get_account())
        
        # Should return empty dict on error
        assert result == {}


class TestGetPositions:
    """Tests for get_positions method."""
    
    @patch('broker.REST')
    def test_get_positions_success(self, mock_rest):
        """Test successful position retrieval."""
        # Mock positions
        mock_pos1 = Mock()
        mock_pos1.symbol = 'AAPL'
        mock_pos1.qty = '10'
        mock_pos1.side = 'long'
        mock_pos1.market_value = '1800.00'
        mock_pos1.cost_basis = '1700.00'
        mock_pos1.unrealized_pl = '100.00'
        mock_pos1.unrealized_plpc = '0.0588'
        
        mock_pos2 = Mock()
        mock_pos2.symbol = 'MSFT'
        mock_pos2.qty = '5'
        mock_pos2.side = 'long'
        mock_pos2.market_value = '1500.00'
        mock_pos2.cost_basis = '1400.00'
        mock_pos2.unrealized_pl = '100.00'
        mock_pos2.unrealized_plpc = '0.0714'
        
        mock_api = Mock()
        mock_api.list_positions.return_value = [mock_pos1, mock_pos2]
        mock_rest.return_value = mock_api
        
        broker = AlpacaBroker()
        
        import asyncio
        positions = asyncio.run(broker.get_positions())
        
        assert len(positions) == 2
        assert positions[0]['symbol'] == 'AAPL'
        assert positions[0]['qty'] == 10.0
    
    @patch('broker.REST')
    def test_get_positions_empty(self, mock_rest):
        """Test with no positions."""
        mock_api = Mock()
        mock_api.list_positions.return_value = []
        mock_rest.return_value = mock_api
        
        broker = AlpacaBroker()
        
        import asyncio
        positions = asyncio.run(broker.get_positions())
        
        assert len(positions) == 0


class TestPlaceOrder:
    """Tests for place_order method."""
    
    @patch('broker.REST')
    def test_place_buy_order(self, mock_rest):
        """Test placing a buy order."""
        mock_order = Mock()
        mock_order.id = 'test-order-id'
        mock_order.symbol = 'AAPL'
        mock_order.qty = '10'
        mock_order.side = 'buy'
        mock_order.status = 'filled'
        
        mock_api = Mock()
        mock_api.submit_order.return_value = mock_order
        mock_rest.return_value = mock_api
        
        broker = AlpacaBroker()
        
        import asyncio
        result = asyncio.run(broker.place_order(
            symbol='AAPL',
            side='buy',
            quantity=10,
            order_type='market'
        ))
        
        assert result is not None
        assert result['symbol'] == 'AAPL'
    
    @patch('broker.REST')
    def test_place_sell_order(self, mock_rest):
        """Test placing a sell order."""
        mock_order = Mock()
        mock_order.id = 'test-order-id'
        mock_order.symbol = 'AAPL'
        mock_order.qty = '5'
        mock_order.side = 'sell'
        mock_order.status = 'filled'
        
        mock_api = Mock()
        mock_api.submit_order.return_value = mock_order
        mock_rest.return_value = mock_api
        
        broker = AlpacaBroker()
        
        import asyncio
        result = asyncio.run(broker.place_order(
            symbol='AAPL',
            side='sell',
            quantity=5,
            order_type='market'
        ))
        
        assert result is not None
        assert result['side'] == 'sell'


class TestCancelOrder:
    """Tests for cancel_order method."""
    
    @patch('broker.REST')
    def test_cancel_order_success(self, mock_rest):
        """Test successful order cancellation."""
        mock_api = Mock()
        mock_api.cancel_order.return_value = None
        mock_rest.return_value = mock_api
        
        broker = AlpacaBroker()
        
        import asyncio
        result = asyncio.run(broker.cancel_order('test-order-id'))
        
        mock_api.cancel_order.assert_called_once_with('test-order-id')


class TestGetBars:
    """Tests for get_bars method."""
    
    @patch('broker.REST')
    def test_get_bars_success(self, mock_rest):
        """Test successful bar data retrieval."""
        # Create mock DataFrame
        dates = pd.date_range(start='2024-01-01', periods=10, freq='1D')
        mock_df = pd.DataFrame({
            'open': np.random.uniform(100, 110, 10),
            'high': np.random.uniform(110, 120, 10),
            'low': np.random.uniform(90, 100, 10),
            'close': np.random.uniform(100, 110, 10),
            'volume': np.random.randint(1000000, 2000000, 10)
        }, index=dates)
        
        mock_api = Mock()
        mock_api.get_bars.return_value = mock_df
        mock_rest.return_value = mock_api
        
        broker = AlpacaBroker()
        
        import asyncio
        result = asyncio.run(broker.get_bars('AAPL', timeframe='1D', limit=10))
        
        assert result is not None
        assert len(result) == 10


class TestGetLatestPrice:
    """Tests for get_latest_price method."""
    
    @patch('broker.REST')
    def test_get_latest_price_success(self, mock_rest):
        """Test successful latest price retrieval."""
        mock_quote = Mock()
        mock_quote.ask_price = 180.50
        mock_quote.bid_price = 180.25
        
        mock_api = Mock()
        mock_api.get_latest_quote.return_value = mock_quote
        mock_rest.return_value = mock_api
        
        broker = AlpacaBroker()
        
        import asyncio
        price = asyncio.run(broker.get_latest_price('AAPL'))
        
        assert price is not None
        assert 180.0 < price < 181.0


class TestIsMarketOpen:
    """Tests for is_market_open method."""
    
    @patch('broker.REST')
    def test_market_open(self, mock_rest):
        """Test when market is open."""
        mock_clock = Mock()
        mock_clock.is_open = True
        
        mock_api = Mock()
        mock_api.get_clock.return_value = mock_clock
        mock_rest.return_value = mock_api
        
        broker = AlpacaBroker()
        
        import asyncio
        result = asyncio.run(broker.is_market_open())
        
        assert result is True
    
    @patch('broker.REST')
    def test_market_closed(self, mock_rest):
        """Test when market is closed."""
        mock_clock = Mock()
        mock_clock.is_open = False
        
        mock_api = Mock()
        mock_api.get_clock.return_value = mock_clock
        mock_rest.return_value = mock_api
        
        broker = AlpacaBroker()
        
        import asyncio
        result = asyncio.run(broker.is_market_open())
        
        assert result is False


if __name__ == '__main__':
    pytest.main([__file__, '-v'])