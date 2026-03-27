"""
Quant Agent E2E Tests
Task: QNT-010 - End-to-end tests for quantitative analysis modules

Tests all quant components:
- Signal generator
- Signal validator
- Options analysis
- Risk/reward calculator
- Confluence analyzer
- Signal persistence
- Crypto signals
"""

import pytest
import os
import sys
import json
from datetime import datetime, timedelta
from unittest.mock import Mock, patch, MagicMock
import random

# Add parent directory to path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from signals.signal_generator import SignalGenerator, TradingSignal, SignalDirection, SignalType
from signals.signal_validator import SignalValidator, ValidationResult, ValidationStatus
from signals.options_analysis import OptionsAnalyzer, OptionsAnalysis, OptionsSignal
from signals.risk_reward import RiskRewardCalculator, RiskRewardResult, PositionSizing, TradeDirection
from signals.confluence import ConfluenceAnalyzer, ConfluenceFactor, ConfluenceResult, ConfluenceLevel
from signals.signal_persistence import SignalPersistence, PersistedSignal, SignalStatus, SignalOutcome
from signals.crypto_signals import CryptoSignalDetector, CryptoSignal, CryptoAnalysis, CryptoSignalType


class TestSignalGenerator:
    """Tests for signal_generator module"""
    
    def test_signal_generator_init(self):
        """Test SignalGenerator initialization"""
        generator = SignalGenerator()
        assert generator is not None
        assert hasattr(generator, 'generate_signal')
        assert hasattr(generator, 'INDICATOR_WEIGHTS')
    
    def test_generate_signal_bullish(self):
        """Test generating bullish signal"""
        generator = SignalGenerator()
        
        # Create mock price history
        price_history = self._create_mock_history(100, trend="up")
        
        signal = generator.generate_signal("AAPL", 155.0, price_history)
        
        assert signal is not None
        assert signal.symbol == "AAPL"
        assert signal.direction in [SignalDirection.BULLISH, SignalDirection.NEUTRAL]
        assert signal.strength >= 0
        assert signal.confidence >= 0
    
    def test_generate_signal_bearish(self):
        """Test generating bearish signal"""
        generator = SignalGenerator()
        
        # Create mock price history with downtrend
        price_history = self._create_mock_history(100, trend="down")
        
        signal = generator.generate_signal("AAPL", 145.0, price_history)
        
        assert signal is not None
        assert signal.symbol == "AAPL"
        assert signal.direction in [SignalDirection.BEARISH, SignalDirection.NEUTRAL]
    
    def test_generate_signal_insufficient_data(self):
        """Test signal generation with insufficient data"""
        generator = SignalGenerator()
        
        # Only 10 bars - less than required 50
        price_history = self._create_mock_history(10)
        
        signal = generator.generate_signal("AAPL", 150.0, price_history)
        
        assert signal.direction == SignalDirection.NEUTRAL
        assert signal.strength == 0.0
    
    def test_signal_components(self):
        """Test that signal has component breakdown"""
        generator = SignalGenerator()
        price_history = self._create_mock_history(100)
        
        signal = generator.generate_signal("AAPL", 150.0, price_history)
        
        assert len(signal.components) > 0
        assert all('indicator' in c for c in signal.components)
    
    def test_signal_serialization(self):
        """Test signal serialization to dict"""
        signal = TradingSignal(
            symbol="AAPL",
            direction=SignalDirection.BULLISH,
            strength=0.75,
            confidence=0.8,
            signal_type=SignalType.TREND_FOLLOW,
            timestamp=datetime.now(),
            price=150.0
        )
        
        result = signal.to_dict()
        
        assert result['symbol'] == "AAPL"
        assert result['direction'] == "bullish"
        assert result['strength'] == 0.75
        assert result['is_actionable'] == True
    
    def test_rsi_analysis(self):
        """Test RSI signal analysis"""
        generator = SignalGenerator()
        
        # Oversold RSI should produce bullish signal
        result = generator._analyze_rsi(25)  # Oversold
        assert result['direction'] == SignalDirection.BULLISH
        assert result['reason'] == "oversold"
        
        # Overbought RSI should produce bearish signal
        result = generator._analyze_rsi(75)  # Overbought
        assert result['direction'] == SignalDirection.BEARISH
        assert result['reason'] == "overbought"
    
    def test_ema_cross_analysis(self):
        """Test EMA crossover analysis"""
        generator = SignalGenerator()
        
        # Bullish alignment
        result = generator._analyze_ema_cross(150.0, 148.0, 145.0)  # Price > EMA20 > EMA50
        assert result['direction'] == SignalDirection.BULLISH
        
        # Bearish alignment
        result = generator._analyze_ema_cross(150.0, 155.0, 158.0)  # Price < EMA20 < EMA50
        assert result['direction'] == SignalDirection.BEARISH
    
    def _create_mock_history(self, num_bars: int, trend: str = "neutral") -> list:
        """Create mock OHLCV history"""
        history = []
        base_price = 150.0
        
        for i in range(num_bars):
            if trend == "up":
                price = base_price + (i * 0.5) + random.uniform(-1, 1)
            elif trend == "down":
                price = base_price - (i * 0.5) + random.uniform(-1, 1)
            else:
                price = base_price + random.uniform(-2, 2)
            
            history.append({
                "open": price - random.uniform(0.5, 1.5),
                "high": price + random.uniform(1, 3),
                "low": price - random.uniform(1, 3),
                "close": price,
                "volume": random.randint(500000, 2000000)
            })
        
        return history


