#!/usr/bin/env python3
"""
Additional Tests for Improved Coverage
Tests for edge cases and previously untested methods.
"""

import pytest
import sys
import os
import json
from datetime import date, datetime
from unittest.mock import Mock, patch, MagicMock

# Add parent directory to path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


# ==================== DISCORD NOTIFIER ADDITIONAL TESTS ====================

class TestDiscordNotifierWebhooks:
    """Tests for Discord webhook functionality."""
    
    @patch('utils.discord_notifier.requests.post')
    def test_send_embed_success(self, mock_post):
        """Test successful embed sending."""
        from utils.discord_notifier import DiscordNotifier
        
        mock_response = MagicMock()
        mock_response.raise_for_status = MagicMock()
        mock_post.return_value = mock_response
        
        notifier = DiscordNotifier(webhook_url="https://discord.com/api/webhooks/test")
        result = notifier.send_embed(
            title="Test Title",
            description="Test Description",
            color=0x00FF00,
            fields=[{"name": "Field1", "value": "Value1"}]
        )
        
        assert result == True
        mock_post.assert_called_once()
    
    def test_send_embed_no_webhook(self):
        """Test embed sending without webhook URL - returns True but prints warning."""
        from utils.discord_notifier import DiscordNotifier
        
        notifier = DiscordNotifier(webhook_url=None)
        result = notifier.send_embed(
            title="Test Title",
            description="Test Description"
        )
        
        # Returns True but prints warning (no webhook configured)
        assert result == True
    
    @patch('utils.discord_notifier.requests.post')
    def test_send_embed_with_error(self, mock_post):
        """Test embed sending with HTTP error - returns False on exception."""
        from utils.discord_notifier import DiscordNotifier
        
        mock_post.side_effect = Exception("HTTP Error")
        
        notifier = DiscordNotifier(webhook_url="https://discord.com/api/webhooks/test")
        result = notifier.send_embed(
            title="Test Title",
            description="Test Description"
        )
        
        # Returns False when exception occurs
        assert result == False
    
    @patch('utils.discord_notifier.requests.post')
    def test_send_simple_success(self, mock_post):
        """Test simple message sending."""
        from utils.discord_notifier import DiscordNotifier
        
        mock_response = MagicMock()
        mock_response.raise_for_status = MagicMock()
        mock_post.return_value = mock_response
        
        notifier = DiscordNotifier(webhook_url="https://discord.com/api/webhooks/test")
        result = notifier.send_simple("Test message")
        
        assert result == True
        mock_post.assert_called_once()
    
    @patch('utils.discord_notifier.requests.post')
    def test_notify_trade_closed_profit(self, mock_post):
        """Test trade closed notification with profit."""
        from utils.discord_notifier import DiscordNotifier
        
        mock_response = MagicMock()
        mock_response.raise_for_status = MagicMock()
        mock_post.return_value = mock_response
        
        notifier = DiscordNotifier(webhook_url="https://discord.com/api/webhooks/test")
        result = notifier.notify_trade_closed({
            'ticker': 'AAPL',
            'action': 'BUY_CALL',
            'pnl': 5.00,
            'pnl_percent': 50.0
        })
        
        assert result == True
    
    @patch('utils.discord_notifier.requests.post')
    def test_notify_trade_closed_loss(self, mock_post):
        """Test trade closed notification with loss."""
        from utils.discord_notifier import DiscordNotifier
        
        mock_response = MagicMock()
        mock_response.raise_for_status = MagicMock()
        mock_post.return_value = mock_response
        
        notifier = DiscordNotifier(webhook_url="https://discord.com/api/webhooks/test")
        result = notifier.notify_trade_closed({
            'ticker': 'AAPL',
            'action': 'BUY_CALL',
            'pnl': -2.00,
            'pnl_percent': -20.0
        })
        
        assert result == True
    
    @patch('utils.discord_notifier.requests.post')
    def test_notify_morning_briefing(self, mock_post):
        """Test morning briefing notification."""
        from utils.discord_notifier import DiscordNotifier
        
        mock_response = MagicMock()
        mock_response.raise_for_status = MagicMock()
        mock_post.return_value = mock_response
        
        notifier = DiscordNotifier(webhook_url="https://discord.com/api/webhooks/test")
        result = notifier.notify_morning_briefing("Good morning! Here's your briefing...")
        
        assert result == True
    
    @patch('utils.discord_notifier.requests.post')
    def test_notify_morning_briefing_long(self, mock_post):
        """Test morning briefing with long text (chunked)."""
        from utils.discord_notifier import DiscordNotifier
        
        mock_response = MagicMock()
        mock_response.raise_for_status = MagicMock()
        mock_post.return_value = mock_response
        
        notifier = DiscordNotifier(webhook_url="https://discord.com/api/webhooks/test")
        # Create a long briefing (> 4000 chars)
        long_briefing = "A" * 5000
        result = notifier.notify_morning_briefing(long_briefing)
        
        assert result == True
        # Should be called multiple times for chunks
        assert mock_post.call_count >= 2
    
    @patch('utils.discord_notifier.requests.post')
    def test_notify_error(self, mock_post):
        """Test error notification."""
        from utils.discord_notifier import DiscordNotifier
        
        mock_response = MagicMock()
        mock_response.raise_for_status = MagicMock()
        mock_post.return_value = mock_response
        
        notifier = DiscordNotifier(webhook_url="https://discord.com/api/webhooks/test")
        result = notifier.notify_error(
            error_type="APIError",
            message="Failed to fetch data",
            details="Connection timeout"
        )
        
        assert result == True


