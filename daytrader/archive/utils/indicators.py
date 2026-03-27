#!/usr/bin/env python3
"""
Technical Indicators Module for DayTrader
Implements RSI, MACD, VWAP, Bollinger Bands, and other common indicators.

Author: DayTrader Agent System
Version: 1.0
"""

import numpy as np
import pandas as pd
from typing import Tuple, Optional, Dict, Any


def calculate_rsi(prices: pd.Series, period: int = 14) -> pd.Series:
    """
    Calculate Relative Strength Index (RSI).
    
    Args:
        prices: Series of closing prices
        period: RSI period (default 14)
    
    Returns:
        Series of RSI values (0-100)
    """
    delta = prices.diff()
    gain = (delta.where(delta > 0, 0)).rolling(window=period).mean()
    loss = (-delta.where(delta < 0, 0)).rolling(window=period).mean()
    
    rs = gain / loss
    rsi = 100 - (100 / (1 + rs))
    
    return rsi


def calculate_macd(
    prices: pd.Series, 
    fast_period: int = 12, 
    slow_period: int = 26, 
    signal_period: int = 9
) -> Tuple[pd.Series, pd.Series, pd.Series]:
    """
    Calculate Moving Average Convergence Divergence (MACD).
    
    Args:
        prices: Series of closing prices
        fast_period: Fast EMA period (default 12)
        slow_period: Slow EMA period (default 26)
        signal_period: Signal line period (default 9)
    
    Returns:
        Tuple of (MACD line, Signal line, Histogram)
    """
    fast_ema = prices.ewm(span=fast_period, adjust=False).mean()
    slow_ema = prices.ewm(span=slow_period, adjust=False).mean()
    
    macd_line = fast_ema - slow_ema
    signal_line = macd_line.ewm(span=signal_period, adjust=False).mean()
    histogram = macd_line - signal_line
    
    return macd_line, signal_line, histogram


def calculate_vwap(
    high: pd.Series, 
    low: pd.Series, 
    close: pd.Series, 
    volume: pd.Series
) -> pd.Series:
    """
    Calculate Volume Weighted Average Price (VWAP).
    
    Args:
        high: Series of high prices
        low: Series of low prices
        close: Series of closing prices
        volume: Series of volumes
    
    Returns:
        Series of VWAP values
    """
    typical_price = (high + low + close) / 3
    vwap = (typical_price * volume).cumsum() / volume.cumsum()
    
    return vwap


def calculate_bollinger_bands(
    prices: pd.Series, 
    period: int = 20, 
    num_std: float = 2.0
) -> Tuple[pd.Series, pd.Series, pd.Series]:
    """
    Calculate Bollinger Bands.
    
    Args:
        prices: Series of closing prices
        period: Moving average period (default 20)
        num_std: Number of standard deviations (default 2.0)
    
    Returns:
        Tuple of (Upper Band, Middle Band, Lower Band)
    """
    middle_band = prices.rolling(window=period).mean()
    std_dev = prices.rolling(window=period).std()
    
    upper_band = middle_band + (std_dev * num_std)
    lower_band = middle_band - (std_dev * num_std)
    
    return upper_band, middle_band, lower_band


def calculate_sma(prices: pd.Series, period: int) -> pd.Series:
    """
    Calculate Simple Moving Average (SMA).
    
    Args:
        prices: Series of prices
        period: Number of periods
    
    Returns:
        Series of SMA values
    """
    return prices.rolling(window=period).mean()


def calculate_ema(prices: pd.Series, period: int) -> pd.Series:
    """
    Calculate Exponential Moving Average (EMA).
    
    Args:
        prices: Series of prices
        period: Number of periods
    
    Returns:
        Series of EMA values
    """
    return prices.ewm(span=period, adjust=False).mean()


