#!/usr/bin/env python3
"""
Options Scanner for DayTrader
Reads stock signals from quant and finds actual option contracts to trade.
Runs pre-market (9:15 AM) and every 15 min during market hours.

Writes actionable option contracts to state/option_signals.json
which signal_executor.py will pick up and execute.
"""

import os
import sys
import json
import logging
from datetime import datetime, timezone, date, timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))
from dotenv import load_dotenv
load_dotenv('/home/sh0ter/.openclaw/workspace/daytrader/.env')

try:
    from alpaca.trading.client import TradingClient
    from alpaca.trading.requests import GetOptionContractsRequest
    from alpaca.trading.enums import (
        ContractType, ExerciseStyle
    )
except ImportError:
    print("ERROR: alpaca-py not installed or options not available. Run: pip install alpaca-py")
    sys.exit(1)

# Paths
STATE_DIR = Path('/home/sh0ter/.openclaw/workspace/daytrader/state')
LOG_FILE = Path('/home/sh0ter/.openclaw/workspace/daytrader/logs/options_scanner.log')
LOG_FILE.parent.mkdir(parents=True, exist_ok=True)

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s %(levelname)s %(message)s',
    handlers=[
        logging.FileHandler(LOG_FILE),
        logging.StreamHandler(sys.stdout)
    ]
)
log = logging.getLogger(__name__)

# Config
MAX_OPTION_SPEND_PCT = 0.05    # Max 5% equity per option contract
MIN_OPTION_SPEND = 10.0        # Alpaca minimum
MAX_DTE = 7                    # Prefer 0–7 days to expiry (weeklies)
OTM_PCT = 0.05                # Aim 5% OTM for calls/puts
MIN_CONFIDENCE = 65            # Only scan for signals >= 65% confidence


def get_client():
    return TradingClient(
        os.environ.get('ALPACA_API_KEY'),
        os.environ.get('ALPACA_SECRET_KEY'),
        paper=True
    )


def get_account_equity(client) -> float:
    try:
        acct = client.get_account()
        return float(acct.equity)
    except Exception as e:
        log.error(f"Failed to get account equity: {e}")
        return 100.0


def get_stock_signals() -> list:
    """Load stock signals from quant_signals.json and stock_signals.json."""
    signals = []

    # Read from quant_signals.json (merged file)
    quant_path = STATE_DIR / 'quant_signals.json'
    if quant_path.exists():
        try:
            data = json.loads(quant_path.read_text())
            # Handle both flat list and nested dict structures
            sigs = data.get('signals', [])
            if isinstance(sigs, dict):
                for cat in sigs.values():
                    if isinstance(cat, list):
                        signals.extend(cat)
            elif isinstance(sigs, list):
                signals.extend(sigs)
            # Also check stock_signals key
            stock_sigs = data.get('stock_signals', [])
            if isinstance(stock_sigs, list):
                signals.extend(stock_sigs)
        except Exception as e:
            log.error(f"Error reading quant_signals.json: {e}")

    # Also read from stock_signals.json directly
    stock_path = STATE_DIR / 'stock_signals.json'
    if stock_path.exists():
        try:
            data = json.loads(stock_path.read_text())
            if isinstance(data, list):
                signals.extend(data)
            elif isinstance(data, dict):
                sigs = data.get('signals', [])
                if isinstance(sigs, list):
                    signals.extend(sigs)
        except Exception as e:
            log.error(f"Error reading stock_signals.json: {e}")

    # Filter: stock signals only (not crypto), actionable, and high enough confidence
    stock_signals = []
    for s in signals:
        if not isinstance(s, dict):
            continue
        ticker = s.get('instrument', s.get('symbol', ''))
        if not ticker or ticker.upper().endswith('USD'):
            continue  # Skip crypto
        direction = s.get('direction', s.get('signal_type', ''))
        confidence = s.get('confidence', 0)
        if confidence >= MIN_CONFIDENCE and direction.upper() in ['LONG', 'BUY', 'CALL', 'PUT', 'BULLISH', 'BEARISH']:
            stock_signals.append(s)

    log.info(f"Found {len(stock_signals)} qualifying stock signals for options scan")
    return stock_signals