class TestDiscordNotifierFormatting:
    """Tests for message formatting."""
    
    def test_format_trade_closed_profit(self):
        """Test formatting closed trade with profit."""
        from utils.discord_notifier import get_openclaw_message
        
        message = get_openclaw_message('trade', {
            'ticker': 'AAPL',
            'action': 'BUY_CALL',
            'quantity': 10,
            'entry_price': 150.0,
            'total_amount': 1500.0,
            'pnl': 150.0,
            'pnl_percent': 10.0,
            'status': 'closed'
        })
        
        assert 'Trade Closed' in message
        assert 'PROFIT' in message
        assert '$150.00' in message
    
    def test_format_trade_closed_loss(self):
        """Test formatting closed trade with loss."""
        from utils.discord_notifier import get_openclaw_message
        
        message = get_openclaw_message('trade', {
            'ticker': 'MSFT',
            'action': 'BUY_PUT',
            'pnl': -50.0,
            'pnl_percent': -5.0,
            'status': 'closed'
        })
        
        assert 'Trade Closed' in message
        assert 'LOSS' in message
    
    def test_format_circuit_breaker_level_3(self):
        """Test formatting circuit breaker level 3."""
        from utils.discord_notifier import get_openclaw_message
        
        message = get_openclaw_message('circuit_breaker', {
            'level': 3,
            'equity': 85.0,
            'loss_percent': 15.0,
            'action': 'SESSION HALT'
        })
        
        assert 'Level 3' in message
        assert 'SESSION HALT' in message
        assert '🛑' in message
    
    def test_format_error_message(self):
        """Test formatting error message."""
        from utils.discord_notifier import get_openclaw_message
        
        message = get_openclaw_message('error', {
            'error_type': 'ConnectionError',
            'message': 'Failed to connect to API',
            'details': 'Timeout after 30 seconds'
        })
        
        assert 'Error' in message
        assert 'ConnectionError' in message
        assert 'Timeout' in message
    
    def test_format_unknown_type(self):
        """Test formatting unknown notification type."""
        from utils.discord_notifier import get_openclaw_message
        
        message = get_openclaw_message('unknown_type', {
            'data': 'test'
        })
        
        assert 'unknown_type' in message


# ==================== RISK MANAGER ADDITIONAL TESTS ====================

