import pandas as pd
import numpy as np
import json
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Tuple
import logging

class EMACrossoverStrategy:
    """
    EMA Crossover Trading Strategy with RSI, MACD, Volume, and ATR confirmation
    """
    
    def __init__(self, 
                 fast_ema_period: int = 12,
                 slow_ema_period: int = 26,
                 rsi_period: int = 14,
                 rsi_overbought: int = 70,
                 rsi_oversold: int = 30,
                 macd_fast: int = 12,
                 macd_slow: int = 26,
                 macd_signal: int = 9,
                 volume_ma_period: int = 20,
                 atr_period: int = 14,
                 atr_multiplier: float = 2.0,
                 risk_per_trade: float = 0.02):
        """
        Initialize the EMA Crossover Strategy
        
        Args:
            fast_ema_period: Fast EMA period
            slow_ema_period: Slow EMA period
            rsi_period: RSI period
            rsi_overbought: RSI overbought level
            rsi_oversold: RSI oversold level
            macd_fast: MACD fast period
            macd_slow: MACD slow period
            macd_signal: MACD signal period
            volume_ma_period: Volume moving average period
            atr_period: ATR period
            atr_multiplier: ATR multiplier for stop loss
            risk_per_trade: Risk per trade (2% default)
        """
        self.fast_ema_period = fast_ema_period
        self.slow_ema_period = slow_ema_period
        self.rsi_period = rsi_period
        self.rsi_overbought = rsi_overbought
        self.rsi_oversold = rsi_oversold
        self.macd_fast = macd_fast
        self.macd_slow = macd_slow
        self.macd_signal = macd_signal
        self.volume_ma_period = volume_ma_period
        self.atr_period = atr_period
        self.atr_multiplier = atr_multiplier
        self.risk_per_trade = risk_per_trade
        
        self.logger = logging.getLogger(__name__)
    
    def calculate_ema(self, data: pd.Series, period: int) -> pd.Series:
        """Calculate Exponential Moving Average"""
        return data.ewm(span=period, adjust=False).mean()
    
    def calculate_rsi(self, data: pd.Series, period: int = 14) -> pd.Series:
        """Calculate Relative Strength Index"""
        delta = data.diff()
        gain = (delta.where(delta > 0, 0)).rolling(window=period).mean()
        loss = (-delta.where(delta < 0, 0)).rolling(window=period).mean()
        rs = gain / loss
        rsi = 100 - (100 / (1 + rs))
        return rsi
    
    def calculate_macd(self, data: pd.Series) -> Tuple[pd.Series, pd.Series, pd.Series]:
        """Calculate MACD, Signal, and Histogram"""
        ema_fast = data.ewm(span=self.macd_fast, adjust=False).mean()
        ema_slow = data.ewm(span=self.macd_slow, adjust=False).mean()
        macd = ema_fast - ema_slow
        signal = macd.ewm(span=self.macd_signal, adjust=False).mean()
        histogram = macd - signal
        return macd, signal, histogram
    
    def calculate_atr(self, high: pd.Series, low: pd.Series, close: pd.Series) -> pd.Series:
        """Calculate Average True Range"""
        high_low = high - low
        high_close = np.abs(high - close.shift())
        low_close = np.abs(low - close.shift())
        
        ranges = pd.concat([high_low, high_close, low_close], axis=1)
        true_range = ranges.max(axis=1)
        
        atr = true_range.rolling(window=self.atr_period).mean()
        return atr
    
    def calculate_indicators(self, df: pd.DataFrame) -> pd.DataFrame:
        """Calculate all technical indicators"""
        df = df.copy()
        
        # EMAs
        df['ema_fast'] = self.calculate_ema(df['close'], self.fast_ema_period)
        df['ema_slow'] = self.calculate_ema(df['close'], self.slow_ema_period)
        
        # EMA Crossover signals
        df['ema_crossover'] = (df['ema_fast'] > df['ema_slow']).astype(int)
        df['ema_crossover_signal'] = df['ema_crossover'].diff()
        
        # RSI
        df['rsi'] = self.calculate_rsi(df['close'], self.rsi_period)
        
        # MACD
        df['macd'], df['macd_signal'], df['macd_histogram'] = self.calculate_macd(df['close'])
        
        # Volume MA
        df['volume_ma'] = df['volume'].rolling(window=self.volume_ma_period).mean()
        df['volume_ratio'] = df['volume'] / df['volume_ma']
        
        # ATR
        df['atr'] = self.calculate_atr(df['high'], df['low'], df['close'])
        
        return df
    
    def generate_signals(self, df: pd.DataFrame) -> pd.DataFrame:
        """Generate trading signals based on indicators"""
        df = self.calculate_indicators(df)
        
        # Initialize signals
        df['signal'] = 0
        df['signal_strength'] = 0
        df['signal_rationale'] = ''
        
        for i in range(max(self.slow_ema_period, self.rsi_period, self.atr_period), len(df)):
            current = df.iloc[i]
            prev = df.iloc[i-1]
            
            signal_score = 0
            rationale_parts = []
            
            # EMA Crossover Logic
            if current['ema_crossover_signal'] == 1:  # Bullish crossover
                signal_score += 3
                rationale_parts.append("Bullish EMA crossover")
            elif current['ema_crossover_signal'] == -1:  # Bearish crossover
                signal_score -= 3
                rationale_parts.append("Bearish EMA crossover")
            
            # RSI Confirmation
            if current['rsi'] < self.rsi_oversold:
                signal_score += 2
                rationale_parts.append(f"RSI oversold ({current['rsi']:.1f})")
            elif current['rsi'] > self.rsi_overbought:
                signal_score -= 2
                rationale_parts.append(f"RSI overbought ({current['rsi']:.1f})")
            
            # MACD Confirmation
            if current['macd_histogram'] > 0 and prev['macd_histogram'] <= 0:
                signal_score += 2
                rationale_parts.append("MACD bullish crossover")
            elif current['macd_histogram'] < 0 and prev['macd_histogram'] >= 0:
                signal_score -= 2
                rationale_parts.append("MACD bearish crossover")
            
            # Volume Confirmation
            if current['volume_ratio'] > 1.5:
                signal_score += 1 if signal_score > 0 else -1
                rationale_parts.append(f"High volume ({current['volume_ratio']:.1f}x)")
            
            # ATR-based dynamic thresholds
            volatility_factor = min(current['atr'] / current['close'] * 100, 5)  # Cap at 5%
            
            # Generate final signal
            if signal_score >= 4:  # Strong bullish signal
                df.iloc[i, df.columns.get_loc('signal')] = 1
                df.iloc[i, df.columns.get_loc('signal_strength')] = min(signal_score * 10, 100)
                df.iloc[i, df.columns.get_loc('signal_rationale')] = " | ".join(rationale_parts)
            elif signal_score <= -4:  # Strong bearish signal
                df.iloc[i, df.columns.get_loc('signal')] = -1
                df.iloc[i, df.columns.get_loc('signal_strength')] = min(abs(signal_score) * 10, 100)
                df.iloc[i, df.columns.get_loc('signal_rationale')] = " | ".join(rationale_parts)
        
        return df
    
    def calculate_position_size(self, 
                               account_balance: float, 
                               entry_price: float, 
                               stop_loss: float,
                               symbol: str) -> Dict:
        """Calculate position size based on risk management"""
        risk_amount = account_balance * self.risk_per_trade
        price_risk = abs(entry_price - stop_loss)
        
        if price_risk == 0:
            return {
                'position_size': 0,
                'stop_loss': stop_loss,
                'risk_amount': risk_amount,
                'risk_percentage': 0
            }
        
        position_size = risk_amount / price_risk
        
        return {
            'position_size': position_size,
            'stop_loss': stop_loss,
            'risk_amount': risk_amount,
            'risk_percentage': (risk_amount / account_balance) * 100
        }
    
    def generate_trading_signal(self, 
                                symbol: str, 
                                df: pd.DataFrame, 
                                account_balance: float,
                                current_position: Optional[Dict] = None) -> Optional[Dict]:
        """Generate a complete trading signal with risk management"""
        
        if df.empty or len(df) < max(self.slow_ema_period, self.rsi_period, self.atr_period):
            self.logger.warning(f"Insufficient data for {symbol}")
            return None
        
        df = self.generate_signals(df)
        latest = df.iloc[-1]
        prev = df.iloc[-2] if len(df) > 1 else latest
        
        signal_data = None
        
        # Entry Signals
        if latest['signal'] == 1 and current_position is None:  # Long entry
            entry_price = latest['close']
            stop_loss = entry_price - (latest['atr'] * self.atr_multiplier)
            take_profit = entry_price + (latest['atr'] * self.atr_multiplier * 2)
            
            position_info = self.calculate_position_size(
                account_balance, entry_price, stop_loss, symbol
            )
            
            signal_data = {
                'symbol': symbol,
                'action': 'LONG',
                'confidence': int(latest['signal_strength']),
                'status': 'NEW',
                'timestamp': datetime.now().isoformat(),
                'rationale': latest['signal_rationale'],
                'type': 'crypto' if 'USD' in symbol or 'USDT' in symbol else 'stock',
                'entry_price': entry_price,
                'stop_loss': position_info['stop_loss'],
                'take_profit': take_profit,
                'position_size': position_info['position_size'],
                'risk_amount': position_info['risk_amount'],
                'risk_percentage': position_info['risk_percentage'],
                'indicators': {
                    'rsi': round(latest['rsi'], 2),
                    'macd_histogram': round(latest['macd_histogram'], 4),
                    'volume_ratio': round(latest['volume_ratio'], 2),
                    'atr': round(latest['atr'], 4),
                    'ema_fast': round(latest['ema_fast'], 4),
                    'ema_slow': round(latest['ema_slow'], 4)
                }
            }
        
        elif latest['signal'] == -1 and current_position is not None:  # Exit/Short
            if current_position.get('side') == 'long':
                # Exit long position
                signal_data = {
                    'symbol': symbol,
                    'action': 'EXIT_LONG',
                    'confidence': int(latest['signal_strength']),
                    'status': 'NEW',
                    'timestamp': datetime.now().isoformat(),
                    'rationale': f"Exit signal: {latest['signal_rationale']}",
                    'type': 'crypto' if 'USD' in symbol or 'USDT' in symbol else 'stock',
                    'current_price': latest['close'],
                    'indicators': {
                        'rsi': round(latest['rsi'], 2),
                        'macd_histogram': round(latest['macd_histogram'], 4),
                        'volume_ratio': round(latest['volume_ratio'], 2)
                    }
                }
        
        return signal_data