class TestSignalValidator:
    """Tests for signal_validator module"""
    
    def test_validator_init(self):
        """Test SignalValidator initialization"""
        validator = SignalValidator()
        assert validator is not None
        assert hasattr(validator, 'validate')
    
    def test_validate_valid_signal(self):
        """Test validating a valid signal"""
        validator = SignalValidator()
        
        signal = TradingSignal(
            symbol="AAPL",
            direction=SignalDirection.BULLISH,
            strength=0.7,
            confidence=0.8,
            signal_type=SignalType.TREND_FOLLOW,
            timestamp=datetime.now(),
            price=150.0
        )
        
        result = validator.validate(signal)
        
        assert result.status == ValidationStatus.VALID
        assert len(result.failed_checks) == 0
    
    def test_validate_weak_signal(self):
        """Test validating a weak signal"""
        validator = SignalValidator()
        
        signal = TradingSignal(
            symbol="AAPL",
            direction=SignalDirection.BULLISH,
            strength=0.2,  # Below minimum
            confidence=0.5,
            signal_type=SignalType.TREND_FOLLOW,
            timestamp=datetime.now(),
            price=150.0
        )
        
        result = validator.validate(signal)
        
        assert "signal_strength" in result.failed_checks
    
    def test_validate_low_confidence(self):
        """Test validating low confidence signal"""
        validator = SignalValidator()
        
        signal = TradingSignal(
            symbol="AAPL",
            direction=SignalDirection.BULLISH,
            strength=0.7,
            confidence=0.3,  # Below minimum
            signal_type=SignalType.TREND_FOLLOW,
            timestamp=datetime.now(),
            price=150.0
        )
        
        result = validator.validate(signal)
        
        assert "signal_confidence" in result.failed_checks
    
    def test_validate_with_position_limit(self):
        """Test validation with position limits"""
        validator = SignalValidator()
        
        signal = TradingSignal(
            symbol="AAPL",
            direction=SignalDirection.BULLISH,
            strength=0.7,
            confidence=0.8,
            signal_type=SignalType.TREND_FOLLOW,
            timestamp=datetime.now(),
            price=150.0
        )
        
        # Context with max positions reached
        context = {
            "positions": [
                {"symbol": "MSFT"},
                {"symbol": "GOOGL"},
                {"symbol": "AMZN"},
                {"symbol": "TSLA"},
                {"symbol": "NVDA"}
            ]
        }
        
        result = validator.validate(signal, context)
        
        assert "position_limit_total" in result.failed_checks
    
    def test_validate_batch(self):
        """Test batch validation"""
        validator = SignalValidator()
        
        signals = [
            TradingSignal(symbol="AAPL", direction=SignalDirection.BULLISH,
                         strength=0.7, confidence=0.8, signal_type=SignalType.TREND_FOLLOW,
                         timestamp=datetime.now(), price=150.0),
            TradingSignal(symbol="MSFT", direction=SignalDirection.BULLISH,
                         strength=0.2, confidence=0.8, signal_type=SignalType.TREND_FOLLOW,
                         timestamp=datetime.now(), price=300.0),
        ]
        
        results = validator.validate_batch(signals)
        
        assert len(results) == 2
        assert results[0].is_valid
        assert not results[1].is_valid
    
    def test_get_valid_signals(self):
        """Test filtering valid signals"""
        validator = SignalValidator()
        
        signals = [
            TradingSignal(symbol="AAPL", direction=SignalDirection.BULLISH,
                         strength=0.7, confidence=0.8, signal_type=SignalType.TREND_FOLLOW,
                         timestamp=datetime.now(), price=150.0),
            TradingSignal(symbol="MSFT", direction=SignalDirection.BULLISH,
                         strength=0.2, confidence=0.8, signal_type=SignalType.TREND_FOLLOW,
                         timestamp=datetime.now(), price=300.0),
        ]
        
        valid = validator.get_valid_signals(signals)
        
        assert len(valid) == 1
        assert valid[0].symbol == "AAPL"