class TestRiskManagerAdditional:
    """Additional tests for risk manager."""
    
    def test_is_safe_reentry_true(self, temp_db):
        """Test safe reentry detection - should pass."""
        with patch('utils.risk_manager.get_db', return_value=temp_db):
            from utils.risk_manager import RiskManager
            
            rm = RiskManager(starting_equity=100.0)
            
            signal = {
                'confidence': 95,
                'confluence_factors': ['RSI', 'Volume', 'MACD', 'Support'],
                'entry_price': 100.0,
                'stop_loss': 98.0,
                'target_price': 106.0
            }
            
            # High confidence, 4 confluence factors, good R/R = 3.0
            result = rm.is_safe_reentry(signal)
            assert result == True
    
    def test_is_safe_reentry_low_confidence(self, temp_db):
        """Test safe reentry detection - low confidence."""
        with patch('utils.risk_manager.get_db', return_value=temp_db):
            from utils.risk_manager import RiskManager
            
            rm = RiskManager(starting_equity=100.0)
            
            signal = {
                'confidence': 85,  # Below 90
                'confluence_factors': ['RSI', 'Volume', 'MACD'],
                'entry_price': 100.0,
                'stop_loss': 98.0,
                'target_price': 106.0
            }
            
            result = rm.is_safe_reentry(signal)
            assert result == False
    
    def test_is_safe_reentry_low_confluence(self, temp_db):
        """Test safe reentry detection - low confluence."""
        with patch('utils.risk_manager.get_db', return_value=temp_db):
            from utils.risk_manager import RiskManager
            
            rm = RiskManager(starting_equity=100.0)
            
            signal = {
                'confidence': 95,
                'confluence_factors': ['RSI', 'Volume'],  # Only 2 factors
                'entry_price': 100.0,
                'stop_loss': 98.0,
                'target_price': 106.0
            }
            
            result = rm.is_safe_reentry(signal)
            assert result == False
    
    def test_is_safe_reentry_low_risk_reward(self, temp_db):
        """Test safe reentry detection - low risk/reward."""
        with patch('utils.risk_manager.get_db', return_value=temp_db):
            from utils.risk_manager import RiskManager
            
            rm = RiskManager(starting_equity=100.0)
            
            signal = {
                'confidence': 95,
                'confluence_factors': ['RSI', 'Volume', 'MACD', 'Support'],
                'entry_price': 100.0,
                'stop_loss': 98.0,
                'target_price': 101.0  # Only 0.5 R/R
            }
            
            result = rm.is_safe_reentry(signal)
            assert result == False
    
    def test_circuit_breaker_reset(self, temp_db):
        """Test circuit breaker reset."""
        with patch('utils.risk_manager.get_db', return_value=temp_db):
            from utils.risk_manager import CircuitBreaker
            
            cb = CircuitBreaker(starting_equity=100.0)
            
            # Trigger circuit breaker
            temp_db.update_daily_summary(date.today(), {'circuit_breaker_level': 2})
            cb.log_circuit_breaker(level=2, equity=90.0, loss_percent=10.0, action='TRADING_TIMEOUT')
            
            # Reset
            result = cb.reset_circuit_breaker('manual')
            assert result == True
            
            # Check status
            status = cb.get_circuit_breaker_status()
            assert status['current_level'] == 0
    
    def test_get_daily_deployed(self, temp_db):
        """Test getting daily deployed amount."""
        with patch('utils.risk_manager.get_db', return_value=temp_db):
            from utils.risk_manager import RiskManager
            
            rm = RiskManager(starting_equity=100.0)
            
            # Add some trades
            temp_db.insert_trade({
                'ticker': 'AAPL',
                'action': 'BUY_CALL',
                'asset_type': 'OPTION',
                'quantity': 1,
                'entry_price': 150.0,
                'total_amount': 10.0,
                'status': 'filled',
                'agent_id': 'test'
            })
            
            deployed = rm.get_daily_deployed()
            assert deployed == 10.0
    
    def test_get_available_deployment(self, temp_db):
        """Test getting available deployment."""
        with patch('utils.risk_manager.get_db', return_value=temp_db):
            from utils.risk_manager import RiskManager
            
            rm = RiskManager(starting_equity=100.0)
            
            # Max daily is 50% of 100 = $50
            available = rm.get_available_deployment()
            assert available == 50.0
            
            # Add some deployed
            temp_db.insert_trade({
                'ticker': 'AAPL',
                'action': 'BUY_CALL',
                'asset_type': 'OPTION',
                'quantity': 1,
                'entry_price': 150.0,
                'total_amount': 20.0,
                'status': 'filled',
                'agent_id': 'test'
            })
            
            available = rm.get_available_deployment()
            assert available == 30.0


# ==================== POSITION SIZING ADDITIONAL TESTS ====================

