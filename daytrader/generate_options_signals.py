#!/usr/bin/env python3
"""
Options Signal Generator for Daytrader

Generates options trading signals based on market conditions and technical analysis.
Strategies implemented:
- Long Calls (bullish directional)
- Long Puts (bearish directional / portfolio protection)
- Cash-Secured Puts (income generation)
- Protective Puts (hedge existing long positions)
- Straddles/Strangles (earnings/volatility plays)

Uses EST timezone for all timestamps.
"""

import json
import sys
from datetime import datetime, timedelta
from pathlib import Path
from typing import Optional

# Add parent directory to path for imports
sys.path.insert(0, str(Path(__file__).parent))

from utils.timezone import get_est_now, get_market_session, is_market_open


class OptionsSignalGenerator:
    """Generate options trading signals with proper risk management."""

    def __init__(self, portfolio: Optional[dict] = None, market_conditions: Optional[dict] = None):
        """
        Initialize the options signal generator.

        Args:
            portfolio: Current portfolio state with positions
            market_conditions: Current market data (VIX, trend, etc.)
        """
        self.portfolio = portfolio or self._default_portfolio()
        self.market_conditions = market_conditions or self._default_market_conditions()
        self.timestamp = get_est_now()
        self.session = get_market_session(self.timestamp)

    def _default_portfolio(self) -> dict:
        """Default portfolio structure."""
        return {
            'cash': 100000.00,
            'total_value': 100000.00,
            'long_positions': [],
            'options_positions': []
        }

    def _default_market_conditions(self) -> dict:
        """Default market conditions."""
        return {
            'vix': 20.0,
            'trend': 'neutral',
            'spy_price': 500.0,
            'qqq_price': 450.0,
            'market_sentiment': 'neutral'
        }

    def generate_all_signals(self) -> dict:
        """Generate all options signals."""
        signals = {
            'timestamp': self.timestamp.isoformat(),
            'market_session': self.session,
            'market_open': is_market_open(self.timestamp),
            'market_conditions': self.market_conditions,
            'strategies': {}
        }

        # Only generate directional signals during market hours
        if self.session in ['open', 'pre_market']:
            signals['strategies']['long_calls'] = self._generate_long_calls()
            signals['strategies']['long_puts'] = self._generate_long_puts()
            signals['strategies']['cash_secured_puts'] = self._generate_cash_secured_puts()

        # Hedging and protection can be done anytime
        signals['strategies']['protective_puts'] = self._generate_protective_puts()

        # Volatility plays
        signals['strategies']['volatility_plays'] = self._generate_volatility_plays()

        # Summary
        signals['summary'] = self._create_summary(signals['strategies'])

        return signals

    def _generate_long_calls(self) -> list:
        """
        Generate long call signals for bullish setups.

        Strategy: Buy ATM or slightly OTM calls on stocks with:
        - Strong momentum (>70 score)
        - RSI not overbought (<70)
        - Breaking above resistance
        """
        signals = []

        # Bullish conditions for long calls
        if self.market_conditions['vix'] > 30:
            # High volatility - expensive options, avoid new long calls
            return signals

        # Example watchlist with mock data (replace with actual scanner)
        bullish_candidates = self._scan_bullish_candidates()

        for stock in bullish_candidates:
            if stock['momentum_score'] > 70 and stock['rsi'] < 70:
                # Calculate ATM strike
                atm_strike = round(stock['price'] / 5) * 5  # Round to nearest $5

                # Find expiration (30 DTE)
                expiration = self._get_expiration(30)

                # Estimate premium (simplified - would use real option chain)
                days_to_expiry = 30
                implied_vol = self.market_conditions['vix'] / 100
                premium = self._estimate_call_premium(
                    stock['price'], atm_strike, days_to_expiry, implied_vol
                )

                max_loss = premium * 100  # Per contract
                breakeven = atm_strike + premium

                # Risk check - max 2% of portfolio per trade
                if max_loss > self.portfolio['total_value'] * 0.02:
                    continue

                signals.append({
                    'symbol': stock['symbol'],
                    'action': 'BUY_CALL',
                    'strike': atm_strike,
                    'expiration': expiration,
                    'premium': round(premium, 2),
                    'max_loss': round(max_loss, 2),
                    'breakeven': round(breakeven, 2),
                    'delta': 0.50,  # ATM
                    'dte': 30,
                    'rationale': f"Bullish momentum ({stock['momentum_score']}), RSI {stock['rsi']:.1f}",
                    'technical_setup': stock.get('setup', 'breakout'),
                    'risk_reward': '1:2' if stock['momentum_score'] > 80 else '1:1.5'
                })

        return signals

    def _generate_long_puts(self) -> list:
        """
        Generate long put signals for bearish setups.

        Strategy: Buy OTM puts for:
        - Bearish momentum (<30 score)
        - Portfolio protection when VIX > 25
        - Breaking below support
        """
        signals = []

        # Portfolio protection via SPY puts when VIX is elevated
        if self.market_conditions['vix'] > 25:
            spy_price = self.market_conditions['spy_price']
            otm_strike = round(spy_price * 0.95 / 5) * 5  # 5% OTM
            expiration = self._get_expiration(60)  # 2 months for protection

            # Estimate premium
            implied_vol = self.market_conditions['vix'] / 100
            premium = self._estimate_put_premium(
                spy_price, otm_strike, 60, implied_vol
            )

            signals.append({
                'symbol': 'SPY',
                'action': 'BUY_PUT',
                'put_type': 'portfolio_protection',
                'strike': otm_strike,
                'expiration': expiration,
                'premium': round(premium, 2),
                'max_loss': round(premium * 100, 2),
                'delta': -0.30,
                'dte': 60,
                'rationale': f"Portfolio protection, VIX {self.market_conditions['vix']:.1f}",
                'contracts_recommended': max(1, int(self.portfolio['total_value'] / 50000))
            })

        # Bearish individual stocks
        bearish_candidates = self._scan_bearish_candidates()

        for stock in bearish_candidates:
            if stock['momentum_score'] < 30 and stock['rsi'] > 60:
                otm_strike = round(stock['price'] * 0.95 / 5) * 5  # 5% OTM
                expiration = self._get_expiration(30)

                implied_vol = self.market_conditions['vix'] / 100
                premium = self._estimate_put_premium(
                    stock['price'], otm_strike, 30, implied_vol
                )

                max_loss = premium * 100

                if max_loss > self.portfolio['total_value'] * 0.02:
                    continue

                signals.append({
                    'symbol': stock['symbol'],
                    'action': 'BUY_PUT',
                    'put_type': 'directional',
                    'strike': otm_strike,
                    'expiration': expiration,
                    'premium': round(premium, 2),
                    'max_loss': round(max_loss, 2),
                    'delta': -0.30,
                    'dte': 30,
                    'rationale': f"Bearish setup, momentum {stock['momentum_score']}",
                    'technical_setup': stock.get('setup', 'breakdown')
                })

        return signals

    def _generate_cash_secured_puts(self) -> list:
        """
        Generate cash-secured put signals for income.

        Strategy: Sell OTM puts on stocks you want to own:
        - High IV rank (>50)
        - 30 DTE
        - Delta -0.30 (30% probability of assignment)
        - Max 15% of portfolio per position
        """
        signals = []
        cash = self.portfolio['cash']

        csp_candidates = self._scan_csp_candidates()

        for stock in csp_candidates:
            if stock.get('iv_rank', 0) < 50:
                continue

            # 5% OTM strike
            otm_strike = round(stock['price'] * 0.95 / 5) * 5
            expiration = self._get_expiration(30)

            # Cash required if assigned (100 shares)
            cash_required = otm_strike * 100

            # Position sizing - max 15% per CSP
            if cash_required > cash * 0.15:
                continue

            # Estimate premium received
            implied_vol = stock.get('iv_percentile', 50) / 100
            premium = self._estimate_put_premium(
                stock['price'], otm_strike, 30, implied_vol
            )

            # Calculate annualized yield
            days_to_expiry = 30
            yield_pct = (premium / otm_strike) * 100
            annualized_yield = yield_pct * (365 / days_to_expiry)

            # Only take trades with >15% annualized yield
            if annualized_yield < 15:
                continue

            signals.append({
                'symbol': stock['symbol'],
                'action': 'SELL_PUT',
                'strategy': 'cash_secured_put',
                'strike': otm_strike,
                'expiration': expiration,
                'premium_received': round(premium, 2),
                'max_profit': round(premium * 100, 2),
                'cash_required': cash_required,
                'annualized_yield': round(annualized_yield, 1),
                'delta': -0.30,
                'dte': 30,
                'rationale': f"CSP: {annualized_yield:.1f}% annual yield, IV rank {stock['iv_rank']}",
                'assignment_probability': 30,
                'notes': f"Willing to own {stock['symbol']} at ${otm_strike}"
            })

        return signals

    def _generate_protective_puts(self) -> list:
        """
        Generate protective put signals for existing long positions.

        Strategy: Buy OTM puts to hedge large positions (>15% of portfolio):
        - Delta -0.20 (far OTM for cheaper protection)
        - 30 DTE
        - Roll monthly
        """
        signals = []

        for position in self.portfolio.get('long_positions', []):
            position_value = position.get('value', 0)
            position_pct = position_value / self.portfolio['total_value']

            # Only hedge positions >15% of portfolio
            if position_pct < 0.15:
                continue

            symbol = position['symbol']
            current_price = position.get('current_price', position.get('entry_price', 0))

            if current_price == 0:
                continue

            # 10% OTM for cheaper protection
            otm_strike = round(current_price * 0.90 / 5) * 5
            expiration = self._get_expiration(30)

            # Estimate premium (cheaper than directional puts)
            implied_vol = self.market_conditions['vix'] / 100
            premium = self._estimate_put_premium(
                current_price, otm_strike, 30, implied_vol
            )

            hedge_cost_pct = (premium * 100) / position_value * 100

            signals.append({
                'symbol': symbol,
                'action': 'BUY_PROTECTIVE_PUT',
                'underlying_shares': position.get('shares', 0),
                'underlying_value': position_value,
                'strike': otm_strike,
                'expiration': expiration,
                'premium': round(premium, 2),
                'total_cost': round(premium * 100, 2),
                'hedge_cost_pct': round(hedge_cost_pct, 2),
                'protection_level': '10% OTM',
                'delta': -0.20,
                'dte': 30,
                'rationale': f"Hedge {position_pct*100:.1f}% portfolio allocation",
                'breakeven_protection': current_price - premium
            })

        return signals

    def _generate_volatility_plays(self) -> list:
        """
        Generate volatility-based signals (straddles/strangles).

        Strategy: Buy straddles before:
        - Earnings (within 7 days)
        - VIX spikes (>30)
        - Expected move > 2x premium paid
        """
        signals = []

        # Check for VIX spike
        if self.market_conditions['vix'] > 30:
            # Consider VIX plays (VXX, UVXY)
            signals.append({
                'symbol': 'VXX',
                'action': 'BUY_CALL',
                'strategy': 'volatility_play',
                'rationale': f"VIX spike play (VIX at {self.market_conditions['vix']:.1f})",
                'note': 'High risk - VIX mean reverts'
            })

        # Earnings calendar plays (mock data - integrate with actual calendar)
        earnings_plays = self._get_earnings_calendar()

        for stock in earnings_plays:
            if stock['days_to_earnings'] <= 7:
                current_price = stock['price']

                # ATM straddle
                atm_strike = round(current_price / 5) * 5
                expiration = self._get_expiration(14)

                # Estimate combined premium
                implied_vol = self.market_conditions['vix'] / 100 * 1.5  # Elevated IV
                call_premium = self._estimate_call_premium(
                    current_price, atm_strike, 14, implied_vol
                )
                put_premium = self._estimate_put_premium(
                    current_price, atm_strike, 14, implied_vol
                )
                total_premium = call_premium + put_premium

                # Expected move from historical
                expected_move = stock.get('avg_move_pct', 5) * current_price / 100

                # Only if expected move > 2x premium
                if expected_move > total_premium * 2:
                    signals.append({
                        'symbol': stock['symbol'],
                        'action': 'BUY_STRADDLE',
                        'strategy': 'earnings_play',
                        'call_strike': atm_strike,
                        'put_strike': atm_strike,
                        'expiration': expiration,
                        'total_premium': round(total_premium, 2),
                        'max_loss': round(total_premium * 100, 2),
                        'expected_move': round(expected_move, 2),
                        'days_to_earnings': stock['days_to_earnings'],
                        'rationale': f"Earnings straddle, expected move ${expected_move:.2f} > premium ${total_premium:.2f}"
                    })

        return signals

    def _create_summary(self, strategies: dict) -> dict:
        """Create summary of all signals."""
        total_signals = sum(len(signals) for signals in strategies.values())

        return {
            'total_signals': total_signals,
            'by_strategy': {k: len(v) for k, v in strategies.items()},
            'timestamp': self.timestamp.isoformat(),
            'market_session': self.session,
            'portfolio_value': self.portfolio['total_value'],
            'cash_available': self.portfolio['cash']
        }

    # Helper methods
    def _scan_bullish_candidates(self) -> list:
        """Scan for bullish candidates (placeholder - integrate with actual scanner)."""
        # Mock data - replace with actual scanner
        return [
            {'symbol': 'AAPL', 'price': 175.0, 'momentum_score': 75, 'rsi': 65, 'setup': 'breakout'},
            {'symbol': 'MSFT', 'price': 420.0, 'momentum_score': 72, 'rsi': 60, 'setup': 'trend_following'},
            {'symbol': 'NVDA', 'price': 890.0, 'momentum_score': 85, 'rsi': 68, 'setup': 'momentum'},
        ]

    def _scan_bearish_candidates(self) -> list:
        """Scan for bearish candidates (placeholder)."""
        return [
            {'symbol': 'XLE', 'price': 85.0, 'momentum_score': 25, 'rsi': 65, 'setup': 'breakdown'},
            {'symbol': 'TLT', 'price': 95.0, 'momentum_score': 20, 'rsi': 70, 'setup': 'trend_reversal'},
        ]

    def _scan_csp_candidates(self) -> list:
        """Scan for CSP candidates (placeholder)."""
        return [
            {'symbol': 'AMD', 'price': 150.0, 'iv_rank': 65, 'iv_percentile': 70},
            {'symbol': 'INTC', 'price': 25.0, 'iv_rank': 55, 'iv_percentile': 60},
            {'symbol': 'PLTR', 'price': 22.0, 'iv_rank': 80, 'iv_percentile': 85},
        ]

    def _get_earnings_calendar(self) -> list:
        """Get earnings calendar (placeholder - integrate with actual API)."""
        return [
            {'symbol': 'NFLX', 'price': 650.0, 'days_to_earnings': 5, 'avg_move_pct': 8},
            {'symbol': 'TSLA', 'price': 175.0, 'days_to_earnings': 3, 'avg_move_pct': 6},
        ]

    def _get_expiration(self, days: int) -> str:
        """Get expiration date string (Friday of target week)."""
        target = self.timestamp + timedelta(days=days)
        # Find next Friday
        while target.weekday() != 4:  # Friday = 4
            target += timedelta(days=1)
        return target.strftime('%Y-%m-%d')

    def _estimate_call_premium(self, stock_price: float, strike: float,
                                  days: int, iv: float) -> float:
        """Estimate call premium (simplified Black-Scholes approximation)."""
        # Simplified estimation
        distance = abs(stock_price - strike) / stock_price
        time_value = iv * stock_price * (days / 365) ** 0.5
        intrinsic = max(0, stock_price - strike)
        return intrinsic + time_value * (1 - distance)

    def _estimate_put_premium(self, stock_price: float, strike: float,
                               days: int, iv: float) -> float:
        """Estimate put premium (simplified)."""
        distance = abs(stock_price - strike) / stock_price
        time_value = iv * stock_price * (days / 365) ** 0.5
        intrinsic = max(0, strike - stock_price)
        return intrinsic + time_value * (1 - distance)