class EMACrossoverSignalGenerator:
    """Signal generator that integrates with the existing trading framework"""
    
    def __init__(self, config_path: str = "/home/sh0ter/.openclaw/workspace/daytrader/config/trading_config.json"):
        self.config_path = config_path
        self.strategy = EMACrossoverStrategy()
        self.logger = logging.getLogger(__name__)
        
        # Load configuration
        try:
            with open(config_path, 'r') as f:
                self.config = json.load(f)
        except FileNotFoundError:
            self.logger.warning(f"Config file not found at {config_path}, using defaults")
            self.config = {}
    
    def get_portfolio_state(self) -> Dict:
        """Get current portfolio state from existing files"""
        try:
            # Try to read portfolio info
            with open('/home/sh0ter/.openclaw/workspace/daytrader/state/portfolio.json', 'r') as f:
                portfolio = json.load(f)
                
            account_balance = portfolio.get('total_value', 10000)
            positions = portfolio.get('positions', [])
            
            return {
                'account_balance': account_balance,
                'positions': positions,
                'cash': portfolio.get('cash', 1000)
            }
        except FileNotFoundError:
            self.logger.warning("Portfolio file not found, using defaults")
            return {
                'account_balance': 10000,
                'positions': [],
                'cash': 1000
            }
    
    def generate_signals_for_watchlist(self, watchlist: List[str]) -> List[Dict]:
        """Generate signals for all symbols in watchlist"""
        portfolio_state = self.get_portfolio_state()
        signals = []
        
        for symbol in watchlist:
            try:
                # Get historical data (mock data for now - in real implementation, this would fetch from API)
                df = self._get_historical_data(symbol)
                
                if df is None or df.empty:
                    continue
                
                # Check if we have a current position
                current_position = None
                for pos in portfolio_state['positions']:
                    if pos.get('symbol') == symbol:
                        current_position = pos
                        break
                
                # Generate signal
                signal = self.strategy.generate_trading_signal(
                    symbol=symbol,
                    df=df,
                    account_balance=portfolio_state['account_balance'],
                    current_position=current_position
                )
                
                if signal:
                    signals.append(signal)
                    
            except Exception as e:
                self.logger.error(f"Error generating signal for {symbol}: {e}")
        
        return signals
    
    def _get_historical_data(self, symbol: str) -> Optional[pd.DataFrame]:
        """Get historical data for a symbol (mock implementation)"""
        # In a real implementation, this would fetch data from your data provider
        # For now, we'll create mock data with realistic patterns
        
        try:
            # Try to read from existing data file if available
            data_path = f"/home/sh0ter/.openclaw/workspace/daytrader/data/{symbol.replace('/', '_')}_data.csv"
            df = pd.read_csv(data_path)
            df['timestamp'] = pd.to_datetime(df['timestamp'])
            df.set_index('timestamp', inplace=True)
            return df
        except FileNotFoundError:
            # Generate mock data for demonstration
            self.logger.warning(f"No data file found for {symbol}, generating mock data")
            return self._generate_mock_data(symbol)
    
    def _generate_mock_data(self, symbol: str, periods: int = 100) -> pd.DataFrame:
        """Generate mock OHLCV data for testing"""
        np.random.seed(42)  # For reproducible results
        
        dates = pd.date_range(end=datetime.now(), periods=periods, freq='1h')
        
        # Generate price data with some trend
        base_price = 100
        returns = np.random.normal(0.001, 0.02, periods)
        prices = base_price * np.exp(np.cumsum(returns))
        
        # Generate OHLC
        opens = prices * (1 + np.random.normal(0, 0.001, periods))
        highs = prices * (1 + np.random.normal(0.002, 0.001, periods))
        lows = prices * (1 - np.random.normal(0.002, 0.001, periods))
        closes = prices
        
        # Generate volume
        volumes = np.random.normal(1000000, 200000, periods)
        volumes = np.maximum(volumes, 100000)  # Ensure positive volume
        
        df = pd.DataFrame({
            'timestamp': dates,
            'open': opens,
            'high': highs,
            'low': lows,
            'close': closes,
            'volume': volumes
        })
        
        df.set_index('timestamp', inplace=True)
        return df
    
    def save_signals(self, signals: List[Dict], signal_type: str = "crypto"):
        """Save signals to the appropriate JSON file"""
        if signal_type == "crypto":
            file_path = "/home/sh0ter/.openclaw/workspace/daytrader/state/crypto_signals.json"
        else:
            file_path = "/home/sh0ter/.openclaw/workspace/daytrader/state/stock_signals.json"
        
        try:
            # Read existing signals
            try:
                with open(file_path, 'r') as f:
                    existing_signals = json.load(f)
            except (FileNotFoundError, json.JSONDecodeError):
                existing_signals = []
            
            # Add new signals
            existing_signals.extend(signals)
            
            # Keep only recent signals (last 24 hours)
            cutoff_time = datetime.now() - timedelta(hours=24)
            existing_signals = [
                s for s in existing_signals 
                if datetime.fromisoformat(s['timestamp'].replace('Z', '+00:00')) > cutoff_time
            ]
            
            # Save updated signals
            with open(file_path, 'w') as f:
                json.dump(existing_signals, f, indent=2)
            
            self.logger.info(f"Saved {len(signals)} {signal_type} signals to {file_path}")
            
        except Exception as e:
            self.logger.error(f"Error saving signals: {e}")
    
    def run_signal_generation(self, watchlist: Optional[List[str]] = None):
        """Main entry point for signal generation"""
        if watchlist is None:
            # Default watchlist
            watchlist = [
                "BTC/USD", "ETH/USD", "SOL/USD", "RENDERUSD", 
                "DOTUSD", "BATUSD", "ADA/USD", "AVAX/USD"
            ]
        
        self.logger.info(f"Generating signals for {len(watchlist)} symbols")
        
        # Generate signals
        signals = self.generate_signals_for_watchlist(watchlist)
        
        # Separate crypto and stock signals
        crypto_signals = [s for s in signals if s['type'] == 'crypto']
        stock_signals = [s for s in signals if s['type'] == 'stock']
        
        # Save signals
        if crypto_signals:
            self.save_signals(crypto_signals, "crypto")
        if stock_signals:
            self.save_signals(stock_signals, "stock")
        
        return {
            'crypto_signals': crypto_signals,
            'stock_signals': stock_signals,
            'total_signals': len(signals)
        }

