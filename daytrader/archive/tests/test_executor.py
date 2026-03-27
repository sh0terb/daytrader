"""
Executor Agent E2E Tests
Task: EXC-010 - End-to-end tests for executor modules

Tests all executor components:
- Circuit breaker
- Position enforcer
- Alpaca orders
- Discord trade notifier
- Recap generator
- Trade logger
"""

import pytest
import os
import sys
import json
from datetime import datetime, timedelta
from unittest.mock import Mock, patch, MagicMock

# Add parent directory to path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from utils.circuit_breaker import CircuitBreaker, CircuitBreakerType, CircuitBreakerStatus, CircuitBreakerAction
from utils.position_enforcer import PositionEnforcer, PositionRule, PositionViolation, ViolationType
from utils.alpaca_orders import OrderManager, OrderRequest, OrderType, OrderSide, TimeInForce
from utils.discord_trade_notifier import TradeNotifier, TradeNotification, NotificationType
from utils.recap_generator import RecapGenerator, DailyRecap, PerformanceMetrics, TradeSummary
from utils.trade_logger import TradeLogger, Trade, TradeStatus, TradeSide, Position


class TestCircuitBreaker:
    """Tests for circuit_breaker module"""
    
    def test_circuit_breaker_init(self):
        """Test CircuitBreaker initialization"""
        cb = CircuitBreaker(account_value=10000)
        assert cb is not None
        assert cb.account_value == 10000
        assert len(cb._configs) > 0
    
    def test_daily_loss_breaker(self):
        """Test daily loss circuit breaker"""
        cb = CircuitBreaker(account_value=10000)
        
        # Configure with $500 limit
        cb.configure(CircuitBreakerType.DAILY_LOSS, 
                    type('Config', (), {
                        'breaker_type': CircuitBreakerType.DAILY_LOSS,
                        'threshold': 500,
                        'action': CircuitBreakerAction.HALT_NEW_TRADES,
                        'cooldown_minutes': 60,
                        'auto_reset': True
                    })())
        
        # Check with loss below threshold
        all_clear, events = cb.check({"daily_pnl": -400})
        assert all_clear == True
        
        # Check with loss above threshold
        all_clear, events = cb.check({"daily_pnl": -600})
        assert len(events) > 0
        assert events[0].breaker_type == CircuitBreakerType.DAILY_LOSS
    
    def test_can_trade_check(self):
        """Test can_trade method"""
        cb = CircuitBreaker(account_value=10000)
        
        # Should be able to trade initially
        can_trade, reason = cb.can_trade()
        assert can_trade == True
        
        # Trip the breaker
        cb.check({"daily_pnl": -1000})
        
        # Should not be able to trade now
        can_trade, reason = cb.can_trade()
        assert can_trade == False
    
    def test_force_reset(self):
        """Test force reset of circuit breaker"""
        cb = CircuitBreaker(account_value=10000)
        
        # Trip the breaker
        cb.check({"daily_pnl": -1000})
        
        # Force reset
        event = cb.force_reset(CircuitBreakerType.DAILY_LOSS)
        assert event.new_status == CircuitBreakerStatus.ACTIVE
    
    def test_get_status(self):
        """Test getting circuit breaker status"""
        cb = CircuitBreaker(account_value=10000)
        
        status = cb.get_status()
        assert "daily_loss" in status
        assert "drawdown" in status