class TestOptionsAnalyzer:
    """Tests for options_analysis module"""
    
    def test_analyzer_init(self):
        """Test OptionsAnalyzer initialization"""
        analyzer = OptionsAnalyzer()
        assert analyzer is not None
        assert hasattr(analyzer, 'analyze')
    
    def test_analyze_options(self):
        """Test analyzing options chain"""
        analyzer = OptionsAnalyzer()
        
        # Create mock options chain
        options_chain = self._create_mock_options(150.0)
        
        analysis = analyzer.analyze("AAPL", 150.0, options_chain)
        
        assert analysis is not None
        assert analysis.symbol == "AAPL"
        assert analysis.current_price == 150.0
        assert analysis.put_call_ratio >= 0
    
    def test_put_call_ratio(self):
        """Test put/call ratio calculation"""
        analyzer = OptionsAnalyzer()
        
        options_chain = self._create_mock_options(150.0, call_volume=1000, put_volume=500)
        analyzer.load_options_chain("AAPL", options_chain)
        
        pcr = analyzer._calculate_put_call_ratio(analyzer._options_cache["AAPL"])
        
        assert pcr == 0.5  # 500 puts / 1000 calls
    
    def test_max_pain_calculation(self):
        """Test max pain calculation"""
        analyzer = OptionsAnalyzer()
        
        options_chain = self._create_mock_options(150.0)
        analysis = analyzer.analyze("AAPL", 150.0, options_chain)
        
        # Max pain should be near the current price
        assert 140 <= analysis.max_pain <= 160
    
    def test_unusual_activity_detection(self):
        """Test detecting unusual options activity"""
        analyzer = OptionsAnalyzer()
        
        # Create options with high volume/OI ratio
        options_chain = []
        for strike in range(145, 156, 5):
            options_chain.append({
                "symbol": "AAPL",
                "strike": strike,
                "expiration": (datetime.now() + timedelta(days=30)).isoformat(),
                "option_type": "call",
                "volume": 10000,  # High volume
                "open_interest": 1000,  # 10x volume/OI ratio
                "bid": 2.5,
                "ask": 2.6,
                "last": 2.55,
                "implied_volatility": 0.25,
                "delta": 0.5,
                "gamma": 0.1,
                "theta": -0.02,
                "vega": 0.15
            })
        
        analysis = analyzer.analyze("AAPL", 150.0, options_chain)
        
        # Should detect unusual activity
        assert len(analysis.unusual_activity) > 0
    
    def test_options_sentiment(self):
        """Test options-based sentiment"""
        analyzer = OptionsAnalyzer()
        
        options_chain = self._create_mock_options(150.0, call_volume=2000, put_volume=1000)
        analysis = analyzer.analyze("AAPL", 150.0, options_chain)
        
        # Low PCR should be bullish
        assert analysis.put_call_ratio < 1.0
        assert analysis.sentiment in ["bullish", "neutral"]
    
    def _create_mock_options(self, current_price: float, call_volume: int = 1000, 
                            put_volume: int = 1000) -> list:
        """Create mock options chain"""
        options = []
        
        for strike in range(int(current_price) - 20, int(current_price) + 21, 5):
            # Calls
            options.append({
                "symbol": "AAPL",
                "strike": strike,
                "expiration": (datetime.now() + timedelta(days=30)).isoformat(),
                "option_type": "call",
                "volume": call_volume,
                "open_interest": 5000,
                "bid": max(0.1, current_price - strike + 2),
                "ask": max(0.1, current_price - strike + 2.1),
                "last": max(0.1, current_price - strike + 2.05),
                "implied_volatility": 0.25 + abs(strike - current_price) * 0.01,
                "delta": max(0, min(1, (current_price - strike) / 10 + 0.5)),
                "gamma": 0.1,
                "theta": -0.02,
                "vega": 0.15
            })
            
            # Puts
            options.append({
                "symbol": "AAPL",
                "strike": strike,
                "expiration": (datetime.now() + timedelta(days=30)).isoformat(),
                "option_type": "put",
                "volume": put_volume,
                "open_interest": 5000,
                "bid": max(0.1, strike - current_price + 2),
                "ask": max(0.1, strike - current_price + 2.1),
                "last": max(0.1, strike - current_price + 2.05),
                "implied_volatility": 0.25 + abs(strike - current_price) * 0.01,
                "delta": max(-1, min(0, (strike - current_price) / 10 - 0.5)),
                "gamma": 0.1,
                "theta": -0.02,
                "vega": 0.15
            })
        
        return options