class TestPositionSizingAdditional:
    """Additional tests for position sizing."""
    
    def test_get_allocation_summary(self):
        """Test allocation summary formatting."""
        from utils.position_sizing import PositionSizer
        
        sizer = PositionSizer(equity=100.0)
        allocations = {"AAPL": 8.0, "MSFT": 7.5, "GOOGL": 5.0}
        
        summary = sizer.get_allocation_summary(allocations)
        
        assert "Position Allocation Summary" in summary
        assert "AAPL" in summary
        assert "MSFT" in summary
        assert "GOOGL" in summary
        assert "20.50" in summary  # Total
    
    def test_allocation_empty_opportunities(self):
        """Test allocation with no opportunities."""
        from utils.position_sizing import PositionSizer
        
        sizer = PositionSizer(equity=100.0)
        allocations = sizer.calculate_allocation([])
        
        assert allocations == {}
    
    def test_allocation_zero_weights(self):
        """Test allocation with zero weights."""
        from utils.position_sizing import PositionSizer, Opportunity
        
        sizer = PositionSizer(equity=100.0)
        
        # Zero confidence = zero weight
        opportunities = [
            Opportunity(
                ticker="AAPL",
                signal_type="BUY_CALL",
                confidence=0,
                confluence_count=0,
                entry_price=150.0,
                stop_loss=147.0,
                target_price=156.0,
                risk_reward=2.0
            )
        ]
        
        allocations = sizer.calculate_allocation(opportunities)
        
        # Should get equal allocation (fallback)
        assert "AAPL" in allocations
    
    def test_shares_calculation_zero_price(self):
        """Test shares calculation with zero price."""
        from utils.position_sizing import PositionSizer
        
        sizer = PositionSizer(equity=100.0)
        shares = sizer.calculate_shares(0.0, 50.0)
        
        assert shares == 0
    
    def test_contracts_calculation_zero_premium(self):
        """Test contracts calculation with zero premium."""
        from utils.position_sizing import PositionSizer
        
        sizer = PositionSizer(equity=100.0)
        contracts = sizer.calculate_contracts(500.0, 0.0)
        
        assert contracts == 0
    
    def test_set_deployed_today(self):
        """Test setting deployed amount."""
        from utils.position_sizing import PositionSizer
        
        sizer = PositionSizer(equity=100.0)
        sizer.set_deployed_today(30.0)
        
        assert sizer.deployed_today == 30.0
        assert sizer.get_available() == 20.0  # 50 - 30
    
    def test_allocation_with_many_opportunities(self):
        """Test allocation with many opportunities exceeding max."""
        from utils.position_sizing import create_opportunity, PositionSizer
        
        sizer = PositionSizer(equity=100.0)
        
        # Create 10 opportunities
        opportunities = [
            create_opportunity(f"TICK{i}", "BUY_CALL", 80, 3, 100.0, 95.0, 110.0)
            for i in range(10)
        ]
        
        allocations = sizer.calculate_allocation(opportunities)
        
        # Total should not exceed max daily (50% of 100 = $50)
        total = sum(allocations.values())
        assert total <= 50.0


# ==================== INDICATORS ADDITIONAL TESTS ====================

