#!/usr/bin/env python3
"""
Test Suite for DayTrader Foundation Modules
Comprehensive unit tests for db, indicators, position_sizing, risk_manager, and discord_notifier.

Run with: pytest tests/ -v --cov=utils --cov-report=term-missing

Author: DayTrader Agent System
Version: 1.0
"""

import pytest
import sys
import os
from datetime import date, datetime
from unittest.mock import Mock, patch, MagicMock

# Add parent directory to path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from utils.db import Database, get_db
from utils.indicators import (
    calculate_rsi, calculate_macd, calculate_vwap, calculate_bollinger_bands,
    calculate_sma, calculate_ema, calculate_atr, calculate_stochastic,
    calculate_obv, calculate_support_resistance, calculate_all_indicators,
    get_signal_strength, analyze_ticker
)
from utils.position_sizing import PositionSizer, Opportunity, create_opportunity, get_position_sizer
from utils.risk_manager import RiskManager, CircuitBreaker, get_risk_manager

# Note: Fixtures are defined in conftest.py

class TestDatabase:
    """Tests for the Database module."""
    
    def test_database_initialization(self, temp_db):
        """Test that database initializes correctly."""
        config = temp_db.get_config()
        assert config is not None
        assert 'starting_equity' in config
        assert config['starting_equity'] == '100.00'
    
    def test_insert_and_get_trade(self, temp_db):
        """Test inserting and retrieving a trade."""
        trade = {
            'ticker': 'AAPL',
            'action': 'BUY_CALL',
            'asset_type': 'OPTION',
            'quantity': 1,
            'entry_price': 150.25,
            'total_amount': 10.00,
            'status': 'filled',
            'agent_id': 'test-agent'
        }
        
        trade_id = temp_db.insert_trade(trade)
        assert trade_id is not None
        assert trade_id > 0
        
        retrieved = temp_db.get_trade(trade_id)
        assert retrieved is not None
        assert retrieved['ticker'] == 'AAPL'
        assert retrieved['action'] == 'BUY_CALL'
    
    def test_update_trade_status(self, temp_db):
        """Test updating trade status."""
        trade = {
            'ticker': 'AAPL',
            'action': 'BUY_CALL',
            'asset_type': 'OPTION',
            'quantity': 1,
            'entry_price': 150.0,
            'total_amount': 10.0,
            'status': 'filled',
            'agent_id': 'test-agent'
        }
        
        trade_id = temp_db.insert_trade(trade)
        temp_db.update_trade_status(trade_id, 'closed', exit_price=155.0, pnl=5.0)
        
        updated = temp_db.get_trade(trade_id)
        assert updated['status'] == 'closed'
        assert float(updated['exit_price']) == 155.0
        assert float(updated['pnl']) == 5.0
    
    def test_position_management(self, temp_db):
        """Test position CRUD operations."""
        position = {
            'ticker': 'AAPL',
            'asset_type': 'STOCK',
            'quantity': 100,
            'avg_entry_price': 150.0
        }
        
        pos_id = temp_db.insert_position(position)
        assert pos_id is not None
        
        retrieved = temp_db.get_position('AAPL')
        assert retrieved is not None
        assert retrieved['ticker'] == 'AAPL'
        assert float(retrieved['quantity']) == 100
        
        # Update position
        temp_db.update_position('AAPL', {'quantity': 150, 'current_price': 155.0})
        updated = temp_db.get_position('AAPL')
        assert float(updated['quantity']) == 150
        
        # Delete position
        temp_db.delete_position('AAPL')
        assert temp_db.get_position('AAPL') is None
    
    def test_daily_summary(self, temp_db):
        """Test daily summary operations."""
        summary = temp_db.get_or_create_daily_summary()
        
        assert summary is not None
        assert summary['date'] == date.today().isoformat()
        assert float(summary['starting_equity']) == 100.0
        
        # Update summary
        temp_db.update_daily_summary(date.today(), {
            'ending_equity': 105.0,
            'realized_pnl': 5.0,
            'total_trades': 3,
            'winning_trades': 2
        })
        
        updated = temp_db.get_or_create_daily_summary()
        assert float(updated['ending_equity']) == 105.0
        assert float(updated['realized_pnl']) == 5.0
    
    def test_signal_management(self, temp_db):
        """Test signal CRUD operations."""
        signal = {
            'ticker': 'AAPL',
            'signal_type': 'BUY_CALL',
            'entry_price': 150.0,
            'stop_loss': 147.0,
            'target_price': 156.0,
            'position_size': 10.0,
            'confidence': 85,
            'confluence_factors': ['RSI oversold', 'Volume spike'],
            'risk_reward': 2.0
        }
        
        signal_id = temp_db.insert_signal(signal)
        assert signal_id is not None
        assert signal_id.startswith('sig-')
        
        # Get pending signals
        pending = temp_db.get_pending_signals()
        assert len(pending) == 1
        assert pending[0]['ticker'] == 'AAPL'
        
        # Update signal status
        temp_db.update_signal_status(signal_id, 'executed', executed_trade_id=1)
        pending = temp_db.get_pending_signals()
        assert len(pending) == 0
    
    def test_circuit_breaker_log(self, temp_db):
        """Test circuit breaker logging."""
        log_id = temp_db.log_circuit_breaker(
            level=1,
            equity=95.0,
            loss_percent=5.0,
            action='CONSERVATIVE_MODE',
            notes='5% loss threshold reached'
        )
        
        assert log_id is not None
        
        status = temp_db.get_circuit_breaker_status()
        assert status['current_level'] == 0  # Daily summary level
        
    def test_config_management(self, temp_db):
        """Test configuration management."""
        # Get existing config
        config = temp_db.get_config()
        assert 'starting_equity' in config
        
        # Set new config
        temp_db.set_config('test_key', 'test_value', 'test_agent')
        config = temp_db.get_config()
        assert config['test_key'] == 'test_value'
    
    def test_heartbeat_logging(self, temp_db):
        """Test agent heartbeat logging."""
        temp_db.log_heartbeat(
            agent_id='test-agent',
            status='active',
            equity=100.0,
            positions_count=2,
            pending_signals=3
        )
        
        last = temp_db.get_last_heartbeat('test-agent')
        assert last is not None
        assert last['agent_id'] == 'test-agent'
        assert last['status'] == 'active'


