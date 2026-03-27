#!/usr/bin/env python3
"""
Advanced Options Strategies for Daytrader

Features:
- Straddle/Strangle strategies (earnings plays)
- IV Rank / IV Percentile scanner
- Greeks calculator (delta, gamma, theta, vega, rho)
- Options risk manager with position sizing
"""

import json
import math
import sys
from datetime import datetime, timedelta
from pathlib import Path
from typing import Dict, List, Optional, Tuple
from dataclasses import dataclass, asdict

# Add parent directory to path for imports
sys.path.insert(0, str(Path(__file__).parent))

from utils.timezone import get_est_now, get_market_session


@dataclass
class Greeks:
    """Option Greeks calculation result."""
    delta: float
    gamma: float
    theta: float
    vega: float
    rho: float

    def to_dict(self) -> dict:
        return {
            'delta': round(self.delta, 4),
            'gamma': round(self.gamma, 6),
            'theta': round(self.theta, 4),
            'vega': round(self.vega, 4),
            'rho': round(self.rho, 4)
        }


@dataclass
class StraddleStrangle:
    """Straddle or strangle strategy parameters."""
    symbol: str
    strategy_type: str  # 'straddle' or 'strangle'
    call_strike: float
    put_strike: float
    expiration: str
    days_to_expiry: int
    call_premium: float
    put_premium: float
    total_premium: float
    implied_vol: float
    greeks: Greeks
    max_loss: float  # Total premium paid
    breakeven_upper: float
    breakeven_lower: float
    expected_move_pct: float
    iv_rank: float
    rationale: str


@dataclass
class IVScanResult:
    """IV Rank/Percentile scan result."""
    symbol: str
    current_iv: float
    iv_rank: float  # 0-100 scale
    iv_percentile: float  # 0-100 scale
    iv_52w_high: float
    iv_52w_low: float
    iv_20d_avg: float
    iv_50d_avg: float
    iv_100d_avg: float
    price: float
    earnings_date: Optional[str]
    recommendation: str  # 'sell_premium', 'buy_premium', 'neutral'

    def to_dict(self) -> dict:
        return {
            'symbol': self.symbol,
            'current_iv': round(self.current_iv, 2),
            'iv_rank': round(self.iv_rank, 1),
            'iv_percentile': round(self.iv_percentile, 1),
            'iv_52w_high': round(self.iv_52w_high, 2),
            'iv_52w_low': round(self.iv_52w_low, 2),
            'iv_20d_avg': round(self.iv_20d_avg, 2),
            'iv_50d_avg': round(self.iv_50d_avg, 2),
            'iv_100d_avg': round(self.iv_100d_avg, 2),
            'price': round(self.price, 2),
            'earnings_date': self.earnings_date,
            'recommendation': self.recommendation
        }