class TestRiskRewardCalculator:
    """Tests for risk_reward module"""
    
    def test_calculator_init(self):
        """Test RiskRewardCalculator initialization"""
        calculator = RiskRewardCalculator()
        assert calculator is not None
        assert hasattr(calculator, 'calculate_risk_reward')
    
    def test_calculate_long_trade(self):
        """Test calculating long trade risk/reward"""
        calculator = RiskRewardCalculator()
        
        result = calculator.calculate_risk_reward(
            symbol="AAPL",
            direction=TradeDirection.LONG,
            entry_price=150.0,
            stop_loss=147.0,
            take_profit=156.0,
            account_value=10000,
            risk_percent=1.0
        )
        
        assert result.direction == TradeDirection.LONG
        assert result.risk_per_share == 3.0
        assert result.reward_per_share == 6.0
        assert result.risk_reward_ratio == 2.0
        assert result.position_size > 0
    
    def test_calculate_short_trade(self):
        """Test calculating short trade risk/reward"""
        calculator = RiskRewardCalculator()
        
        result = calculator.calculate_risk_reward(
            symbol="AAPL",
            direction=TradeDirection.SHORT,
            entry_price=150.0,
            stop_loss=153.0,
            take_profit=144.0,
            account_value=10000,
            risk_percent=1.0
        )
        
        assert result.direction == TradeDirection.SHORT
        assert result.risk_per_share == 3.0
        assert result.reward_per_share == 6.0
        assert result.risk_reward_ratio == 2.0
    
    def test_position_sizing(self):
        """Test position sizing calculation"""
        calculator = RiskRewardCalculator()
        
        sizing = calculator.calculate_position_size(
            symbol="AAPL",
            account_value=10000,
            entry_price=150.0,
            stop_loss=147.0,
            method="fixed",
            risk_percent=1.0
        )
        
        assert sizing.shares > 0
        assert sizing.stop_price == 147.0
        assert sizing.risk_reward_ratio == 2.0
    
    def test_optimal_stop(self):
        """Test optimal stop calculation"""
        calculator = RiskRewardCalculator()
        
        # Long position
        stop = calculator.calculate_optimal_stop(150.0, TradeDirection.LONG, atr=3.0)
        assert stop < 150.0  # Stop below entry for long
        
        # Short position
        stop = calculator.calculate_optimal_stop(150.0, TradeDirection.SHORT, atr=3.0)
        assert stop > 150.0  # Stop above entry for short
    
    def test_take_profit_targets(self):
        """Test take profit target calculation"""
        calculator = RiskRewardCalculator()
        
        targets = calculator.calculate_take_profit_targets(
            entry_price=150.0,
            stop_loss=147.0,
            direction=TradeDirection.LONG
        )
        
        assert len(targets) == 3  # Default 1.5R, 2R, 3R
        assert targets[0]['price'] > 150.0  # All targets above entry
        assert targets[0]['risk_reward'] == 1.5
        assert targets[2]['risk_reward'] == 3.0
    
    def test_risk_level_determination(self):
        """Test risk level determination"""
        calculator = RiskRewardCalculator()
        
        # Low risk
        result = calculator.calculate_risk_reward(
            symbol="AAPL",
            direction=TradeDirection.LONG,
            entry_price=150.0,
            stop_loss=148.5,  # Small risk
            take_profit=156.0,  # Good R:R
            account_value=10000,
            risk_percent=1.0,
            win_probability=0.6
        )
        # Should be lower risk due to good setup
    
    def test_expected_value(self):
        """Test expected value calculation"""
        calculator = RiskRewardCalculator()
        
        result = calculator.calculate_risk_reward(
            symbol="AAPL",
            direction=TradeDirection.LONG,
            entry_price=150.0,
            stop_loss=147.0,
            take_profit=156.0,
            account_value=10000,
            risk_percent=1.0,
            win_probability=0.5
        )
        
        # With 50% win rate and 2:1 R:R, EV should be positive
        expected_value = (0.5 * 6.0) - (0.5 * 3.0)  # 0.5 * reward - 0.5 * risk
        assert result.expected_value > 0