# ==================== INDICATORS TESTS ====================

class TestIndicators:
    """Tests for the indicators module."""
    
    def test_calculate_rsi(self, sample_ohlcv_data):
        """Test RSI calculation."""
        rsi = calculate_rsi(sample_ohlcv_data['close'])
        
        assert rsi is not None
        assert len(rsi) == len(sample_ohlcv_data)
        # RSI should be between 0 and 100 (after warm-up period)
        valid_rsi = rsi.dropna()
        assert all(0 <= val <= 100 for val in valid_rsi)
    
    def test_calculate_macd(self, sample_ohlcv_data):
        """Test MACD calculation."""
        macd_line, signal_line, histogram = calculate_macd(sample_ohlcv_data['close'])
        
        assert macd_line is not None
        assert signal_line is not None
        assert histogram is not None
        assert len(macd_line) == len(sample_ohlcv_data)
    
    def test_calculate_vwap(self, sample_ohlcv_data):
        """Test VWAP calculation."""
        vwap = calculate_vwap(
            sample_ohlcv_data['high'],
            sample_ohlcv_data['low'],
            sample_ohlcv_data['close'],
            sample_ohlcv_data['volume']
        )
        
        assert vwap is not None
        assert len(vwap) == len(sample_ohlcv_data)
        # VWAP should be positive
        valid_vwap = vwap.dropna()
        assert all(val > 0 for val in valid_vwap)
    
    def test_calculate_bollinger_bands(self, sample_ohlcv_data):
        """Test Bollinger Bands calculation."""
        upper, middle, lower = calculate_bollinger_bands(sample_ohlcv_data['close'])
        
        assert upper is not None
        assert middle is not None
        assert lower is not None
        # Upper should be above middle, middle above lower
        for i in range(25, len(sample_ohlcv_data)):
            assert upper.iloc[i] >= middle.iloc[i]
            assert middle.iloc[i] >= lower.iloc[i]
    
    def test_calculate_sma(self, sample_ohlcv_data):
        """Test SMA calculation."""
        sma = calculate_sma(sample_ohlcv_data['close'], period=20)
        
        assert sma is not None
        assert len(sma) == len(sample_ohlcv_data)
    
    def test_calculate_ema(self, sample_ohlcv_data):
        """Test EMA calculation."""
        ema = calculate_ema(sample_ohlcv_data['close'], period=20)
        
        assert ema is not None
        assert len(ema) == len(sample_ohlcv_data)
    
    def test_calculate_atr(self, sample_ohlcv_data):
        """Test ATR calculation."""
        atr = calculate_atr(
            sample_ohlcv_data['high'],
            sample_ohlcv_data['low'],
            sample_ohlcv_data['close']
        )
        
        assert atr is not None
        assert len(atr) == len(sample_ohlcv_data)
        # ATR should be positive
        valid_atr = atr.dropna()
        assert all(val > 0 for val in valid_atr)
    
    def test_calculate_stochastic(self, sample_ohlcv_data):
        """Test Stochastic calculation."""
        k, d = calculate_stochastic(
            sample_ohlcv_data['high'],
            sample_ohlcv_data['low'],
            sample_ohlcv_data['close']
        )
        
        assert k is not None
        assert d is not None
        # Stochastic should be between 0 and 100
        valid_k = k.dropna()
        assert all(0 <= val <= 100 for val in valid_k)
    
    def test_calculate_all_indicators(self, sample_ohlcv_data):
        """Test calculate_all_indicators function."""
        indicators = calculate_all_indicators(sample_ohlcv_data)
        
        assert indicators is not None
        assert 'rsi' in indicators
        assert 'macd' in indicators
        assert 'vwap' in indicators
        assert 'bollinger_bands' in indicators
        assert 'current_price' in indicators
    
    def test_get_signal_strength(self, sample_ohlcv_data):
        """Test signal strength analysis."""
        indicators = calculate_all_indicators(sample_ohlcv_data)
        signals = get_signal_strength(indicators)
        
        assert signals is not None
        assert 'bullish' in signals
        assert 'bearish' in signals
        assert 'neutral' in signals
        assert 'score' in signals
        assert 'overall' in signals
        assert signals['overall'] in ['bullish', 'bearish', 'neutral']