class GreeksCalculator:
    """Calculate option Greeks using Black-Scholes model."""

    @staticmethod
    def calculate_all(
        underlying_price: float,
        strike_price: float,
        days_to_expiry: int,
        implied_vol: float,
        risk_free_rate: float = 0.045,
        is_call: bool = True
    ) -> Greeks:
        """
        Calculate all Greeks for an option.

        Args:
            underlying_price: Current stock price
            strike_price: Option strike price
            days_to_expiry: Days until expiration
            implied_vol: Implied volatility (as decimal, e.g., 0.30 for 30%)
            risk_free_rate: Risk-free rate (default 4.5%)
            is_call: True for call, False for put

        Returns:
            Greeks object with all calculated values
        """
        T = days_to_expiry / 365.0
        S = underlying_price
        K = strike_price
        r = risk_free_rate
        sigma = implied_vol

        # Avoid division by zero
        if T <= 0 or sigma <= 0:
            return Greeks(0.0, 0.0, 0.0, 0.0, 0.0)

        # Calculate d1 and d2
        d1 = (math.log(S / K) + (r + 0.5 * sigma ** 2) * T) / (sigma * math.sqrt(T))
        d2 = d1 - sigma * math.sqrt(T)

        # Standard normal PDF and CDF
        nd1 = GreeksCalculator._normal_pdf(d1)
        Nd1 = GreeksCalculator._normal_cdf(d1)
        Nd2 = GreeksCalculator._normal_cdf(d2)
        N_neg_d1 = GreeksCalculator._normal_cdf(-d1)
        N_neg_d2 = GreeksCalculator._normal_cdf(-d2)

        # Delta
        if is_call:
            delta = Nd1
        else:
            delta = -N_neg_d1

        # Gamma (same for calls and puts)
        gamma = nd1 / (S * sigma * math.sqrt(T))

        # Theta (per day)
        if is_call:
            theta = (-(S * sigma * nd1) / (2 * math.sqrt(T))
                     - r * K * math.exp(-r * T) * Nd2) / 365
        else:
            theta = (-(S * sigma * nd1) / (2 * math.sqrt(T))
                     + r * K * math.exp(-r * T) * N_neg_d2) / 365

        # Vega (per 1% change in IV)
        vega = S * math.sqrt(T) * nd1 / 100

        # Rho (per 1% change in rates)
        if is_call:
            rho = K * T * math.exp(-r * T) * Nd2 / 100
        else:
            rho = -K * T * math.exp(-r * T) * N_neg_d2 / 100

        return Greeks(
            delta=float(delta),
            gamma=float(gamma),
            theta=float(theta),
            vega=float(vega),
            rho=float(rho)
        )

    @staticmethod
    def _normal_pdf(x: float) -> float:
        """Standard normal probability density function."""
        return math.exp(-x**2 / 2) / math.sqrt(2 * math.pi)

    @staticmethod
    def _normal_cdf(x: float) -> float:
        """Standard normal cumulative distribution function (approximation)."""
        # Abramowitz and Stegun approximation
        a1 = 0.254829592
        a2 = -0.284496736
        a3 = 1.421413741
        a4 = -1.453152027
        a5 = 1.061405429
        p = 0.3275911

        sign = 1 if x >= 0 else -1
        x = abs(x) / math.sqrt(2.0)

        t = 1.0 / (1.0 + p * x)
        y = 1.0 - (((((a5 * t + a4) * t) + a3) * t + a2) * t + a1) * t * math.exp(-x * x)

        return 0.5 * (1.0 + sign * y)