class TestConfluenceAnalyzer:
    """Tests for confluence module"""
    
    def test_analyzer_init(self):
        """Test ConfluenceAnalyzer initialization"""
        analyzer = ConfluenceAnalyzer()
        assert analyzer is not None
        assert hasattr(analyzer, 'analyze')
    
    def test_analyze_confluence(self):
        """Test confluence analysis"""
        analyzer = ConfluenceAnalyzer()
        
        # Add confluence factors
        factors = [
            ConfluenceFactor(
                name="rsi_oversold",
                category="technical",
                direction=SignalDirection.BULLISH,
                strength=0.8,
                weight=1.0,
                timeframe="1h"
            ),
            ConfluenceFactor(
                name="macd_cross",
                category="technical",
                direction=SignalDirection.BULLISH,
                strength=0.7,
                weight=1.0,
                timeframe="1h"
            ),
            ConfluenceFactor(
                name="volume_spike",
                category="volume",
                direction=SignalDirection.BULLISH,
                strength=0.6,
                weight=0.8,
                timeframe="5m"
            )
        ]
        
        result = analyzer.analyze("AAPL", factors)
        
        assert result.overall_direction == SignalDirection.BULLISH
        assert result.confluence_score > 0.5
        assert len(result.factors) == 3
    
    def test_confluence_levels(self):
        """Test confluence level determination"""
        analyzer = ConfluenceAnalyzer()
        
        # High confluence
        factors = [
            ConfluenceFactor(name="test", category="technical",
                           direction=SignalDirection.BULLISH, strength=0.9, weight=1.0, timeframe="1h")
            for _ in range(5)
        ]
        result = analyzer.analyze("AAPL", factors)
        assert result.overall_direction == SignalDirection.BULLISH
    
    def test_mixed_confluence(self):
        """Test mixed signals confluence"""
        analyzer = ConfluenceAnalyzer()
        
        factors = [
            ConfluenceFactor(name="rsi", category="technical",
                           direction=SignalDirection.BULLISH, strength=0.7, weight=1.0, timeframe="1h"),
            ConfluenceFactor(name="macd", category="technical",
                           direction=SignalDirection.BEARISH, strength=0.6, weight=1.0, timeframe="1h"),
        ]
        
        result = analyzer.analyze("AAPL", factors)
        
        # Should be neutral or lean toward stronger signal
        assert result.confluence_score < 0.8  # Lower confluence due to conflict
    
    def test_timeframe_alignment(self):
        """Test timeframe alignment calculation"""
        analyzer = ConfluenceAnalyzer()
        
        factors = [
            ConfluenceFactor(name="rsi", category="technical",
                           direction=SignalDirection.BULLISH, strength=0.8, weight=1.0, timeframe="1h"),
            ConfluenceFactor(name="macd", category="technical",
                           direction=SignalDirection.BULLISH, strength=0.7, weight=1.0, timeframe="1h"),
            ConfluenceFactor(name="trend", category="technical",
                           direction=SignalDirection.BULLISH, strength=0.6, weight=1.0, timeframe="4h"),
        ]
        
        result = analyzer.analyze("AAPL", factors)
        
        assert "1h" in result.timeframe_alignment
        assert "4h" in result.timeframe_alignment