# ==================== POSITION SIZING TESTS ====================

class TestPositionSizing:
    """Tests for the position sizing module."""
    
    def test_opportunity_creation(self):
        """Test creating an opportunity."""
        opp = create_opportunity(
            ticker="AAPL",
            signal_type="BUY_CALL",
            confidence=85,
            confluence_count=3,
            entry_price=150.0,
            stop_loss=147.0,
            target_price=156.0
        )
        
        assert opp.ticker == "AAPL"
        assert opp.signal_type == "BUY_CALL"
        assert opp.confidence == 85
        assert opp.confluence_count == 3
        assert opp.risk_reward > 0
    
    def test_position_sizer_initialization(self):
        """Test position sizer initialization."""
        sizer = PositionSizer(equity=100.0)
        
        assert sizer.equity == 100.0
        assert sizer.max_daily_deployment == 0.5
        assert sizer.max_per_trade == 0.1
    
    def test_max_values(self):
        """Test max daily and per-trade calculations."""
        sizer = PositionSizer(equity=100.0)
        
        assert sizer.get_max_daily() == 50.0
        assert sizer.get_max_per_trade() == 10.0
    
    def test_allocation_single_opportunity(self):
        """Test allocation for a single opportunity."""
        sizer = PositionSizer(equity=100.0)
        opp = create_opportunity("AAPL", "BUY_CALL", 85, 3, 150.0, 147.0, 156.0)
        
        allocations = sizer.calculate_allocation([opp])
        
        assert "AAPL" in allocations
        assert allocations["AAPL"] <= 10.0  # Max per trade
    
    def test_allocation_multiple_opportunities(self, sample_opportunities):
        """Test allocation across multiple opportunities."""
        sizer = PositionSizer(equity=100.0)
        allocations = sizer.calculate_allocation(sample_opportunities)
        
        # Should have allocations
        assert len(allocations) > 0
        
        # Total should not exceed max daily
        total = sum(allocations.values())
        assert total <= 50.0
        
        # Each should not exceed max per trade
        for ticker, amount in allocations.items():
            assert amount <= 10.0
    
    def test_allocation_with_deployed_amount(self, sample_opportunities):
        """Test allocation with already deployed amount."""
        sizer = PositionSizer(equity=100.0)
        sizer.set_deployed_today(40.0)  # $40 already deployed
        
        allocations = sizer.calculate_allocation(sample_opportunities)
        
        # Total should not exceed available ($50 - $40 = $10)
        total = sum(allocations.values())
        assert total <= 10.0
    
    def test_allocation_respects_max_per_trade(self):
        """Test that allocation respects max per trade limit."""
        sizer = PositionSizer(equity=100.0)
        
        # Create high-confidence opportunity that would exceed max
        opp = create_opportunity("AAPL", "BUY_CALL", 100, 10, 150.0, 147.0, 156.0)
        
        allocations = sizer.calculate_allocation([opp])
        
        # Should be capped at max per trade (10% of 100 = $10)
        assert allocations["AAPL"] <= 10.0
    
    def test_validate_allocation(self):
        """Test allocation validation."""
        sizer = PositionSizer(equity=100.0)
        
        # Valid allocation
        valid_alloc = {"AAPL": 8.0, "MSFT": 7.0}
        result = sizer.validate_allocation(valid_alloc)
        assert result['valid'] == True
        
        # Invalid - exceeds per trade
        invalid_alloc = {"AAPL": 15.0}
        result = sizer.validate_allocation(invalid_alloc)
        assert result['valid'] == False
        
        # Invalid - exceeds daily
        invalid_alloc2 = {"AAPL": 10.0, "MSFT": 10.0, "GOOGL": 10.0, 
                         "AMZN": 10.0, "TSLA": 10.0, "META": 10.0}
        result = sizer.validate_allocation(invalid_alloc2)
        assert result['valid'] == False
    
    def test_shares_calculation(self):
        """Test shares calculation from allocation."""
        sizer = PositionSizer(equity=100.0)
        
        shares = sizer.calculate_shares(150.0, 50.0)
        assert shares == 3  # $150 / $50 = 3 shares
    
    def test_contracts_calculation(self):
        """Test option contracts calculation."""
        sizer = PositionSizer(equity=100.0)
        
        # Each contract = 100 shares
        contracts = sizer.calculate_contracts(500.0, 2.5)  # $500 allocation, $2.50 premium
        assert contracts == 2  # $500 / ($2.50 * 100) = 2 contracts