class TestPositionEnforcer:
    """Tests for position_enforcer module"""
    
    def test_position_enforcer_init(self):
        """Test PositionEnforcer initialization"""
        enforcer = PositionEnforcer(account_value=10000)
        assert enforcer is not None
        assert enforcer.account_value == 10000
        assert len(enforcer.rules) > 0
    
    def test_check_position_within_limits(self):
        """Test position check within limits"""
        enforcer = PositionEnforcer(account_value=10000)
        
        result = enforcer.check_position("AAPL", 10, 150.0)
        
        assert result.approved == True
        assert result.approved_size == 10
    
    def test_check_position_exceeds_value(self):
        """Test position check exceeds max value"""
        enforcer = PositionEnforcer(account_value=10000)
        enforcer.configure_rule("max_position_value", 1000)  # $1000 max
        
        result = enforcer.check_position("AAPL", 100, 150.0)  # $15000 position
        
        assert len(result.violations) > 0
        assert any(v.violation_type == ViolationType.MAX_POSITION_SIZE for v in result.violations)
    
    def test_check_position_exceeds_percentage(self):
        """Test position check exceeds max percentage"""
        enforcer = PositionEnforcer(account_value=10000)
        enforcer.configure_rule("max_position_pct", 10)  # 10% max
        
        result = enforcer.check_position("AAPL", 100, 150.0)  # $15000 = 150%
        
        assert len(result.violations) > 0
    
    def test_position_reduction(self):
        """Test position size reduction"""
        enforcer = PositionEnforcer(account_value=10000)
        enforcer.configure_rule("max_position_value", 1000)
        enforcer.rules["max_position_value"].action = Mock(return_value=Mock(value="reduce"))
        
        result = enforcer.check_position("AAPL", 100, 15.0)  # $1500 position, limit $1000
        
        # Should have reduced position
        assert result.approved_size < 100 or result.approved == False
    
    def test_update_positions(self):
        """Test updating positions"""
        enforcer = PositionEnforcer(account_value=10000)
        
        positions = [
            {"symbol": "AAPL", "qty": 10, "avg_price": 150, "market_value": 1500, "sector": "Technology"},
            {"symbol": "MSFT", "qty": 5, "avg_price": 300, "market_value": 1500, "sector": "Technology"},
        ]
        
        enforcer.update_positions(positions)
        
        assert len(enforcer.positions) == 2
        assert enforcer.positions["AAPL"]["qty"] == 10
    
    def test_get_approved_size(self):
        """Test getting approved position size"""
        enforcer = PositionEnforcer(account_value=10000)
        
        # Get size with stop loss
        size = enforcer.get_approved_size("AAPL", 150.0, risk_percent=1.0, stop_loss=147.0)
        
        assert size > 0
        # With $100 account, 1% risk = $100, risk per share = $3, so ~33 shares
        # But with $10000 account, 1% = $100, risk = $3, so ~33 shares


class TestOrderManager:
    """Tests for alpaca_orders module"""
    
    def test_order_manager_init(self):
        """Test OrderManager initialization"""
        manager = OrderManager()
        assert manager is not None
    
    def test_order_request_creation(self):
        """Test OrderRequest creation"""
        request = OrderRequest(
            symbol="AAPL",
            side=OrderSide.BUY,
            qty=100,
            order_type=OrderType.MARKET,
            time_in_force=TimeInForce.DAY
        )
        
        assert request.symbol == "AAPL"
        assert request.side == OrderSide.BUY
        assert request.qty == 100
    
    def test_order_request_validation(self):
        """Test order request validation"""
        manager = OrderManager()
        
        # Valid order
        request = OrderRequest(
            symbol="AAPL",
            side=OrderSide.BUY,
            qty=100,
            order_type=OrderType.MARKET,
            time_in_force=TimeInForce.DAY
        )
        
        valid, msg = manager._validate_order(request)
        assert valid == True
        
        # Invalid order - zero quantity
        request.qty = 0
        valid, msg = manager._validate_order(request)
        assert valid == False
        
        # Limit order without limit price
        request.qty = 100
        request.order_type = OrderType.LIMIT
        valid, msg = manager._validate_order(request)
        assert valid == False
    
    def test_order_to_alpaca_dict(self):
        """Test converting order to Alpaca format"""
        request = OrderRequest(
            symbol="AAPL",
            side=OrderSide.BUY,
            qty=100,
            order_type=OrderType.LIMIT,
            time_in_force=TimeInForce.DAY,
            limit_price=150.0
        )
        
        alpaca_dict = request.to_alpaca_dict()
        
        assert alpaca_dict["symbol"] == "AAPL"
        assert alpaca_dict["side"] == "buy"
        assert alpaca_dict["qty"] == "100"
        assert alpaca_dict["type"] == "limit"
        assert alpaca_dict["limit_price"] == "150.0"
    
    def test_submit_order_mock(self):
        """Test submitting order (mocked)"""
        manager = OrderManager()
        
        request = OrderRequest(
            symbol="AAPL",
            side=OrderSide.BUY,
            qty=10,
            order_type=OrderType.MARKET,
            time_in_force=TimeInForce.DAY
        )
        
        result = manager.submit_order(request)
        
        # Mock submission should succeed
        assert result.success == True
        assert result.order is not None