class TestSignalPersistence:
    """Tests for signal_persistence module"""
    
    @pytest.fixture
    def persistence(self):
        """Create in-memory database for tests"""
        return SignalPersistence(":memory:")
    
    def test_persistence_init(self, persistence):
        """Test SignalPersistence initialization"""
        assert persistence is not None
        assert hasattr(persistence, 'save')
        assert hasattr(persistence, 'get')
    
    def test_save_signal(self, persistence):
        """Test saving a signal"""
        signal = TradingSignal(
            symbol="AAPL",
            direction=SignalDirection.BULLISH,
            strength=0.75,
            confidence=0.85,
            signal_type=SignalType.TREND_FOLLOW,
            timestamp=datetime.now(),
            price=150.0,
            metadata={"test": True},
            components=[{"indicator": "rsi", "value": 30}]
        )
        
        signal_id = persistence.save(signal)
        
        assert signal_id > 0
    
    def test_get_signal(self, persistence):
        """Test retrieving a signal"""
        # Save first
        signal = TradingSignal(
            symbol="AAPL",
            direction=SignalDirection.BULLISH,
            strength=0.75,
            confidence=0.85,
            signal_type=SignalType.TREND_FOLLOW,
            timestamp=datetime.now(),
            price=150.0
        )
        
        signal_id = persistence.save(signal)
        
        # Retrieve
        retrieved = persistence.get(signal_id)
        
        assert retrieved is not None
        assert retrieved.symbol == "AAPL"
        assert retrieved.direction == SignalDirection.BULLISH
    
    def test_update_status(self, persistence):
        """Test updating signal status"""
        signal = TradingSignal(
            symbol="AAPL",
            direction=SignalDirection.BULLISH,
            strength=0.75,
            confidence=0.85,
            signal_type=SignalType.TREND_FOLLOW,
            timestamp=datetime.now(),
            price=150.0
        )
        
        signal_id = persistence.save(signal)
        
        # Update status
        success = persistence.update_status(signal_id, SignalStatus.ACKNOWLEDGED)
        
        assert success
        
        # Verify update
        retrieved = persistence.get(signal_id)
        assert retrieved.status == SignalStatus.ACKNOWLEDGED
    
    def test_get_active_signals(self, persistence):
        """Test getting active signals"""
        # Save multiple signals
        for i in range(3):
            signal = TradingSignal(
                symbol=f"TEST{i}",
                direction=SignalDirection.BULLISH,
                strength=0.7,
                confidence=0.8,
                signal_type=SignalType.TREND_FOLLOW,
                timestamp=datetime.now(),
                price=100.0
            )
            persistence.save(signal)
        
        # Get active
        active = persistence.get_active()
        
        assert len(active) >= 3
    
    def test_get_stats(self, persistence):
        """Test getting signal statistics"""
        # Save some signals with outcomes
        for i in range(5):
            signal = TradingSignal(
                symbol="AAPL",
                direction=SignalDirection.BULLISH,
                strength=0.7,
                confidence=0.8,
                signal_type=SignalType.TREND_FOLLOW,
                timestamp=datetime.now(),
                price=150.0
            )
            signal_id = persistence.save(signal)
            
            # Set some outcomes
            if i < 3:
                persistence.set_outcome(signal_id, SignalOutcome.WIN, exit_price=155.0)
            else:
                persistence.set_outcome(signal_id, SignalOutcome.LOSS, exit_price=145.0)
        
        stats = persistence.get_stats("AAPL")
        
        assert stats.total_signals == 5
        assert stats.win_count == 3
        assert stats.loss_count == 2