def load_portfolio() -> dict:
    """Load portfolio from state file or return default."""
    portfolio_file = Path('/home/sh0ter/.openclaw/workspace/daytrader/state/portfolio.json')
    if portfolio_file.exists():
        with open(portfolio_file) as f:
            data = json.load(f)
            # Ensure required fields exist
            if 'total_value' not in data:
                data['total_value'] = data.get('cash', 100000.00)
            if 'cash' not in data:
                data['cash'] = 100000.00
            if 'long_positions' not in data:
                data['long_positions'] = []
            if 'options_positions' not in data:
                data['options_positions'] = []
            return data
    return {}


def load_market_conditions() -> dict:
    """Load market conditions from state or return default."""
    conditions_file = Path('/home/sh0ter/.openclaw/workspace/daytrader/state/market_conditions.json')
    if conditions_file.exists():
        with open(conditions_file) as f:
            return json.load(f)
    return {}


def main():
    """Main entry point."""
    print("=" * 60)
    print("OPTIONS SIGNAL GENERATOR")
    print(f"Generated at: {get_est_now().strftime('%Y-%m-%d %H:%M:%S %Z')}")
    print(f"Market session: {get_market_session()}")
    print("=" * 60)

    # Load data
    portfolio = load_portfolio()
    market_conditions = load_market_conditions()

    # Generate signals
    generator = OptionsSignalGenerator(portfolio, market_conditions)
    signals = generator.generate_all_signals()

    # Output
    print("\n" + "=" * 60)
    print("SUMMARY")
    print("=" * 60)
    print(f"Total signals: {signals['summary']['total_signals']}")
    for strategy, count in signals['summary']['by_strategy'].items():
        print(f"  {strategy}: {count}")

    # Detailed output
    for strategy_name, strategy_signals in signals['strategies'].items():
        if strategy_signals:
            print(f"\n{'=' * 60}")
            print(f"{strategy_name.upper().replace('_', ' ')}")
            print("=" * 60)
            for signal in strategy_signals:
                print(f"\n  {signal['symbol']} - {signal['action']}")
                for key, value in signal.items():
                    if key not in ['symbol', 'action']:
                        print(f"    {key}: {value}")

    # Save to file
    output_file = Path('/home/sh0ter/.openclaw/workspace/daytrader/state/options_signals.json')
    output_file.parent.mkdir(parents=True, exist_ok=True)
    with open(output_file, 'w') as f:
        json.dump(signals, f, indent=2)

    print(f"\n{'=' * 60}")
    print(f"Signals saved to: {output_file}")
    print("=" * 60)

    return signals


if __name__ == '__main__':
    signals = main()
