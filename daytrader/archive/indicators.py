"""
Technical indicators for day trading analysis.
Manual implementation since pandas-ta doesn't support Python 3.14.
"""
import numpy as np
import pandas as pd


def SMA(data: pd.Series, period: int) -> pd.Series:
    """Simple Moving Average."""
    return data.rolling(window=period).mean()


def EMA(data: pd.Series, period: int) -> pd.Series:
    """Exponential Moving Average."""
    return data.ewm(span=period, adjust=False).mean()


def RSI(close: pd.Series, period: int = 14) -> pd.Series:
    """
    Relative Strength Index.
    
    Args:
        close: Close prices
        period: RSI period (default 14)
    
    Returns:
        RSI values
    """
    delta = close.diff()
    gain = delta.where(delta > 0, 0)
    loss = (-delta).where(delta < 0, 0)
    
    avg_gain = gain.rolling(window=period).mean()
    avg_loss = loss.rolling(window=period).mean()
    
    rs = avg_gain / avg_loss
    rsi = 100 - (100 / (1 + rs))
    
    return rsi


def MACD(close: pd.Series, fast: int = 12, slow: int = 26, signal: int = 9) -> dict:
    """
    Moving Average Convergence Divergence.
    
    Args:
        close: Close prices
        fast: Fast EMA period
        slow: Slow EMA period
        signal: Signal line period
    
    Returns:
        Dictionary with 'macd', 'signal', and 'histogram' series
    """
    ema_fast = EMA(close, fast)
    ema_slow = EMA(close, slow)
    macd_line = ema_fast - ema_slow
    signal_line = EMA(macd_line, signal)
    histogram = macd_line - signal_line
    
    return {
        'macd': macd_line,
        'signal': signal_line,
        'histogram': histogram
    }


def BollingerBands(close: pd.Series, period: int = 20, std_dev: float = 2) -> dict:
    """
    Bollinger Bands.
    
    Args:
        close: Close prices
        period: Moving average period
        std_dev: Standard deviation multiplier
    
    Returns:
        Dictionary with 'upper', 'middle', and 'lower' bands
    """
    middle = SMA(close, period)
    std = close.rolling(window=period).std()
    upper = middle + (std * std_dev)
    lower = middle - (std * std_dev)
    
    return {
        'upper': upper,
        'middle': middle,
        'lower': lower
    }


def ATR(high: pd.Series, low: pd.Series, close: pd.Series, period: int = 14) -> pd.Series:
    """
    Average True Range.
    
    Args:
        high: High prices
        low: Low prices
        close: Close prices
        period: ATR period
    
    Returns:
        ATR values
    """
    high_low = high - low
    high_close = np.abs(high - close.shift(1))
    low_close = np.abs(low - close.shift(1))
    
    true_range = pd.concat([high_low, high_close, low_close], axis=1).max(axis=1)
    atr = true_range.rolling(window=period).mean()
    
    return atr


def Stochastic(high: pd.Series, low: pd.Series, close: pd.Series, 
               k_period: int = 14, d_period: int = 3) -> dict:
    """
    Stochastic Oscillator.
    
    Args:
        high: High prices
        low: Low prices
        close: Close prices
        k_period: %K period
        d_period: %D period
    
    Returns:
        Dictionary with 'k' and 'd' series
    """
    lowest_low = low.rolling(window=k_period).min()
    highest_high = high.rolling(window=k_period).max()
    
    k = 100 * ((close - lowest_low) / (highest_high - lowest_low))
    d = k.rolling(window=d_period).mean()
    
    return {
        'k': k,
        'd': d
    }


def VWAP(high: pd.Series, low: pd.Series, close: pd.Series, 
         volume: pd.Series) -> pd.Series:
    """
    Volume Weighted Average Price.
    
    Args:
        high: High prices
        low: Low prices
        close: Close prices
        volume: Volume
    
    Returns:
        VWAP values
    """
    typical_price = (high + low + close) / 3
    vwap = (typical_price * volume).cumsum() / volume.cumsum()
    return vwap


def VolumeProfile(close: pd.Series, volume: pd.Series, bins: int = 20) -> dict:
    """
    Volume Profile - Volume at each price level.
    
    Args:
        close: Close prices
        volume: Volume
        bins: Number of price bins
    
    Returns:
        Dictionary with price levels and volumes
    """
    hist, bin_edges = np.histogram(close, bins=bins, weights=volume)
    bin_centers = (bin_edges[:-1] + bin_edges[1:]) / 2
    
    return {
        'prices': bin_centers,
        'volumes': hist
    }