class TestCryptoSignalDetector:
    """Tests for crypto_signals module"""
    
    def test_detector_init(self):
        """Test CryptoSignalDetector initialization"""
        detector = CryptoSignalDetector()
        assert detector is not None
        assert hasattr(detector, 'detect_signals')
    
    def test_detect_price_breakout(self):
        """Test detecting price breakout"""
        detector = CryptoSignalDetector()
        
        # Create price history with breakout
        history = self._create_mock_history(48, base_price=45000, breakout=True)
        current = history[-1]
        
        from signals.crypto_signals import CryptoPrice
        current_price = CryptoPrice(
            symbol="BTC",
            price=current['price'],
            volume_24h=current['volume_24h'],
            market_cap=current['market_cap'],
            high_24h=current['high_24h'],
            low_24h=current['low_24h'],
            price_change_24h=0.08,  # 8% move
            price_change_7d=0.12,
            timestamp=datetime.now()
        )
        
        analysis = detector.detect_signals("BTC", current_price, history)
        
        # Should detect breakout signal
        breakout_signals = [s for s in analysis.signals 
                          if s.signal_type == CryptoSignalType.PRICE_BREAKOUT]
        assert len(breakout_signals) > 0
    
    def test_detect_volume_spike(self):
        """Test detecting volume spike"""
        detector = CryptoSignalDetector()
        
        # Create price history with volume spike
        history = self._create_mock_history(48, base_price=45000, volume_spike=True)
        
        from signals.crypto_signals import CryptoPrice
        current_price = CryptoPrice(
            symbol="BTC",
            price=46000,
            volume_24h=10000000000,  # 10B volume (3x average)
            market_cap=900000000000,
            high_24h=46500,
            low_24h=45500,
            price_change_24h=0.02,
            price_change_7d=0.03,
            timestamp=datetime.now()
        )
        
        analysis = detector.detect_signals("BTC", current_price, history)
        
        # Should detect volume spike
        volume_signals = [s for s in analysis.signals 
                        if s.signal_type == CryptoSignalType.VOLUME_SPIKE]
        assert len(volume_signals) > 0
    
    def test_crypto_signal_to_trading_signal(self):
        """Test converting crypto signal to trading signal"""
        signal = CryptoSignal(
            symbol="BTC",
            signal_type=CryptoSignalType.PRICE_BREAKOUT,
            direction=SignalDirection.BULLISH,
            strength=0.75,
            confidence=0.8,
            timeframe="1h",
            timestamp=datetime.now(),
            price=45000,
            details={"breakout_percent": 5}
        )
        
        trading_signal = signal.to_trading_signal()
        
        assert trading_signal.symbol == "BTC"
        assert trading_signal.direction == SignalDirection.BULLISH
        assert trading_signal.strength == 0.75
    
    def test_volatility_calculation(self):
        """Test volatility calculation"""
        detector = CryptoSignalDetector()
        
        # Create price history
        history = self._create_mock_history(48, base_price=45000)
        
        volatility = detector._calculate_volatility(
            [CryptoPrice(**h) for h in history]
        )
        
        # Volatility should be a positive number
        assert volatility >= 0
    
    def _create_mock_history(self, num_bars: int, base_price: float = 45000,
                            breakout: bool = False, volume_spike: bool = False) -> list:
        """Create mock price history"""
        history = []
        
        for i in range(num_bars):
            if breakout and i == num_bars - 1:
                # Last bar is breakout
                price = base_price * 1.08
                volume = 10000000000 if volume_spike else 2000000000
            else:
                price = base_price + random.uniform(-500, 500)
                volume = 3000000000 if volume_spike else random.uniform(1000000000, 3000000000)
            
            history.append({
                "symbol": "BTC",
                "price": price,
                "volume_24h": volume,
                "market_cap": 900000000000,
                "high_24h": price + random.uniform(200, 500),
                "low_24h": price - random.uniform(200, 500),
                "price_change_24h": random.uniform(-0.05, 0.05),
                "price_change_7d": random.uniform(-0.1, 0.1),
                "timestamp": (datetime.now() - timedelta(hours=num_bars-i)).isoformat()
            })
        
        return history