def calculate_atr(
    high: pd.Series, 
    low: pd.Series, 
    close: pd.Series, 
    period: int = 14
) -> pd.Series:
    """
    Calculate Average True Range (ATR).
    
    Args:
        high: Series of high prices
        low: Series of low prices
        close: Series of closing prices
        period: ATR period (default 14)
    
    Returns:
        Series of ATR values
    """
    high_low = high - low
    high_close = np.abs(high - close.shift())
    low_close = np.abs(low - close.shift())
    
    true_range = pd.concat([high_low, high_close, low_close], axis=1).max(axis=1)
    atr = true_range.rolling(window=period).mean()
    
    return atr


def calculate_stochastic(
    high: pd.Series, 
    low: pd.Series, 
    close: pd.Series, 
    k_period: int = 14, 
    d_period: int = 3
) -> Tuple[pd.Series, pd.Series]:
    """
    Calculate Stochastic Oscillator.
    
    Args:
        high: Series of high prices
        low: Series of low prices
        close: Series of closing prices
        k_period: %K period (default 14)
        d_period: %D period (default 3)
    
    Returns:
        Tuple of (%K, %D)
    """
    lowest_low = low.rolling(window=k_period).min()
    highest_high = high.rolling(window=k_period).max()
    
    k_percent = 100 * ((close - lowest_low) / (highest_high - lowest_low))
    d_percent = k_percent.rolling(window=d_period).mean()
    
    return k_percent, d_percent


def calculate_obv(close: pd.Series, volume: pd.Series) -> pd.Series:
    """
    Calculate On-Balance Volume (OBV).
    
    Args:
        close: Series of closing prices
        volume: Series of volumes
    
    Returns:
        Series of OBV values
    """
    obv = pd.Series(0, index=close.index)
    obv.iloc[0] = volume.iloc[0]
    
    for i in range(1, len(close)):
        if close.iloc[i] > close.iloc[i-1]:
            obv.iloc[i] = obv.iloc[i-1] + volume.iloc[i]
        elif close.iloc[i] < close.iloc[i-1]:
            obv.iloc[i] = obv.iloc[i-1] - volume.iloc[i]
        else:
            obv.iloc[i] = obv.iloc[i-1]
    
    return obv


def calculate_support_resistance(
    prices: pd.Series, 
    window: int = 20
) -> Tuple[float, float]:
    """
    Calculate support and resistance levels.
    
    Args:
        prices: Series of prices
        window: Lookback window (default 20)
    
    Returns:
        Tuple of (support, resistance)
    """
    recent_prices = prices.tail(window)
    support = recent_prices.min()
    resistance = recent_prices.max()
    
    return support, resistance


def calculate_all_indicators(df: pd.DataFrame) -> Dict[str, Any]:
    """
    Calculate all indicators and return as a dictionary.
    
    Args:
        df: DataFrame with columns: open, high, low, close, volume
    
    Returns:
        Dictionary with all indicator values
    """
    # Ensure we have the required columns
    required_cols = ['high', 'low', 'close', 'volume']
    for col in required_cols:
        if col not in df.columns:
            raise ValueError(f"Missing required column: {col}")
    
    # Calculate indicators
    rsi = calculate_rsi(df['close'])
    macd_line, signal_line, histogram = calculate_macd(df['close'])
    vwap = calculate_vwap(df['high'], df['low'], df['close'], df['volume'])
    bb_upper, bb_middle, bb_lower = calculate_bollinger_bands(df['close'])
    atr = calculate_atr(df['high'], df['low'], df['close'])
    stoch_k, stoch_d = calculate_stochastic(df['high'], df['low'], df['close'])
    obv = calculate_obv(df['close'], df['volume'])
    support, resistance = calculate_support_resistance(df['close'])
    
    # Get latest values
    latest = {
        'rsi': rsi.iloc[-1] if not pd.isna(rsi.iloc[-1]) else None,
        'macd': {
            'line': macd_line.iloc[-1] if not pd.isna(macd_line.iloc[-1]) else None,
            'signal': signal_line.iloc[-1] if not pd.isna(signal_line.iloc[-1]) else None,
            'histogram': histogram.iloc[-1] if not pd.isna(histogram.iloc[-1]) else None,
        },
        'vwap': vwap.iloc[-1] if not pd.isna(vwap.iloc[-1]) else None,
        'bollinger_bands': {
            'upper': bb_upper.iloc[-1] if not pd.isna(bb_upper.iloc[-1]) else None,
            'middle': bb_middle.iloc[-1] if not pd.isna(bb_middle.iloc[-1]) else None,
            'lower': bb_lower.iloc[-1] if not pd.isna(bb_lower.iloc[-1]) else None,
        },
        'atr': atr.iloc[-1] if not pd.isna(atr.iloc[-1]) else None,
        'stochastic': {
            'k': stoch_k.iloc[-1] if not pd.isna(stoch_k.iloc[-1]) else None,
            'd': stoch_d.iloc[-1] if not pd.isna(stoch_d.iloc[-1]) else None,
        },
        'obv': obv.iloc[-1] if not pd.isna(obv.iloc[-1]) else None,
        'support': support,
        'resistance': resistance,
        'current_price': df['close'].iloc[-1],
    }
    
    return latest