class IVRankScanner:
    """Scan for options with high or low IV Rank/Percentile."""

    def __init__(self, iv_history: Optional[Dict] = None):
        """
        Initialize with IV history data.

        Args:
            iv_history: Dict of symbol -> list of daily IV values (last 252 days)
        """
        self.iv_history = iv_history or {}

    def calculate_iv_rank(self, symbol: str, current_iv: float) -> float:
        """
        Calculate IV Rank: where current IV falls in 52-week range.

        IV Rank = (Current IV - 52w Low) / (52w High - 52w Low) * 100
        """
        if symbol not in self.iv_history or len(self.iv_history[symbol]) < 50:
            return 50.0  # Default to middle

        history = self.iv_history[symbol][-252:]  # Last 252 days
        iv_low = min(history)
        iv_high = max(history)

        if iv_high == iv_low:
            return 50.0

        iv_rank = ((current_iv - iv_low) / (iv_high - iv_low)) * 100
        return max(0, min(100, iv_rank))  # Clamp to 0-100

    def calculate_iv_percentile(self, symbol: str, current_iv: float) -> float:
        """
        Calculate IV Percentile: percentage of days IV was below current.
        """
        if symbol not in self.iv_history or len(self.iv_history[symbol]) < 50:
            return 50.0

        history = self.iv_history[symbol][-252:]
        days_below = sum(1 for iv in history if iv < current_iv)

        return (days_below / len(history)) * 100

    def scan_universe(self, universe: List[dict]) -> List[IVScanResult]:
        """
        Scan a universe of stocks for IV opportunities.

        Args:
            universe: List of dicts with 'symbol', 'price', 'current_iv', 'earnings_date'

        Returns:
            List of IVScanResult with recommendations
        """
        results = []

        for stock in universe:
            symbol = stock['symbol']
            current_iv = stock.get('current_iv', 0.30)

            # Calculate metrics
            iv_rank = self.calculate_iv_rank(symbol, current_iv)
            iv_percentile = self.calculate_iv_percentile(symbol, current_iv)

            # Get historical stats
            history = self.iv_history.get(symbol, [])
            if len(history) >= 252:
                iv_52w_high = max(history[-252:])
                iv_52w_low = min(history[-252:])
            else:
                iv_52w_high = current_iv * 1.5
                iv_52w_low = current_iv * 0.5

            iv_20d_avg = sum(history[-20:]) / len(history[-20:]) if len(history) >= 20 else current_iv
            iv_50d_avg = sum(history[-50:]) / len(history[-50:]) if len(history) >= 50 else current_iv
            iv_100d_avg = sum(history[-100:]) / len(history[-100:]) if len(history) >= 100 else current_iv

            # Recommendation
            if iv_rank > 70:
                recommendation = 'sell_premium'  # High IV = good for selling
            elif iv_rank < 30:
                recommendation = 'buy_premium'  # Low IV = good for buying
            else:
                recommendation = 'neutral'

            results.append(IVScanResult(
                symbol=symbol,
                current_iv=current_iv,
                iv_rank=iv_rank,
                iv_percentile=iv_percentile,
                iv_52w_high=iv_52w_high,
                iv_52w_low=iv_52w_low,
                iv_20d_avg=iv_20d_avg,
                iv_50d_avg=iv_50d_avg,
                iv_100d_avg=iv_100d_avg,
                price=stock.get('price', 0),
                earnings_date=stock.get('earnings_date'),
                recommendation=recommendation
            ))

        # Sort by IV rank descending
        results.sort(key=lambda x: x.iv_rank, reverse=True)
        return results

    def get_high_iv_candidates(self, results: List[IVScanResult],
                                min_iv_rank: float = 60) -> List[IVScanResult]:
        """Get stocks with high IV rank (good for selling premium)."""
        return [r for r in results if r.iv_rank >= min_iv_rank and r.recommendation == 'sell_premium']

    def get_low_iv_candidates(self, results: List[IVScanResult],
                               max_iv_rank: float = 40) -> List[IVScanResult]:
        """Get stocks with low IV rank (good for buying premium)."""
        return [r for r in results if r.iv_rank <= max_iv_rank and r.recommendation == 'buy_premium']