class TestTradeNotifier:
    """Tests for discord_trade_notifier module"""
    
    def test_notifier_init(self):
        """Test TradeNotifier initialization"""
        notifier = TradeNotifier()
        assert notifier is not None
        assert len(notifier.channels) > 0
    
    def test_trade_notification_creation(self):
        """Test TradeNotification creation"""
        notification = TradeNotification(
            notification_type=NotificationType.TRADE_OPENED,
            title="Test Trade",
            message="Test message",
            symbol="AAPL",
            side="buy",
            qty=100,
            price=150.0
        )
        
        assert notification.symbol == "AAPL"
        assert notification.side == "buy"
        assert notification.qty == 100
    
    def test_notification_to_embed(self):
        """Test converting notification to Discord embed"""
        notification = TradeNotification(
            notification_type=NotificationType.TRADE_OPENED,
            title="Trade Opened",
            message="Buy order executed",
            symbol="AAPL",
            side="buy",
            qty=100,
            price=150.0
        )
        
        embed = notification.to_embed()
        
        assert embed["title"] == "Trade Opened"
        assert "Symbol" in str(embed["fields"])
        assert "AAPL" in str(embed["fields"])
    
    def test_notify_trade_opened(self):
        """Test trade opened notification"""
        notifier = TradeNotifier()
        
        # Mock the discord send
        with patch.object(notifier, '_send_notification', return_value=True):
            result = notifier.notify_trade_opened(
                symbol="AAPL",
                side="buy",
                qty=100,
                price=150.0
            )
            
            assert result == True
    
    def test_notify_trade_closed(self):
        """Test trade closed notification"""
        notifier = TradeNotifier()
        
        with patch.object(notifier, '_send_notification', return_value=True):
            result = notifier.notify_trade_closed(
                symbol="AAPL",
                side="buy",
                qty=100,
                entry_price=150.0,
                exit_price=155.0,
                pnl=500.0,
                pnl_percent=3.33
            )
            
            assert result == True


class TestRecapGenerator:
    """Tests for recap_generator module"""
    
    def test_generator_init(self):
        """Test RecapGenerator initialization"""
        generator = RecapGenerator(account_value=10000)
        assert generator is not None
        assert generator.account_value == 10000
    
    def test_generate_daily_recap(self):
        """Test generating daily recap"""
        generator = RecapGenerator(account_value=10000)
        
        recap = generator.generate_daily_recap()
        
        assert recap is not None
        assert recap.date is not None
        assert recap.metrics is not None
    
    def test_performance_metrics_empty(self):
        """Test performance metrics with no trades"""
        generator = RecapGenerator(account_value=10000)
        
        metrics = generator._calculate_metrics([])
        
        assert metrics.total_trades == 0
        assert metrics.win_rate == 0
        assert metrics.total_pnl == 0
    
    def test_performance_metrics_with_trades(self):
        """Test performance metrics with trades"""
        generator = RecapGenerator(account_value=10000)
        
        trades = [
            TradeSummary(
                symbol="AAPL",
                side="buy",
                entry_price=150.0,
                exit_price=155.0,
                qty=100,
                pnl=500.0,
                pnl_percent=3.33,
                entry_time=datetime.now() - timedelta(hours=2),
                exit_time=datetime.now(),
                hold_time=timedelta(hours=2),
                strategy="momentum",
                result=TradeResult.WIN
            ),
            TradeSummary(
                symbol="MSFT",
                side="buy",
                entry_price=300.0,
                exit_price=295.0,
                qty=50,
                pnl=-250.0,
                pnl_percent=-1.67,
                entry_time=datetime.now() - timedelta(hours=1),
                exit_time=datetime.now(),
                hold_time=timedelta(hours=1),
                strategy="momentum",
                result=TradeResult.LOSS
            )
        ]
        
        metrics = generator._calculate_metrics(trades)
        
        assert metrics.total_trades == 2
        assert metrics.winning_trades == 1
        assert metrics.losing_trades == 1
        assert metrics.win_rate == 50.0
        assert metrics.total_pnl == 250.0
    
    def test_recap_to_markdown(self):
        """Test converting recap to markdown"""
        generator = RecapGenerator(account_value=10000)
        
        recap = generator.generate_daily_recap()
        markdown = recap.to_markdown()
        
        assert "Daily Trading Recap" in markdown
        assert "Performance Summary" in markdown