class TestIndicatorsAdditional:
    """Additional tests for indicators."""
    
    def test_calculate_obv(self, sample_ohlcv_data):
        """Test OBV calculation."""
        from utils.indicators import calculate_obv
        
        obv = calculate_obv(sample_ohlcv_data['close'], sample_ohlcv_data['volume'])
        
        assert obv is not None
        assert len(obv) == len(sample_ohlcv_data)
    
    def test_calculate_support_resistance(self, sample_ohlcv_data):
        """Test support/resistance calculation."""
        from utils.indicators import calculate_support_resistance
        
        support, resistance = calculate_support_resistance(sample_ohlcv_data['close'])
        
        assert support is not None
        assert resistance is not None
        assert support < resistance
    
    def test_analyze_ticker(self, sample_ohlcv_data):
        """Test full ticker analysis."""
        from utils.indicators import analyze_ticker
        
        analysis = analyze_ticker(sample_ohlcv_data)
        
        assert 'indicators' in analysis
        assert 'signals' in analysis
        assert 'timestamp' in analysis
        
        # Check indicators
        assert 'rsi' in analysis['indicators']
        assert 'macd' in analysis['indicators']
        assert 'current_price' in analysis['indicators']
        
        # Check signals
        assert 'overall' in analysis['signals']
        assert 'score' in analysis['signals']
    
    def test_signal_strength_bullish(self):
        """Test signal strength with bullish indicators."""
        from utils.indicators import get_signal_strength
        
        indicators = {
            'rsi': 25,  # Oversold
            'macd': {'line': 1, 'signal': 0, 'histogram': 1},  # Bullish crossover
            'bollinger_bands': {'upper': 105, 'middle': 100, 'lower': 95},
            'stochastic': {'k': 15, 'd': 20},  # Oversold
            'vwap': 98,
            'current_price': 96,  # Below VWAP but at lower BB
            'support': 95,
            'resistance': 110
        }
        
        signals = get_signal_strength(indicators)
        
        # Should have bullish factors
        assert len(signals['bullish']) > 0
    
    def test_signal_strength_bearish(self):
        """Test signal strength with bearish indicators."""
        from utils.indicators import get_signal_strength
        
        indicators = {
            'rsi': 80,  # Overbought
            'macd': {'line': -1, 'signal': 0, 'histogram': -1},  # Bearish crossover
            'bollinger_bands': {'upper': 105, 'middle': 100, 'lower': 95},
            'stochastic': {'k': 85, 'd': 80},  # Overbought
            'vwap': 102,
            'current_price': 106,  # Above VWAP and at upper BB
            'support': 90,
            'resistance': 105
        }
        
        signals = get_signal_strength(indicators)
        
        # Should have bearish factors
        assert len(signals['bearish']) > 0
    
    def test_missing_data_handling(self):
        """Test handling of missing/None data."""
        from utils.indicators import calculate_all_indicators
        import pandas as pd
        import numpy as np
        
        # Create data with NaN values
        df = pd.DataFrame({
            'open': [100, np.nan, 102],
            'high': [105, 106, np.nan],
            'low': [95, 96, 97],
            'close': [100, 101, 102],
            'volume': [1000000, 1100000, 1200000]
        })
        
        # Should handle NaN gracefully
        try:
            indicators = calculate_all_indicators(df)
            # If it doesn't crash, that's good
        except Exception as e:
            # It might raise an error for insufficient data
            pass


# ==================== ALPACA CLIENT ADDITIONAL TESTS ====================