class StraddleStrangleStrategist:
    """Generate straddle and strangle strategies for volatility plays."""

    def __init__(self, greeks_calculator: GreeksCalculator = None):
        self.greeks = greeks_calculator or GreeksCalculator()

    def build_straddle(self, symbol: str, price: float, implied_vol: float,
                       days_to_expiry: int = 14, earnings_date: Optional[str] = None,
                       expected_move_pct: Optional[float] = None) -> Optional[StraddleStrangle]:
        """
        Build an ATM straddle strategy.

        A straddle = buy ATM call + buy ATM put (same strike)
        Profit if move > total premium paid
        """
        # ATM strike
        atm_strike = round(price / 5) * 5

        # Estimate premiums (inflated for earnings if applicable)
        vol_mult = 1.5 if earnings_date else 1.0
        adjusted_iv = implied_vol * vol_mult

        T = days_to_expiry / 365
        time_value = adjusted_iv * price * (T ** 0.5)

        call_premium = time_value * 0.5
        put_premium = time_value * 0.5
        total_premium = call_premium + put_premium

        # Calculate Greeks for the position
        call_greeks = self.greeks.calculate_all(price, atm_strike, days_to_expiry, adjusted_iv, is_call=True)
        put_greeks = self.greeks.calculate_all(price, atm_strike, days_to_expiry, adjusted_iv, is_call=False)

        # Combined Greeks
        position_greeks = Greeks(
            delta=call_greeks.delta + put_greeks.delta,  # Should be ~0
            gamma=call_greeks.gamma + put_greeks.gamma,
            theta=call_greeks.theta + put_greeks.theta,
            vega=call_greeks.vega + put_greeks.vega,
            rho=call_greeks.rho + put_greeks.rho
        )

        # Breakevens
        breakeven_upper = atm_strike + total_premium
        breakeven_lower = atm_strike - total_premium

        # Expected move
        if expected_move_pct is None:
            expected_move_pct = adjusted_iv * math.sqrt(T) * 100

        # Calculate max loss and profit potential
        max_loss = total_premium * 100  # Per contract

        # Rationale
        if earnings_date:
            rationale = f"Earnings straddle on {earnings_date}. Expected move {expected_move_pct:.1f}% vs breakeven {((breakeven_upper/price-1)*100):.1f}%"
        else:
            rationale = f"Volatility play. Expected move {expected_move_pct:.1f}% vs breakeven {((breakeven_upper/price-1)*100):.1f}%"

        return StraddleStrangle(
            symbol=symbol,
            strategy_type='straddle',
            call_strike=atm_strike,
            put_strike=atm_strike,
            expiration=(datetime.now() + timedelta(days=days_to_expiry)).strftime('%Y-%m-%d'),
            days_to_expiry=days_to_expiry,
            call_premium=round(call_premium, 2),
            put_premium=round(put_premium, 2),
            total_premium=round(total_premium, 2),
            implied_vol=adjusted_iv,
            greeks=position_greeks,
            max_loss=round(max_loss, 2),
            breakeven_upper=round(breakeven_upper, 2),
            breakeven_lower=round(breakeven_lower, 2),
            expected_move_pct=round(expected_move_pct, 2),
            iv_rank=0.0,  # To be filled by scanner
            rationale=rationale
        )

    def build_strangle(self, symbol: str, price: float, implied_vol: float,
                       days_to_expiry: int = 14, otm_distance: float = 0.05,
                       earnings_date: Optional[str] = None) -> Optional[StraddleStrangle]:
        """
        Build an OTM strangle strategy.

        A strangle = buy OTM call + buy OTM put (different strikes)
        Cheaper than straddle but requires larger move
        """
        # OTM strikes
        call_strike = round(price * (1 + otm_distance) / 5) * 5
        put_strike = round(price * (1 - otm_distance) / 5) * 5

        # Estimate premiums
        vol_mult = 1.5 if earnings_date else 1.0
        adjusted_iv = implied_vol * vol_mult

        T = days_to_expiry / 365

        # Call premium (cheaper due to OTM)
        call_distance = abs(price - call_strike) / price
        call_premium = adjusted_iv * price * (T ** 0.5) * (1 - call_distance)

        # Put premium
        put_distance = abs(price - put_strike) / price
        put_premium = adjusted_iv * price * (T ** 0.5) * (1 - put_distance)

        total_premium = call_premium + put_premium

        # Calculate Greeks
        call_greeks = self.greeks.calculate_all(price, call_strike, days_to_expiry, adjusted_iv, is_call=True)
        put_greeks = self.greeks.calculate_all(price, put_strike, days_to_expiry, adjusted_iv, is_call=False)

        position_greeks = Greeks(
            delta=call_greeks.delta + put_greeks.delta,  # Near 0
            gamma=call_greeks.gamma + put_greeks.gamma,
            theta=call_greeks.theta + put_greeks.theta,
            vega=call_greeks.vega + put_greeks.vega,
            rho=call_greeks.rho + put_greeks.rho
        )

        breakeven_upper = call_strike + total_premium
        breakeven_lower = put_strike - total_premium

        expected_move_pct = adjusted_iv * math.sqrt(T) * 100
        max_loss = total_premium * 100

        if earnings_date:
            rationale = f"Earnings strangle on {earnings_date}. Cheaper than straddle, needs {otm_distance*100:.0f}%+ move"
        else:
            rationale = f"Volatility strangle. Needs {otm_distance*100:.0f}%+ move to profit"

        return StraddleStrangle(
            symbol=symbol,
            strategy_type='strangle',
            call_strike=call_strike,
            put_strike=put_strike,
            expiration=(datetime.now() + timedelta(days=days_to_expiry)).strftime('%Y-%m-%d'),
            days_to_expiry=days_to_expiry,
            call_premium=round(call_premium, 2),
            put_premium=round(put_premium, 2),
            total_premium=round(total_premium, 2),
            implied_vol=adjusted_iv,
            greeks=position_greeks,
            max_loss=round(max_loss, 2),
            breakeven_upper=round(breakeven_upper, 2),
            breakeven_lower=round(breakeven_lower, 2),
            expected_move_pct=round(expected_move_pct, 2),
            iv_rank=0.0,
            rationale=rationale
        )