def find_option_contract(client, ticker: str, direction: str, current_price: float) -> dict | None:
    """Find the best option contract for a given stock signal."""
    try:
        contract_type = ContractType.CALL if 'LONG' in direction.upper() or direction.upper() in ['BUY', 'CALL', 'BULLISH'] else ContractType.PUT

        # Target strike: slightly OTM
        if contract_type == ContractType.CALL:
            target_strike = current_price * (1 + OTM_PCT)
        else:
            target_strike = current_price * (1 - OTM_PCT)

        # Expiry window: tomorrow to MAX_DTE+1 to avoid 0DTE restrictions
        today = date.today()
        tomorrow = today + timedelta(days=1)
        expiry_max = tomorrow + timedelta(days=MAX_DTE)

        log.info(f"Scanning {contract_type.value} options for {ticker} @ strike ~${target_strike:.2f}, exp by {expiry_max}")

        request = GetOptionContractsRequest(
            underlying_symbols=[ticker],
            expiration_date_gte=tomorrow.isoformat(),
            expiration_date_lte=expiry_max.isoformat(),
            type=contract_type,
            style=ExerciseStyle.AMERICAN,
        )

        contracts = client.get_option_contracts(request)
        if not contracts or not contracts.option_contracts:
            log.info(f"No contracts found for {ticker}")
            return None

        # Find contract closest to target strike
        best = None
        best_dist = float('inf')
        for c in contracts.option_contracts:
            try:
                strike = float(c.strike_price)
                dist = abs(strike - target_strike)
                if dist < best_dist:
                    best_dist = dist
                    best = c
            except Exception:
                continue

        if not best:
            return None

        log.info(f"Selected: {best.symbol} strike=${best.strike_price} exp={best.expiration_date}")
        return {
            'symbol': best.symbol,
            'underlying': ticker,
            'type': contract_type.value,
            'strike': float(best.strike_price),
            'expiration': str(best.expiration_date),
            'underlying_price': current_price,
        }

    except Exception as e:
        log.error(f"Error finding contract for {ticker}: {e}")
        return None


def scan_options(client, equity: float) -> list:
    """Main scan: find all option contracts for qualifying stock signals."""
    signals = get_stock_signals()
    option_signals = []
    position_budget = equity * MAX_OPTION_SPEND_PCT

    if position_budget < MIN_OPTION_SPEND:
        log.info(f"Option budget ${position_budget:.2f} below minimum ${MIN_OPTION_SPEND} — skipping")
        return []

    seen_tickers = set()
    for sig in signals:
        ticker = sig.get('instrument', sig.get('symbol', '')).upper()
        if ticker in seen_tickers:
            continue
        seen_tickers.add(ticker)

        direction = sig.get('direction', 'LONG')
        confidence = sig.get('confidence', 65)
        current_price = float(sig.get('current_price', sig.get('entry_price', 0)) or 0)

        if not current_price:
            log.info(f"No price data for {ticker}, skipping options scan")
            continue

        contract = find_option_contract(client, ticker, direction, current_price)
        if contract:
            option_signals.append({
                'signal_id': f"OPT-{ticker}-{datetime.now().strftime('%Y%m%d%H%M%S')}",
                'instrument': contract['symbol'],
                'underlying': ticker,
                'direction': 'BUY',
                'option_type': contract['type'],
                'strike': contract['strike'],
                'expiration': contract['expiration'],
                'confidence': confidence,
                'status': 'NEW',
                'position_size_usd': position_budget,
                'underlying_price': current_price,
                'rationale': f"Options {contract['type']} on {ticker} based on {direction} signal ({confidence}% confidence)",
                'generated_at': datetime.now(timezone.utc).isoformat(),
            })
            log.info(f"✅ Option signal: {contract['symbol']} @ ${contract['strike']} exp {contract['expiration']}")

    return option_signals


def main():
    log.info("=== Options Scanner Starting ===")

    try:
        client = get_client()
        equity = get_account_equity(client)
        log.info(f"Account equity: ${equity:.2f}")

        option_signals = scan_options(client, equity)

        # Write to state file
        output = {
            'timestamp': datetime.now(timezone.utc).isoformat(),
            'signals': option_signals,
            'count': len(option_signals),
        }
        out_path = STATE_DIR / 'option_signals.json'
        out_path.write_text(json.dumps(output, indent=2))
        log.info(f"Wrote {len(option_signals)} option signals to {out_path}")

    except Exception as e:
        log.error(f"Options scanner failed: {e}")
        sys.exit(1)

    log.info("=== Options Scanner Done ===")


if __name__ == '__main__':
    main()