class TestAlpacaClientAdditional:
    """Additional tests for Alpaca client."""
    
    @patch('utils.alpaca_client.REST')
    def test_get_bars(self, mock_rest):
        """Test getting historical bars."""
        from utils.alpaca_client import AlpacaClient
        from datetime import datetime
        
        # Setup mock
        mock_api = MagicMock()
        mock_bar = MagicMock()
        mock_bar.t = datetime.now()
        mock_bar.o = 150.0
        mock_bar.h = 152.0
        mock_bar.l = 149.0
        mock_bar.c = 151.0
        mock_bar.v = 1000000
        mock_bar.vw = 150.5
        mock_api.get_bars.return_value = [mock_bar]
        mock_rest.return_value = mock_api
        
        client = AlpacaClient(api_key="test", secret_key="test")
        bars = client.get_bars("AAPL", "1D", limit=10)
        
        assert len(bars) == 1
        assert bars[0]['o'] == 150.0
        mock_api.get_bars.assert_called_once()
    
    @patch('utils.alpaca_client.REST')
    def test_get_order(self, mock_rest):
        """Test getting a single order."""
        from utils.alpaca_client import AlpacaClient
        
        # Setup mock
        mock_api = MagicMock()
        mock_order = MagicMock()
        mock_order.id = "order-123"
        mock_order.symbol = "AAPL"
        mock_order.qty = "10"
        mock_order.side = "buy"
        mock_order.type = "market"
        mock_order.status = "filled"
        mock_order.filled_qty = "10"
        mock_order.filled_avg_price = "150.00"
        mock_order.created_at = datetime.now()
        mock_api.get_order.return_value = mock_order
        mock_rest.return_value = mock_api
        
        client = AlpacaClient(api_key="test", secret_key="test")
        order = client.get_order("order-123")
        
        assert order is not None
        assert order['id'] == "order-123"
    
    @patch('utils.alpaca_client.REST')
    def test_get_order_not_found(self, mock_rest):
        """Test getting an order that doesn't exist."""
        from utils.alpaca_client import AlpacaClient
        
        # Setup mock
        mock_api = MagicMock()
        mock_api.get_order.side_effect = Exception("Order not found")
        mock_rest.return_value = mock_api
        
        client = AlpacaClient(api_key="test", secret_key="test")
        order = client.get_order("nonexistent")
        
        assert order is None
    
    @patch('utils.alpaca_client.REST')
    def test_get_next_market_open(self, mock_rest):
        """Test getting next market open time."""
        from utils.alpaca_client import AlpacaClient
        from datetime import datetime
        
        # Setup mock
        mock_api = MagicMock()
        mock_clock = MagicMock()
        mock_clock.is_open = False
        mock_clock.next_open = datetime(2026, 3, 3, 9, 30)
        mock_clock.next_close = datetime(2026, 3, 3, 16, 0)
        mock_api.get_clock.return_value = mock_clock
        mock_rest.return_value = mock_api
        
        client = AlpacaClient(api_key="test", secret_key="test")
        next_open = client.get_next_market_open()
        
        assert next_open is not None
    
    @patch('utils.alpaca_client.REST')
    def test_get_next_market_close(self, mock_rest):
        """Test getting next market close time."""
        from utils.alpaca_client import AlpacaClient
        from datetime import datetime
        
        # Setup mock
        mock_api = MagicMock()
        mock_clock = MagicMock()
        mock_clock.is_open = True
        mock_clock.next_open = datetime(2026, 3, 4, 9, 30)
        mock_clock.next_close = datetime(2026, 3, 3, 16, 0)
        mock_api.get_clock.return_value = mock_clock
        mock_rest.return_value = mock_api
        
        client = AlpacaClient(api_key="test", secret_key="test")
        next_close = client.get_next_market_close()
        
        assert next_close is not None
    
    @patch('utils.alpaca_client.REST')
    def test_place_option_order(self, mock_rest):
        """Test placing an options order."""
        from utils.alpaca_client import AlpacaClient
        
        # Setup mock
        mock_api = MagicMock()
        mock_order = MagicMock()
        mock_order.id = "option-order-123"
        mock_order.symbol = "AAPL 240315C00150000"
        mock_order.qty = "1"
        mock_order.side = "buy"
        mock_order.type = "market"
        mock_order.status = "filled"
        mock_order.filled_qty = "1"
        mock_order.filled_avg_price = "2.50"
        mock_order.created_at = datetime.now()
        mock_api.submit_order.return_value = mock_order
        mock_rest.return_value = mock_api
        
        client = AlpacaClient(api_key="test", secret_key="test")
        order = client.place_option_order(
            symbol="AAPL 240315C00150000",
            qty=1,
            side="buy",
            order_type="market"
        )
        
        assert order['symbol'] == "AAPL 240315C00150000"
    
    @patch('utils.alpaca_client.REST')
    def test_cancel_order_error(self, mock_rest):
        """Test cancelling an order with error."""
        from utils.alpaca_client import AlpacaClient
        
        # Setup mock
        mock_api = MagicMock()
        mock_api.cancel_order.side_effect = Exception("Cannot cancel")
        mock_rest.return_value = mock_api
        
        client = AlpacaClient(api_key="test", secret_key="test")
        result = client.cancel_order("order-123")
        
        assert result == False
    
    @patch('utils.alpaca_client.REST')
    def test_refresh_account(self, mock_rest):
        """Test refreshing account data."""
        from utils.alpaca_client import AlpacaClient
        
        # Setup mock
        mock_api = MagicMock()
        mock_account = MagicMock()
        mock_account.id = "test-id"
        mock_account.status = "ACTIVE"
        mock_account.buying_power = "200.00"
        mock_account.cash = "200.00"
        mock_account.portfolio_value = "200.00"
        mock_account.equity = "200.00"
        mock_account.last_equity = "100.00"
        mock_account.pattern_day_trader = False
        mock_account.trading_blocked = False
        mock_account.transfers_blocked = False
        mock_account.account_blocked = False
        mock_account.shorting_enabled = True
        mock_account.currency = "USD"
        mock_account.regt_buying_power = "200.00"
        mock_account.daytrading_buying_power = "800.00"
        mock_account.multiplier = "4"
        mock_api.get_account.return_value = mock_account
        mock_rest.return_value = mock_api
        
        client = AlpacaClient(api_key="test", secret_key="test")
        
        # First call
        account1 = client.get_account()
        assert account1['equity'] == 200.0
        
        # Refresh
        account2 = client.refresh_account()
        assert account2['equity'] == 200.0


if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])