# Example usage and backtesting functionality
class EMACrossoverBacktester:
    """Backtesting engine for the EMA Crossover Strategy"""
    
    def __init__(self, strategy: EMACrossoverStrategy):
        self.strategy = strategy
        self.logger = logging.getLogger(__name__)
    
    def run_backtest(self, df: pd.DataFrame, initial_capital: float = 10000) -> Dict:
        """Run backtest on historical data"""
        df = self.strategy.generate_signals(df)
        
        # Initialize backtest variables
        capital = initial_capital
        position = 0
        entry_price = 0
        trades = []
        equity_curve = []
        
        for i in range(len(df)):
            current = df.iloc[i]
            
            # Update equity
            current_equity = capital + (position * current['close'] if position > 0 else 0)
            equity_curve.append({
                'timestamp': current.name,
                'equity': current_equity
            })
            
            # Entry logic
            if current['signal'] == 1 and position == 0:
                position_size = (capital * 0.95) / current['close']  # Use 95% of capital
                position = position_size
                entry_price = current['close']
                capital *= 0.05  # Keep 5% as cash
                
                trades.append({
                    'type': 'entry',
                    'timestamp': current.name,
                    'price': entry_price,
                    'size': position_size,
                    'signal_strength': current['signal_strength']
                })
                
                self.logger.info(f"Entry at {entry_price:.4f} on {current.name}")
            
            # Exit logic
            elif current['signal'] == -1 and position > 0:
                exit_price = current['close']
                pnl = (exit_price - entry_price) * position
                capital += (position * exit_price)
                
                trades.append({
                    'type': 'exit',
                    'timestamp': current.name,
                    'price': exit_price,
                    'pnl': pnl,
                    'return_pct': (exit_price - entry_price) / entry_price * 100
                })
                
                self.logger.info(f"Exit at {exit_price:.4f} on {current.name}, PnL: {pnl:.2f}")
                
                position = 0
                entry_price = 0
        
        # Calculate performance metrics
        if len(equity_curve) > 1:
            equity_values = [e['equity'] for e in equity_curve]
            returns = pd.Series(equity_values).pct_change().dropna()
            
            total_return = (equity_values[-1] - initial_capital) / initial_capital * 100
            sharpe_ratio = returns.mean() / returns.std() * np.sqrt(252) if returns.std() > 0 else 0
            max_drawdown = self._calculate_max_drawdown(equity_values)
            win_rate = len([t for t in trades if t.get('pnl', 0) > 0]) / len([t for t in trades if t['type'] == 'exit']) if trades else 0
            
            return {
                'total_return_pct': total_return,
                'sharpe_ratio': sharpe_ratio,
                'max_drawdown_pct': max_drawdown,
                'win_rate_pct': win_rate * 100,
                'num_trades': len([t for t in trades if t['type'] == 'exit']),
                'final_equity': equity_values[-1],
                'equity_curve': equity_curve,
                'trades': trades
            }
        
        return {'error': 'Insufficient data for backtest'}
    
    def _calculate_max_drawdown(self, equity_curve: List[float]) -> float:
        """Calculate maximum drawdown"""
        peak = equity_curve[0]
        max_dd = 0
        
        for equity in equity_curve:
            if equity > peak:
                peak = equity
            dd = (peak - equity) / peak * 100
            if dd > max_dd:
                max_dd = dd
        
        return max_dd
    
    def print_backtest_results(self, results: Dict):
        """Print formatted backtest results"""
        if 'error' in results:
            print(f"Backtest error: {results['error']}")
            return
        
        print("=" * 50)
        print("BACKTEST RESULTS")
        print("=" * 50)
        print(f"Total Return: {results['total_return_pct']:.2f}%")
        print(f"Sharpe Ratio: {results['sharpe_ratio']:.2f}")
        print(f"Max Drawdown: {results['max_drawdown_pct']:.2f}%")
        print(f"Win Rate: {results['win_rate_pct']:.2f}%")
        print(f"Number of Trades: {results['num_trades']}")
        print(f"Final Equity: ${results['final_equity']:.2f}")
        print("=" * 50)