class OptionsRiskManager:
    """Risk management for options positions."""

    def __init__(self, portfolio_value: float = 100000.0):
        self.portfolio_value = portfolio_value

    def calculate_position_size(self, max_loss: float,
                                 max_portfolio_risk: float = 0.02) -> int:
        """
        Calculate number of contracts based on max loss and portfolio risk.

        Args:
            max_loss: Maximum loss per contract
            max_portfolio_risk: Max percentage of portfolio to risk (default 2%)

        Returns:
            Number of contracts to trade
        """
        max_risk_amount = self.portfolio_value * max_portfolio_risk

        if max_loss <= 0:
            return 0

        contracts = int(max_risk_amount / max_loss)
        return max(1, min(contracts, 10))  # Max 10 contracts

    def check_margin_requirements(self, strategy: str, strikes: List[float],
                                   contracts: int) -> Dict:
        """
        Check margin requirements for different strategies.

        Returns:
            Dict with margin info
        """
        if strategy == 'cash_secured_put':
            # Cash secured put: need strike * 100 per contract
            requirement = strikes[0] * 100 * contracts
            return {
                'margin_required': requirement,
                'margin_type': 'cash_secured',
                'cash_needed': requirement
            }
        elif strategy == 'naked_call':
            # Much higher margin for naked calls
            requirement = strikes[0] * 100 * contracts * 0.20  # 20% of notional
            return {
                'margin_required': requirement,
                'margin_type': 'maintenance',
                'cash_needed': requirement
            }
        elif strategy in ['straddle', 'strangle']:
            # Long options = full premium paid (no margin)
            return {
                'margin_required': 0,
                'margin_type': 'long_options',
                'cash_needed': 0  # Premium already paid
            }
        else:
            return {
                'margin_required': 0,
                'margin_type': 'unknown',
                'cash_needed': 0
            }

    def calculate_portfolio_greeks(self, positions: List[dict]) -> Greeks:
        """
        Calculate aggregate Greeks for entire options portfolio.

        Args:
            positions: List of position dicts with 'greeks' and 'contracts'

        Returns:
            Aggregate Greeks
        """
        total_delta = 0
        total_gamma = 0
        total_theta = 0
        total_vega = 0
        total_rho = 0

        for pos in positions:
            greeks = pos.get('greeks', {})
            contracts = pos.get('contracts', 1)
            multiplier = pos.get('multiplier', 100)

            direction = -1 if pos.get('action') in ['SELL', 'WRITE'] else 1

            total_delta += greeks.get('delta', 0) * contracts * multiplier * direction
            total_gamma += greeks.get('gamma', 0) * contracts * multiplier * direction
            total_theta += greeks.get('theta', 0) * contracts * multiplier * direction
            total_vega += greeks.get('vega', 0) * contracts * multiplier * direction
            total_rho += greeks.get('rho', 0) * contracts * multiplier * direction

        return Greeks(
            delta=round(total_delta, 2),
            gamma=round(total_gamma, 4),
            theta=round(total_theta, 2),
            vega=round(total_vega, 2),
            rho=round(total_rho, 2)
        )

    def risk_report(self, positions: List[dict]) -> Dict:
        """Generate a comprehensive risk report."""
        portfolio_greeks = self.calculate_portfolio_greeks(positions)

        # Calculate total exposure
        total_premium_paid = sum(
            p.get('premium', 0) * p.get('contracts', 1) * 100
            for p in positions
            if p.get('action') == 'BUY'
        )

        total_premium_received = sum(
            p.get('premium', 0) * p.get('contracts', 1) * 100
            for p in positions
            if p.get('action') in ['SELL', 'WRITE']
        )

        # Max loss scenarios
        max_loss_scenarios = []
        for p in positions:
            if p.get('action') == 'BUY':
                max_loss_scenarios.append({
                    'symbol': p.get('symbol'),
                    'scenario': 'option_expires_worthless',
                    'max_loss': p.get('premium', 0) * p.get('contracts', 1) * 100
                })

        return {
            'portfolio_greeks': portfolio_greeks.to_dict(),
            'total_premium_paid': round(total_premium_paid, 2),
            'total_premium_received': round(total_premium_received, 2),
            'net_premium': round(total_premium_received - total_premium_paid, 2),
            'total_positions': len(positions),
            'max_loss_scenarios': max_loss_scenarios,
            'theta_exposure': 'high_decay' if portfolio_greeks.theta < -50 else 'moderate' if portfolio_greeks.theta < -20 else 'low',
            'delta_exposure': f"{portfolio_greeks.delta:.0f} deltas (~{portfolio_greeks.delta/100:.0f}% portfolio equivalent)"
        }