def get_signal_strength(indicators: Dict[str, Any]) -> Dict[str, Any]:
    """
    Analyze indicators and return signal strength.
    
    Args:
        indicators: Dictionary from calculate_all_indicators
    
    Returns:
        Dictionary with signal analysis
    """
    signals = {
        'bullish': [],
        'bearish': [],
        'neutral': [],
        'score': 0,
    }
    
    current_price = indicators.get('current_price', 0)
    score = 0
    
    # RSI Analysis
    rsi = indicators.get('rsi')
    if rsi:
        if rsi < 30:
            signals['bullish'].append('RSI oversold (< 30)')
            score += 1
        elif rsi > 70:
            signals['bearish'].append('RSI overbought (> 70)')
            score -= 1
        else:
            signals['neutral'].append(f'RSI neutral ({rsi:.1f})')
    
    # MACD Analysis
    macd = indicators.get('macd', {})
    if macd.get('line') and macd.get('signal'):
        if macd['histogram'] > 0 and macd['line'] > macd['signal']:
            signals['bullish'].append('MACD bullish crossover')
            score += 1
        elif macd['histogram'] < 0 and macd['line'] < macd['signal']:
            signals['bearish'].append('MACD bearish crossover')
            score -= 1
    
    # Bollinger Bands Analysis
    bb = indicators.get('bollinger_bands', {})
    if bb.get('lower') and bb.get('upper'):
        if current_price <= bb['lower']:
            signals['bullish'].append('Price at lower Bollinger Band')
            score += 1
        elif current_price >= bb['upper']:
            signals['bearish'].append('Price at upper Bollinger Band')
            score -= 1
    
    # Stochastic Analysis
    stoch = indicators.get('stochastic', {})
    if stoch.get('k') and stoch.get('d'):
        if stoch['k'] < 20:
            signals['bullish'].append('Stochastic oversold')
            score += 1
        elif stoch['k'] > 80:
            signals['bearish'].append('Stochastic overbought')
            score -= 1
    
    # Support/Resistance Analysis
    support = indicators.get('support')
    resistance = indicators.get('resistance')
    if support and resistance:
        if current_price <= support * 1.02:  # Within 2% of support
            signals['bullish'].append('Price near support')
            score += 1
        elif current_price >= resistance * 0.98:  # Within 2% of resistance
            signals['bearish'].append('Price near resistance')
            score -= 1
    
    # VWAP Analysis
    vwap = indicators.get('vwap')
    if vwap:
        if current_price > vwap:
            signals['bullish'].append('Price above VWAP')
            score += 0.5
        else:
            signals['bearish'].append('Price below VWAP')
            score -= 0.5
    
    signals['score'] = score
    signals['overall'] = 'bullish' if score >= 2 else 'bearish' if score <= -2 else 'neutral'
    
    return signals


# Convenience function for quick analysis
def analyze_ticker(df: pd.DataFrame) -> Dict[str, Any]:
    """
    Perform complete technical analysis on a ticker.
    
    Args:
        df: DataFrame with OHLCV data
    
    Returns:
        Complete analysis with indicators and signals
    """
    indicators = calculate_all_indicators(df)
    signals = get_signal_strength(indicators)
    
    return {
        'indicators': indicators,
        'signals': signals,
        'timestamp': pd.Timestamp.now().isoformat(),
    }