class TestIntegration:
    """Integration tests for quant modules"""
    
    def test_signal_workflow(self):
        """Test complete signal generation workflow"""
        # Generate signal
        generator = SignalGenerator()
        
        price_history = [
            {"open": 149, "high": 152, "low": 148, "close": 151, "volume": 1000000}
            for _ in range(100)
        ]
        
        signal = generator.generate_signal("AAPL", 151.0, price_history)
        
        # Validate signal
        validator = SignalValidator()
        validation = validator.validate(signal)
        
        assert validation.is_valid or validation.needs_review
    
    def test_risk_reward_workflow(self):
        """Test risk/reward calculation workflow"""
        calculator = RiskRewardCalculator()
        
        # Calculate position sizing
        sizing = calculator.calculate_position_size(
            symbol="AAPL",
            account_value=10000,
            entry_price=150.0,
            stop_loss=147.0,
            method="fixed",
            risk_percent=1.0
        )
        
        # Calculate risk/reward
        result = calculator.calculate_risk_reward(
            symbol="AAPL",
            direction=TradeDirection.LONG,
            entry_price=150.0,
            stop_loss=147.0,
            take_profit=156.0,
            account_value=10000,
            risk_percent=1.0
        )
        
        # Verify sizing matches
        assert sizing.shares == result.position_size
    
    def test_confluence_workflow(self):
        """Test confluence analysis workflow"""
        analyzer = ConfluenceAnalyzer()
        
        # Add factors from different sources
        factors = [
            ConfluenceFactor(name="rsi", category="technical",
                           direction=SignalDirection.BULLISH, strength=0.7, weight=1.0, timeframe="1h"),
            ConfluenceFactor(name="macd", category="technical",
                           direction=SignalDirection.BULLISH, strength=0.6, weight=1.0, timeframe="1h"),
            ConfluenceFactor(name="options_pcr", category="options",
                           direction=SignalDirection.BULLISH, strength=0.5, weight=0.9, timeframe="1d"),
        ]
        
        result = analyzer.analyze("AAPL", factors)
        
        # Verify confluence result
        assert result.overall_direction == SignalDirection.BULLISH
        assert result.confluence_score > 0.5


# Run tests
if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])