# ==================== RISK MANAGER TESTS ====================

class TestRiskManager:
    """Tests for the risk manager module."""
    
    def test_circuit_breaker_initialization(self, temp_db):
        """Test circuit breaker initialization."""
        # Patch the database to use temp_db
        with patch('utils.risk_manager.get_db', return_value=temp_db):
            cb = CircuitBreaker(starting_equity=100.0)
            
            assert cb.starting_equity == 100.0
            assert cb.threshold_5 == 5
            assert cb.threshold_10 == 10
            assert cb.threshold_15 == 15
    
    def test_circuit_breaker_levels(self, temp_db):
        """Test circuit breaker level detection."""
        with patch('utils.risk_manager.get_db', return_value=temp_db):
            cb = CircuitBreaker(starting_equity=100.0)
            
            # No loss - level 0
            level, equity, loss = cb.get_circuit_breaker_level()
            assert level == 0
            
            # Simulate losses by updating daily summary
            temp_db.update_daily_summary(date.today(), {'ending_equity': 95.0})
            level, equity, loss = cb.get_circuit_breaker_level()
            assert level == 1  # 5% loss
            
            temp_db.update_daily_summary(date.today(), {'ending_equity': 90.0})
            level, equity, loss = cb.get_circuit_breaker_level()
            assert level == 2  # 10% loss
            
            temp_db.update_daily_summary(date.today(), {'ending_equity': 85.0})
            level, equity, loss = cb.get_circuit_breaker_level()
            assert level == 3  # 15% loss
    
    def test_circuit_breaker_check(self, temp_db):
        """Test circuit breaker check."""
        with patch('utils.risk_manager.get_db', return_value=temp_db):
            cb = CircuitBreaker(starting_equity=100.0)
            
            result = cb.check_circuit_breaker()
            
            assert 'triggered' in result
            assert 'level' in result
            assert 'can_trade' in result
            assert 'message' in result
    
    def test_risk_manager_position_validation(self, temp_db):
        """Test position size validation."""
        with patch('utils.risk_manager.get_db', return_value=temp_db):
            rm = RiskManager(starting_equity=100.0)
            
            # Valid position
            is_valid, msg, adjusted = rm.validate_position_size(8.0, 100.0)
            assert is_valid == True
            assert adjusted == 8.0
            
            # Position exceeds max per trade
            is_valid, msg, adjusted = rm.validate_position_size(15.0, 100.0)
            assert is_valid == False
            assert adjusted == 10.0  # Capped at max
    
    def test_risk_manager_trade_validation(self, temp_db):
        """Test trade signal validation."""
        with patch('utils.risk_manager.get_db', return_value=temp_db):
            rm = RiskManager(starting_equity=100.0)
            
            signal = {
                'position_size': 8.0,
                'confidence': 85,
                'entry_price': 150.0,
                'stop_loss': 147.0,
                'target_price': 156.0,
                'confluence_factors': ['RSI', 'Volume']
            }
            
            is_valid, msg = rm.validate_trade(signal, equity=100.0)
            assert is_valid == True, f"Expected valid trade, got: {msg}"
    
    def test_position_size_calculation(self, temp_db):
        """Test dynamic position size calculation."""
        with patch('utils.risk_manager.get_db', return_value=temp_db):
            rm = RiskManager(starting_equity=100.0)
            
            # High confidence, high confluence
            size = rm.calculate_position_size(
                equity=100.0,
                confidence=90,
                confluence_count=4
            )
            assert size > 0
            assert size <= 10.0  # Max per trade
            
            # Lower confidence, lower confluence
            size2 = rm.calculate_position_size(
                equity=100.0,
                confidence=60,
                confluence_count=1
            )
            assert size2 < size  # Should be smaller
    
    def test_stop_loss_calculation(self):
        """Test stop loss calculation."""
        rm = RiskManager(starting_equity=100.0)
        
        stop = rm.calculate_stop_loss(100.0, risk_percent=2.0)
        assert stop == 98.0  # 2% below entry
    
    def test_target_calculation(self):
        """Test target price calculation."""
        rm = RiskManager(starting_equity=100.0)
        
        target = rm.calculate_target(100.0, reward_percent=4.0)
        assert target == 104.0  # 4% above entry
    
    def test_risk_reward_calculation(self):
        """Test risk/reward calculation."""
        rm = RiskManager(starting_equity=100.0)
        
        rr = rm.calculate_risk_reward(100.0, 98.0, 104.0)
        assert rr == 2.0  # $2 risk, $4 reward = 2:1
    
    def test_trading_status(self, temp_db):
        """Test comprehensive trading status."""
        with patch('utils.risk_manager.get_db', return_value=temp_db):
            rm = RiskManager(starting_equity=100.0)
            
            status = rm.get_trading_status()
            
            assert 'equity' in status
            assert 'can_trade' in status
            assert 'circuit_breaker' in status
            assert 'available_deployment' in status