# Main execution function
def main():
    """Main function to run the EMA Crossover Strategy"""
    logging.basicConfig(level=logging.INFO)
    
    # Initialize strategy
    strategy = EMACrossoverStrategy(
        fast_ema_period=12,
        slow_ema_period=26,
        rsi_period=14,
        risk_per_trade=0.02
    )
    
    # Initialize signal generator
    signal_generator = EMACrossoverSignalGenerator()
    
    # Run signal generation
    results = signal_generator.run_signal_generation()
    
    print(f"Generated {results['total_signals']} signals:")
    print(f"  - Crypto: {len(results['crypto_signals'])}")
    print(f"  - Stocks: {len(results['stock_signals'])}")
    
    # Print signals
    for signal in results['crypto_signals']:
        print(f"\nCrypto Signal: {signal['symbol']}")
        print(f"  Action: {signal['action']}")
        print(f"  Confidence: {signal['confidence']}%")
        print(f"  Rationale: {signal['rationale']}")
        if 'entry_price' in signal:
            print(f"  Entry: ${signal['entry_price']:.4f}")
            print(f"  Stop Loss: ${signal['stop_loss']:.4f}")
            print(f"  Take Profit: ${signal['take_profit']:.4f}")
            print(f"  Position Size: {signal['position_size']:.4f}")
    
    return results

if __name__ == "__main__":
    main()