def Momentum(close: pd.Series, period: int = 10) -> pd.Series:
    """
    Momentum indicator.
    
    Args:
        close: Close prices
        period: Momentum period
    
    Returns:
        Momentum values (rate of change)
    """
    return close / close.shift(period) * 100


def ADX(high: pd.Series, low: pd.Series, close: pd.Series, 
        period: int = 14) -> dict:
    """
    Average Directional Index.
    
    Args:
        high: High prices
        low: Low prices
        close: Close prices
        period: ADX period
    
    Returns:
        Dictionary with 'adx', 'plus_di', 'minus_di'
    """
    plus_dm = high.diff()
    minus_dm = -low.diff()
    
    plus_dm = plus_dm.where((plus_dm > minus_dm) & (plus_dm > 0), 0)
    minus_dm = minus_dm.where((minus_dm > plus_dm) & (minus_dm > 0), 0)
    
    atr = ATR(high, low, close, period)
    
    plus_di = 100 * (EMA(plus_dm, period) / atr)
    minus_di = 100 * (EMA(minus_dm, period) / atr)
    
    dx = 100 * np.abs(plus_di - minus_di) / (plus_di + minus_di)
    adx = EMA(dx, period)
    
    return {
        'adx': adx,
        'plus_di': plus_di,
        'minus_di': minus_di
    }


def SupportResistance(close: pd.Series, window: int = 20) -> dict:
    """
    Support and Resistance levels.
    
    Args:
        close: Close prices
        window: Lookback window
    
    Returns:
        Dictionary with 'support' and 'resistance' levels
    """
    rolling_max = close.rolling(window=window).max()
    rolling_min = close.rolling(window=window).min()
    
    return {
        'support': rolling_min,
        'resistance': rolling_max
    }


def generate_signals(df: pd.DataFrame) -> pd.DataFrame:
    """
    Generate trading signals based on multiple indicators.
    
    Args:
        df: DataFrame with OHLCV data
    
    Returns:
        DataFrame with signals
    """
    df = df.copy()
    
    # Calculate all indicators
    df['rsi'] = RSI(df['close'])
    
    macd_data = MACD(df['close'])
    df['macd'] = macd_data['macd']
    df['macd_signal'] = macd_data['signal']
    df['macd_hist'] = macd_data['histogram']
    
    bb_data = BollingerBands(df['close'])
    df['bb_upper'] = bb_data['upper']
    df['bb_middle'] = bb_data['middle']
    df['bb_lower'] = bb_data['lower']
    
    df['atr'] = ATR(df['high'], df['low'], df['close'])
    
    stoch_data = Stochastic(df['high'], df['low'], df['close'])
    df['stoch_k'] = stoch_data['k']
    df['stoch_d'] = stoch_data['d']
    
    df['sma_20'] = SMA(df['close'], 20)
    df['sma_50'] = SMA(df['close'], 50)
    df['ema_9'] = EMA(df['close'], 9)
    
    # Generate signals
    df['signal'] = pd.Series(0.0, index=df.index, dtype='float64')  # float for fractional signals
    
    # RSI signals
    df.loc[df['rsi'] < 30, 'signal'] += 1  # Oversold - potential buy
    df.loc[df['rsi'] > 70, 'signal'] -= 1   # Overbought - potential sell
    
    # MACD signals
    df.loc[(df['macd'] > df['macd_signal']) & 
           (df['macd'].shift(1) <= df['macd_signal'].shift(1)), 'signal'] += 1
    df.loc[(df['macd'] < df['macd_signal']) & 
           (df['macd'].shift(1) >= df['macd_signal'].shift(1)), 'signal'] -= 1
    
    # Bollinger Band signals
    df.loc[df['close'] < df['bb_lower'], 'signal'] += 0.5
    df.loc[df['close'] > df['bb_upper'], 'signal'] -= 0.5
    
    # Stochastic signals
    df.loc[(df['stoch_k'] < 20) & (df['stoch_k'] > df['stoch_d']), 'signal'] += 0.5
    df.loc[(df['stoch_k'] > 80) & (df['stoch_k'] < df['stoch_d']), 'signal'] -= 0.5
    
    # Trend signals
    df.loc[(df['close'] > df['sma_20']) & (df['sma_20'] > df['sma_50']), 'signal'] += 0.5
    df.loc[(df['close'] < df['sma_20']) & (df['sma_20'] < df['sma_50']), 'signal'] -= 0.5
    
    # Normalize signal strength
    df['signal_strength'] = df['signal'] / 3.0  # Max possible score is ~3
    df['signal_strength'] = df['signal_strength'].clip(-1, 1)
    
    return df