# ==================== DISCORD NOTIFIER TESTS ====================

class TestDiscordNotifier:
    """Tests for the Discord notifier module."""
    
    def test_notifier_initialization(self):
        """Test notifier initialization."""
        from utils.discord_notifier import DiscordNotifier, DISCORD_CHANNEL_ID
        
        notifier = DiscordNotifier()
        
        assert notifier.channel_id == DISCORD_CHANNEL_ID
        assert notifier.colors is not None
    
    def test_format_trade_message(self):
        """Test trade message formatting."""
        from utils.discord_notifier import get_openclaw_message
        
        trade = {
            'action': 'BUY_CALL',
            'ticker': 'AAPL',
            'quantity': 1,
            'entry_price': 150.25,
            'total_amount': 10.00,
            'confidence': 85,
            'stop_loss': 148.00,
            'target_price': 155.00,
            'status': 'executed'
        }
        
        message = get_openclaw_message('trade', trade)
        
        assert 'AAPL' in message
        assert 'BUY_CALL' in message
        assert '150.25' in message
        assert '85%' in message
    
    def test_format_signal_message(self):
        """Test signal message formatting."""
        from utils.discord_notifier import get_openclaw_message
        
        signal = {
            'ticker': 'AAPL',
            'signal_type': 'BUY_CALL',
            'confidence': 85,
            'entry_price': 150.25,
            'stop_loss': 148.00,
            'target_price': 155.00,
            'risk_reward': 2.0,
            'confluence_factors': ['RSI oversold', 'Volume spike']
        }
        
        message = get_openclaw_message('signal', signal)
        
        assert 'AAPL' in message
        assert 'BUY_CALL' in message
        assert 'Bullish' in message
        assert 'RSI oversold' in message
    
    def test_format_circuit_breaker_message(self):
        """Test circuit breaker message formatting."""
        from utils.discord_notifier import get_openclaw_message
        
        cb = {
            'level': 1,
            'equity': 95.0,
            'loss_percent': 5.0,
            'action': 'Conservative mode enabled'
        }
        
        message = get_openclaw_message('circuit_breaker', cb)
        
        assert 'Level 1' in message
        assert '95.00' in message
        assert 'CONSERVATIVE MODE' in message
    
    def test_format_recap_message(self):
        """Test daily recap message formatting."""
        from utils.discord_notifier import get_openclaw_message
        
        recap = {
            'date': '2026-03-02',
            'starting_equity': 100.0,
            'ending_equity': 102.5,
            'realized_pnl': 2.5,
            'total_trades': 5,
            'winning_trades': 3,
            'losing_trades': 2,
            'win_rate': 60.0
        }
        
        message = get_openclaw_message('recap', recap)
        
        assert '2026-03-02' in message
        assert '100.00' in message
        assert '102.50' in message
        assert '60.0%' in message


# ==================== RUN TESTS ====================

if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])