class TestTradeLogger:
    """Tests for trade_logger module"""
    
    @pytest.fixture
    def logger(self):
        """Create in-memory database for tests"""
        return TradeLogger(":memory:")
    
    def test_logger_init(self, logger):
        """Test TradeLogger initialization"""
        assert logger is not None
    
    def test_log_trade_open(self, logger):
        """Test logging trade open"""
        trade_id = logger.log_trade_open(
            symbol="AAPL",
            side="buy",
            qty=100,
            price=150.0,
            strategy="momentum"
        )
        
        assert trade_id > 0
    
    def test_log_trade_close(self, logger):
        """Test logging trade close"""
        # Open trade first
        trade_id = logger.log_trade_open(
            symbol="AAPL",
            side="buy",
            qty=100,
            price=150.0
        )
        
        # Close trade
        trade = logger.log_trade_close(trade_id, exit_price=155.0, fees=1.0)
        
        assert trade.status == TradeStatus.CLOSED
        assert trade.pnl is not None
        assert trade.exit_price == 155.0
    
    def test_get_trade(self, logger):
        """Test getting a trade by ID"""
        trade_id = logger.log_trade_open(
            symbol="AAPL",
            side="buy",
            qty=100,
            price=150.0
        )
        
        trade = logger.get_trade(trade_id)
        
        assert trade is not None
        assert trade.symbol == "AAPL"
        assert trade.status == TradeStatus.OPEN
    
    def test_get_open_trades(self, logger):
        """Test getting open trades"""
        # Open some trades
        logger.log_trade_open("AAPL", "buy", 100, 150.0)
        logger.log_trade_open("MSFT", "buy", 50, 300.0)
        
        open_trades = logger.get_open_trades()
        
        assert len(open_trades) >= 2
    
    def test_calculate_daily_pnl(self, logger):
        """Test calculating daily P&L"""
        # Open and close a trade
        trade_id = logger.log_trade_open("AAPL", "buy", 100, 150.0)
        logger.log_trade_close(trade_id, exit_price=155.0, fees=1.0)
        
        daily_pnl = logger.calculate_daily_pnl()
        
        assert daily_pnl.trades >= 1
        assert daily_pnl.realized_pnl > 0


class TestIntegration:
    """Integration tests for executor modules"""
    
    def test_trade_execution_workflow(self):
        """Test complete trade execution workflow"""
        # Initialize components
        cb = CircuitBreaker(account_value=10000)
        enforcer = PositionEnforcer(account_value=10000)
        
        # Check circuit breakers
        can_trade, _ = cb.can_trade()
        assert can_trade == True
        
        # Check position size
        result = enforcer.check_position("AAPL", 10, 150.0)
        assert result.approved == True
        
        # Get approved size
        approved_size = enforcer.get_approved_size("AAPL", 150.0, risk_percent=1.0, stop_loss=147.0)
        assert approved_size > 0
    
    def test_risk_management_workflow(self):
        """Test risk management workflow"""
        cb = CircuitBreaker(account_value=10000)
        enforcer = PositionEnforcer(account_value=10000)
        
        # Simulate daily loss
        metrics = {
            "daily_pnl": -600,
            "account_value": 10000,
            "open_positions": 3,
            "consecutive_losses": 2
        }
        
        all_clear, events = cb.check(metrics)
        
        # Should have triggered daily loss breaker
        daily_loss_events = [e for e in events if e.breaker_type == CircuitBreakerType.DAILY_LOSS]
        assert len(daily_loss_events) > 0
        
        # Check position should be blocked now
        can_trade, _ = cb.can_trade()
        assert can_trade == False
    
    def test_notification_workflow(self):
        """Test notification workflow"""
        notifier = TradeNotifier()
        
        # Mock send
        with patch.object(notifier, '_send_notification', return_value=True):
            # Open trade notification
            result = notifier.notify_trade_opened(
                symbol="AAPL",
                side="buy",
                qty=100,
                price=150.0
            )
            assert result == True
            
            # Close trade notification
            result = notifier.notify_trade_closed(
                symbol="AAPL",
                side="buy",
                qty=100,
                entry_price=150.0,
                exit_price=155.0,
                pnl=500.0,
                pnl_percent=3.33
            )
            assert result == True


# Run tests
if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])