def main():
    """Demo/test the advanced options features."""
    print("=" * 70)
    print("ADVANCED OPTIONS STRATEGIES - DEMO")
    print(f"Time: {get_est_now().strftime('%Y-%m-%d %H:%M:%S %Z')}")
    print("=" * 70)

    # 1. Greeks Calculator Demo
    print("\n" + "-" * 70)
    print("1. GREEKS CALCULATOR")
    print("-" * 70)

    calc = GreeksCalculator()

    # Example: AAPL $175 ATM Call, 30 DTE, 30% IV
    greeks = calc.calculate_all(
        underlying_price=175.0,
        strike_price=175.0,
        days_to_expiry=30,
        implied_vol=0.30,
        risk_free_rate=0.045,
        is_call=True
    )

    print(f"\nAAPL $175 Call (30 DTE, 30% IV):")
    print(f"  Delta: {greeks.delta:.4f} (price moves ${greeks.delta:.2f} per $1 move)")
    print(f"  Gamma: {greeks.gamma:.6f}")
    print(f"  Theta: {greeks.theta:.4f} (loses ${abs(greeks.theta):.2f}/day to time decay)")
    print(f"  Vega: {greeks.vega:.4f} (gains ${greeks.vega:.2f} per 1% IV increase)")
    print(f"  Rho: {greeks.rho:.4f}")

    # 2. IV Rank Scanner Demo
    print("\n" + "-" * 70)
    print("2. IV RANK SCANNER")
    print("-" * 70)

    # Mock IV history
    iv_history = {
        'NFLX': [0.45, 0.48, 0.52, 0.55, 0.60, 0.58, 0.65, 0.70, 0.68, 0.75] * 25,  # High IV
        'AAPL': [0.20, 0.22, 0.21, 0.23, 0.24, 0.22, 0.25, 0.26, 0.24, 0.28] * 25,  # Moderate IV
        'TLT': [0.10, 0.11, 0.10, 0.12, 0.11, 0.10, 0.09, 0.11, 0.10, 0.12] * 25,  # Low IV
    }

    scanner = IVRankScanner(iv_history)

    universe = [
        {'symbol': 'NFLX', 'price': 650.0, 'current_iv': 0.72, 'earnings_date': '2025-04-15'},
        {'symbol': 'AAPL', 'price': 175.0, 'current_iv': 0.30, 'earnings_date': None},
        {'symbol': 'TLT', 'price': 95.0, 'current_iv': 0.08, 'earnings_date': None},
    ]

    results = scanner.scan_universe(universe)

    print("\nIV Scan Results:")
    for r in results:
        print(f"\n  {r.symbol} @ ${r.price:.2f}")
        print(f"    Current IV: {r.current_iv:.1%}")
        print(f"    IV Rank: {r.iv_rank:.1f} ({r.recommendation})")
        print(f"    52W Range: {r.iv_52w_low:.1%} - {r.iv_52w_high:.1%}")

    # 3. Straddle/Strangle Demo
    print("\n" + "-" * 70)
    print("3. STRADDLE/STRANGLE STRATEGIES")
    print("-" * 70)

    strategist = StraddleStrangleStrategist()

    # Earnings straddle
    straddle = strategist.build_straddle(
        symbol='NFLX',
        price=650.0,
        implied_vol=0.50,
        days_to_expiry=7,
        earnings_date='2025-04-15',
        expected_move_pct=8.0
    )

    print(f"\nNFLX Earnings Straddle (7 DTE):")
    print(f"  Strikes: Call ${straddle.call_strike}, Put ${straddle.put_strike}")
    print(f"  Total Premium: ${straddle.total_premium:.2f} (max loss: ${straddle.max_loss:.2f})")
    print(f"  Breakevens: ${straddle.breakeven_lower:.2f} / ${straddle.breakeven_upper:.2f}")
    print(f"  Expected Move: {straddle.expected_move_pct:.1f}%")
    print(f"  Greeks - Delta: {straddle.greeks.delta:.3f}, Theta: {straddle.greeks.theta:.3f}, Vega: {straddle.greeks.vega:.3f}")
    print(f"  Rationale: {straddle.rationale}")

    # Strangle
    strangle = strategist.build_strangle(
        symbol='TSLA',
        price=175.0,
        implied_vol=0.45,
        days_to_expiry=14,
        otm_distance=0.05,
        earnings_date=None
    )

    print(f"\nTSLA Volatility Strangle (14 DTE, 5% OTM):")
    print(f"  Strikes: Call ${strangle.call_strike}, Put ${strangle.put_strike}")
    print(f"  Total Premium: ${strangle.total_premium:.2f} (cheaper than straddle)")
    print(f"  Breakevens: ${strangle.breakeven_lower:.2f} / ${strangle.breakeven_upper:.2f}")
    print(f"  Rationale: {strangle.rationale}")

    # 4. Risk Manager Demo
    print("\n" + "-" * 70)
    print("4. OPTIONS RISK MANAGER")
    print("-" * 70)

    risk_mgr = OptionsRiskManager(portfolio_value=100000.0)

    # Position sizing example
    contracts = risk_mgr.calculate_position_size(max_loss=500.0, max_portfolio_risk=0.02)
    print(f"\nPosition Sizing (2% risk, $500 max loss/contract):")
    print(f"  Recommended contracts: {contracts}")

    # Portfolio Greeks
    mock_positions = [
        {'symbol': 'AAPL', 'action': 'BUY', 'contracts': 2, 'greeks': {'delta': 0.50, 'gamma': 0.05, 'theta': -0.10, 'vega': 0.15, 'rho': 0.02}},
        {'symbol': 'SPY', 'action': 'BUY', 'contracts': 1, 'greeks': {'delta': -0.30, 'gamma': 0.03, 'theta': -0.08, 'vega': 0.12, 'rho': -0.01}},
        {'symbol': 'TLT', 'action': 'SELL', 'contracts': 1, 'greeks': {'delta': 0.20, 'gamma': 0.02, 'theta': 0.15, 'vega': -0.10, 'rho': 0.05}},
    ]

    risk_report = risk_mgr.risk_report(mock_positions)

    print(f"\nPortfolio Risk Report:")
    print(f"  Total Positions: {risk_report['total_positions']}")
    print(f"  Portfolio Greeks: {risk_report['portfolio_greeks']}")
    print(f"  Net Premium: ${risk_report['net_premium']:.2f}")
    print(f"  Theta Exposure: {risk_report['theta_exposure']}")
    print(f"  {risk_report['delta_exposure']}")

    print("\n" + "=" * 70)
    print("Demo complete. All systems operational.")
    print("=" * 70)


if __name__ == '__main__':
    main()