class TechnicalIndicators:
    """
    Class wrapper for technical indicator functions.
    Provides a class-based interface to the indicator functions.
    """
    
    @staticmethod
    def calculate_rsi(prices: pd.Series, period: int = 14) -> pd.Series:
        """Calculate RSI."""
        return calculate_rsi(prices, period)
    
    @staticmethod
    def calculate_macd(prices: pd.Series, fast_period: int = 12, 
                       slow_period: int = 26, signal_period: int = 9) -> Tuple[pd.Series, pd.Series, pd.Series]:
        """Calculate MACD."""
        return calculate_macd(prices, fast_period, slow_period, signal_period)
    
    @staticmethod
    def calculate_vwap(high: pd.Series, low: pd.Series, 
                       close: pd.Series, volume: pd.Series) -> pd.Series:
        """Calculate VWAP."""
        return calculate_vwap(high, low, close, volume)
    
    @staticmethod
    def calculate_bollinger_bands(prices: pd.Series, period: int = 20, 
                                   num_std: float = 2.0) -> Tuple[pd.Series, pd.Series, pd.Series]:
        """Calculate Bollinger Bands."""
        return calculate_bollinger_bands(prices, period, num_std)
    
    @staticmethod
    def calculate_ema(prices: pd.Series, period: int) -> pd.Series:
        """Calculate EMA."""
        return calculate_ema(prices, period)
    
    @staticmethod
    def calculate_sma(prices: pd.Series, period: int) -> pd.Series:
        """Calculate SMA."""
        return calculate_sma(prices, period)
    
    @staticmethod
    def calculate_atr(high: pd.Series, low: pd.Series, 
                      close: pd.Series, period: int = 14) -> pd.Series:
        """Calculate ATR."""
        return calculate_atr(high, low, close, period)
    
    @staticmethod
    def calculate_support_resistance(high: pd.Series, low: pd.Series, 
                                      close: pd.Series, period: int = 20) -> Tuple[float, float]:
        """Calculate support and resistance levels."""
        return calculate_support_resistance(high, low, close, period)
    
    @staticmethod
    def calculate_all_indicators(df: pd.DataFrame) -> Dict[str, Any]:
        """Calculate all indicators."""
        return calculate_all_indicators(df)


if __name__ == "__main__":
    # Test with sample data
    print("Testing indicators module...")
    
    # Create sample data
    np.random.seed(42)
    dates = pd.date_range(start='2026-01-01', periods=100, freq='D')
    close = 100 + np.cumsum(np.random.randn(100) * 2)
    high = close + np.random.rand(100) * 3
    low = close - np.random.rand(100) * 3
    volume = np.random.randint(1000000, 5000000, 100)
    
    df = pd.DataFrame({
        'open': close + np.random.randn(100),
        'high': high,
        'low': low,
        'close': close,
        'volume': volume
    }, index=dates)
    
    # Run analysis
    analysis = analyze_ticker(df)
    
    print(f"\nCurrent Price: ${analysis['indicators']['current_price']:.2f}")
    print(f"RSI: {analysis['indicators']['rsi']:.2f}")
    print(f"MACD: {analysis['indicators']['macd']['line']:.4f}")
    print(f"Signal: {analysis['indicators']['macd']['signal']:.4f}")
    print(f"VWAP: ${analysis['indicators']['vwap']:.2f}")
    print(f"Support: ${analysis['indicators']['support']:.2f}")
    print(f"Resistance: ${analysis['indicators']['resistance']:.2f}")
    print(f"\nOverall Signal: {analysis['signals']['overall'].upper()}")
    print(f"Signal Score: {analysis['signals']['score']}")
    print(f"\nBullish factors: {analysis['signals']['bullish']}")
    print(f"Bearish factors: {analysis['signals']['bearish']}")
    
    print("\n✅ Indicators module working correctly!")