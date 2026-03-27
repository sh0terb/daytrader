#!/usr/bin/env python3
"""
DayTrader Price Watcher - Event-Driven Trigger System
=====================================================
Runs as a persistent background process via pm2.
Polls Alpaca REST API every 30s and writes triggers to state/triggers.json
when actionable events are detected.

This replaces the need for frequent LLM heartbeats by pre-detecting
conditions that actually need agent attention.

Usage:
  python3 scripts/price_watcher.py

Process management:
  pm2 start scripts/price_watcher.py --name daytrader-watcher --interpreter python3
  pm2 restart daytrader-watcher
  pm2 logs daytrader-watcher
"""

import os
import sys
import json
import time
import signal
import logging
import requests
from datetime import datetime, timezone, timedelta
from pathlib import Path
from dotenv import load_dotenv

# ─── Config ─────────────────────────────────────────────────────────────────

load_dotenv('/home/sh0ter/.openclaw/workspace/daytrader/.env')

STATE_DIR    = Path('/home/sh0ter/.openclaw/workspace/daytrader/state')
TRIGGERS_FILE = STATE_DIR / 'triggers.json'
STATE_FILE   = STATE_DIR / 'current_state.json'
LOG_DIR      = Path('/home/sh0ter/.openclaw/workspace/daytrader/logs')
LOG_FILE     = LOG_DIR / 'price_watcher.log'

LOG_DIR.mkdir(parents=True, exist_ok=True)
STATE_DIR.mkdir(parents=True, exist_ok=True)

API_KEY    = os.getenv('ALPACA_API_KEY')
API_SECRET = os.getenv('ALPACA_SECRET_KEY')
BASE_URL   = 'https://paper-api.alpaca.markets/v2'
DATA_URL   = 'https://data.alpaca.markets'

HEADERS = {
    'APCA-API-KEY-ID': API_KEY,
    'APCA-API-SECRET-KEY': API_SECRET,
    'Content-Type': 'application/json'
}

# Poll interval (seconds) — no LLM cost at all
POLL_INTERVAL_MARKET  = 30    # 30s during market hours
POLL_INTERVAL_AFTER   = 120   # 2m overnight (crypto still moves)

# Watchlist — crypto tracked 24/7, stocks only during market hours
CRYPTO_WATCHLIST = [
    'BTC/USD', 'ETH/USD', 'SOL/USD', 'DOT/USD', 'ARB/USD', 'DOGE/USD',
    'XRP/USD', 'ADA/USD', 'AVAX/USD', 'LINK/USD', 'MATIC/USD', 'LTC/USD'
]
STOCK_WATCHLIST = [
    'SPY', 'QQQ',                              # Index ETFs
    'NVDA', 'TSLA', 'AAPL', 'AMD', 'META', 'MSFT', 'AMZN',  # Tech
    'CVX', 'XOM',                              # Energy
    'PLTR',                                    # AI/Defense
    'MSTR', 'COIN', 'MARA',                    # Bitcoin-adjacent
]

# Trigger thresholds
MOMENTUM_15M_ALERT   = 1.0    # % move in 15 min triggers MOMENTUM event
MOMENTUM_1H_ALERT    = 2.0    # % move in 1 hour triggers MOMENTUM event
TP_PROXIMITY_PCT     = 2.0    # % from TP → triggers TP_NEAR event
SL_PROXIMITY_PCT     = 2.0    # % from SL → triggers SL_NEAR event
CIRCUIT_YELLOW_EQ    = 95.0   # equity threshold for YELLOW circuit breaker
CIRCUIT_RED_EQ       = 90.0   # equity threshold for RED

# ─── Logging ─────────────────────────────────────────────────────────────────

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s [%(levelname)s] %(message)s',
    handlers=[
        logging.FileHandler(LOG_FILE),
        logging.StreamHandler(sys.stdout)
    ]
)
log = logging.getLogger('price_watcher')

# ─── API helpers ─────────────────────────────────────────────────────────────

def api_get(url, params=None):
    try:
        r = requests.get(url, headers=HEADERS, params=params, timeout=10)
        r.raise_for_status()
        return r.json()
    except Exception as e:
        log.warning(f'API error {url}: {e}')
        return None


def is_market_open() -> bool:
    """Check Alpaca clock endpoint for live market status."""
    data = api_get(f'{BASE_URL}/clock')
    if data:
        return data.get('is_open', False)
    # Fallback: check UTC time (9:30–16:00 ET = 14:30–21:00 UTC)
    now = datetime.now(timezone.utc)
    return now.weekday() < 5 and timedelta(hours=14, minutes=30) <= timedelta(hours=now.hour, minutes=now.minute) <= timedelta(hours=21)


def get_account():
    return api_get(f'{BASE_URL}/account')


def get_positions():
    data = api_get(f'{BASE_URL}/positions')
    return data if isinstance(data, list) else []


def get_crypto_bars(symbol: str, timeframe: str = '5Min', limit: int = 13) -> list:
    """Fetch OHLCV bars for a crypto symbol."""
    sym = symbol.replace('/', '')
    data = api_get(
        f'{DATA_URL}/v1beta3/crypto/us/bars',
        params={'symbols': symbol, 'timeframe': timeframe, 'limit': limit}
    )
    if data:
        return sorted(data.get('bars', {}).get(symbol, []), key=lambda x: x['t'])
    return []


def get_stock_bars(symbol: str, timeframe: str = '5Min', limit: int = 13) -> list:
    """Fetch OHLCV bars for a stock symbol."""
    data = api_get(
        f'{DATA_URL}/v2/stocks/{symbol}/bars',
        params={'timeframe': timeframe, 'limit': limit, 'feed': 'iex'}
    )
    if data:
        return sorted(data.get('bars', []), key=lambda x: x['t'])
    return []


def calc_momentum(bars: list) -> dict:
    """Calculate 15m and 1h momentum from bar list."""
    if not bars or len(bars) < 3:
        return {'momentum_15m': 0.0, 'momentum_1h': 0.0, 'price': 0.0}
    current = bars[-1]['c']
    price_15m = bars[-3]['c']
    price_1h  = bars[0]['c']
    return {
        'price': round(current, 6),
        'momentum_15m': round(((current - price_15m) / price_15m) * 100, 3),
        'momentum_1h':  round(((current - price_1h)  / price_1h)  * 100, 3),
    }


# ─── Trigger logic ───────────────────────────────────────────────────────────

def load_triggers() -> dict:
    if TRIGGERS_FILE.exists():
        try:
            with open(TRIGGERS_FILE) as f:
                return json.load(f)
        except Exception:
            pass
    return {'triggers': [], 'last_updated': None, 'watcher_alive': False}


def save_triggers(triggers: dict):
    triggers['last_updated'] = datetime.now(timezone.utc).isoformat()
    triggers['watcher_alive'] = True
    with open(TRIGGERS_FILE, 'w') as f:
        json.dump(triggers, f, indent=2)


def add_trigger(triggers: dict, trigger_type: str, symbol: str, data: dict, severity: str = 'normal'):
    """Add a trigger event. Deduplicate: won't re-add a same-type+symbol event within 10 min."""
    now = datetime.now(timezone.utc)
    cutoff = now - timedelta(minutes=10)

    for existing in triggers['triggers']:
        if (existing['type'] == trigger_type
                and existing['symbol'] == symbol
                and existing.get('resolved') is not True):
            try:
                ts = datetime.fromisoformat(existing['timestamp'].replace('Z', '+00:00'))
                if ts > cutoff:
                    return  # duplicate within 10 min, skip
            except Exception:
                pass

    triggers['triggers'].append({
        'type': trigger_type,
        'symbol': symbol,
        'severity': severity,
        'timestamp': now.isoformat(),
        'resolved': False,
        **data
    })
    log.info(f'📌 TRIGGER [{severity.upper()}] {trigger_type} → {symbol}: {data}')


def prune_old_triggers(triggers: dict, max_age_hours: int = 4):
    """Remove resolved or old triggers to keep the file small."""
    cutoff = datetime.now(timezone.utc) - timedelta(hours=max_age_hours)
    triggers['triggers'] = [
        t for t in triggers['triggers']
        if not t.get('resolved') and
        datetime.fromisoformat(t['timestamp'].replace('Z', '+00:00')) > cutoff
    ]


# ─── Position TP/SL monitoring ───────────────────────────────────────────────

# Static TP/SL targets — mirror executor HEARTBEAT.md
POSITION_TARGETS = {
    'DOTUSD': {'tp1': 1.507, 'tp2': 1.55, 'tp3': 1.60, 'sl': 1.40},
    'ARBUSD': {'tp1': 0.1075, 'tp2': 0.12,              'sl': 0.092},
    'CVX':    {'tp1': 200.0,  'tp2': 205.0,              'sl': 181.0},
    # Add new positions here as they open
}


def check_position_triggers(positions: list, triggers: dict):
    """Check open positions against TP/SL targets and PnL thresholds."""
    for pos in positions:
        symbol = pos.get('symbol', '').replace('/', '')
        current_price = float(pos.get('current_price', 0))
        entry_price   = float(pos.get('avg_entry_price', 0))
        pnl_pct       = float(pos.get('unrealized_plpc', 0)) * 100
        market_value  = float(pos.get('market_value', 0))

        if not current_price or not entry_price:
            continue

        targets = POSITION_TARGETS.get(symbol, {})

        # TP level hits
        if targets.get('tp1') and current_price >= targets['tp1']:
            add_trigger(triggers, 'TP1_HIT', symbol,
                        {'current_price': current_price, 'tp1': targets['tp1'], 'pnl_pct': round(pnl_pct, 2)},
                        severity='urgent')

        if targets.get('tp2') and current_price >= targets['tp2']:
            add_trigger(triggers, 'TP2_HIT', symbol,
                        {'current_price': current_price, 'tp2': targets['tp2'], 'pnl_pct': round(pnl_pct, 2)},
                        severity='urgent')

        # TP proximity (within 2%)
        for tp_key in ['tp1', 'tp2', 'tp3']:
            tp_val = targets.get(tp_key)
            if tp_val and current_price < tp_val:
                pct_to_tp = ((tp_val - current_price) / current_price) * 100
                if pct_to_tp <= TP_PROXIMITY_PCT:
                    add_trigger(triggers, 'TP_NEAR', symbol,
                                {'current_price': current_price, 'target': tp_val,
                                 'pct_away': round(pct_to_tp, 2), 'tp_level': tp_key},
                                severity='high')
                    break

        # SL hit
        if targets.get('sl') and current_price <= targets['sl']:
            add_trigger(triggers, 'SL_HIT', symbol,
                        {'current_price': current_price, 'sl': targets['sl'], 'pnl_pct': round(pnl_pct, 2)},
                        severity='urgent')

        # SL proximity
        elif targets.get('sl'):
            pct_to_sl = ((current_price - targets['sl']) / current_price) * 100
            if 0 < pct_to_sl <= SL_PROXIMITY_PCT:
                add_trigger(triggers, 'SL_NEAR', symbol,
                            {'current_price': current_price, 'sl': targets['sl'],
                             'pct_away': round(pct_to_sl, 2)},
                            severity='high')

        # Generic PnL thresholds
        if pnl_pct <= -8.0:
            add_trigger(triggers, 'EMERGENCY_SL', symbol,
                        {'pnl_pct': round(pnl_pct, 2), 'current_price': current_price},
                        severity='urgent')
        elif pnl_pct <= -5.0:
            add_trigger(triggers, 'SL_THRESHOLD', symbol,
                        {'pnl_pct': round(pnl_pct, 2), 'current_price': current_price},
                        severity='high')


# ─── Momentum / watchlist monitoring ─────────────────────────────────────────

def check_momentum_triggers(market_open: bool, triggers: dict):
    """Check crypto (and stocks during market hours) for momentum events."""

    # Crypto — always
    for sym in CRYPTO_WATCHLIST:
        bars = get_crypto_bars(sym)
        mom  = calc_momentum(bars)
        if not mom['price']:
            continue

        if abs(mom['momentum_15m']) >= MOMENTUM_15M_ALERT:
            add_trigger(triggers, 'MOMENTUM_15M', sym.replace('/', ''),
                        {'momentum_15m': mom['momentum_15m'], 'price': mom['price'],
                         'direction': 'LONG' if mom['momentum_15m'] > 0 else 'SHORT'},
                        severity='high')

        if abs(mom['momentum_1h']) >= MOMENTUM_1H_ALERT:
            add_trigger(triggers, 'MOMENTUM_1H', sym.replace('/', ''),
                        {'momentum_1h': mom['momentum_1h'], 'price': mom['price'],
                         'direction': 'LONG' if mom['momentum_1h'] > 0 else 'SHORT'},
                        severity='high')

    # Stocks — only during market hours
    if market_open:
        for sym in STOCK_WATCHLIST:
            bars = get_stock_bars(sym)
            mom  = calc_momentum(bars)
            if not mom['price']:
                continue

            if abs(mom['momentum_15m']) >= MOMENTUM_15M_ALERT:
                add_trigger(triggers, 'STOCK_MOMENTUM_15M', sym,
                            {'momentum_15m': mom['momentum_15m'], 'price': mom['price'],
                             'direction': 'LONG' if mom['momentum_15m'] > 0 else 'SHORT'},
                            severity='high')

            if abs(mom['momentum_1h']) >= MOMENTUM_1H_ALERT:
                add_trigger(triggers, 'STOCK_MOMENTUM_1H', sym,
                            {'momentum_1h': mom['momentum_1h'], 'price': mom['price'],
                             'direction': 'LONG' if mom['momentum_1h'] > 0 else 'SHORT'},
                            severity='high')


# ─── Circuit breaker monitoring ──────────────────────────────────────────────

def check_circuit_breaker(account: dict, triggers: dict):
    if not account:
        return
    equity = float(account.get('equity', 100))

    if equity < CIRCUIT_RED_EQ:
        add_trigger(triggers, 'CIRCUIT_RED', 'ACCOUNT',
                    {'equity': round(equity, 2)}, severity='urgent')
    elif equity < CIRCUIT_YELLOW_EQ:
        add_trigger(triggers, 'CIRCUIT_YELLOW', 'ACCOUNT',
                    {'equity': round(equity, 2)}, severity='high')


# ─── EOD warning ─────────────────────────────────────────────────────────────

_eod_warned = False

def check_eod_warning(market_open: bool, triggers: dict):
    """Trigger EOD_WARNING at 3:45 PM ET if open stock positions exist."""
    global _eod_warned
    now_utc = datetime.now(timezone.utc)
    # 3:45 PM ET = 20:45 UTC
    eod_window = timedelta(hours=20, minutes=40) <= timedelta(hours=now_utc.hour, minutes=now_utc.minute) <= timedelta(hours=20, minutes=55)

    if market_open and eod_window and not _eod_warned:
        _eod_warned = True
        add_trigger(triggers, 'EOD_WARNING', 'MARKET',
                    {'message': 'Market closes in ~15 minutes. Check stock positions for EOD close.'},
                    severity='urgent')
    elif not eod_window:
        _eod_warned = False  # reset after window passes


# ─── State file update ───────────────────────────────────────────────────────

def update_state_file(account: dict, positions: list, market_open: bool):
    """Keep current_state.json fresh for agents to read."""
    try:
        existing = {}
        if STATE_FILE.exists():
            with open(STATE_FILE) as f:
                existing = json.load(f)

        pos_dict = {}
        for p in positions:
            sym = p['symbol'].replace('/', '')
            pos_dict[sym] = {
                'symbol': p['symbol'],
                'quantity': float(p['qty']),
                'entry_price': float(p['avg_entry_price']),
                'current_price': float(p['current_price']),
                'market_value': float(p['market_value']),
                'unrealized_pnl': float(p['unrealized_pl']),
                'unrealized_pnl_pct': round(float(p['unrealized_plpc']) * 100, 2),
            }

        equity = float(account.get('equity', 0)) if account else existing.get('account', {}).get('equity', 0)
        cb_tier = 'green' if equity >= CIRCUIT_YELLOW_EQ else ('yellow' if equity >= CIRCUIT_RED_EQ else 'red')

        state = {
            'timestamp': datetime.now(timezone.utc).isoformat(),
            'last_heartbeat': datetime.now(timezone.utc).isoformat(),
            'source': 'price_watcher',
            'account': {
                'equity': equity,
                'cash': float(account.get('cash', 0)) if account else existing.get('account', {}).get('cash', 0),
                'buying_power': float(account.get('buying_power', 0)) if account else 0,
            },
            'positions': pos_dict,
            'prices': existing.get('prices', {}),
            'circuit_breaker': {
                'tier': cb_tier,
                'current_equity': equity,
                'can_trade': equity >= CIRCUIT_RED_EQ,
            },
            'market_status': {'status': 'OPEN' if market_open else 'CLOSED'},
        }

        with open(STATE_FILE, 'w') as f:
            json.dump(state, f, indent=2)
    except Exception as e:
        log.error(f'Error updating state file: {e}')


# ─── Main loop ───────────────────────────────────────────────────────────────

shutdown = False

def handle_signal(sig, frame):
    global shutdown
    log.info('Shutdown signal received. Exiting...')
    shutdown = True

signal.signal(signal.SIGTERM, handle_signal)
signal.signal(signal.SIGINT, handle_signal)


def main():
    log.info('=== DayTrader Price Watcher starting ===')
    log.info(f'Crypto watchlist: {CRYPTO_WATCHLIST}')
    log.info(f'Stock watchlist:  {STOCK_WATCHLIST}')
    log.info(f'Triggers file:    {TRIGGERS_FILE}')

    # Write initial alive ping
    triggers = load_triggers()
    triggers['watcher_alive'] = True
    triggers['started_at'] = datetime.now(timezone.utc).isoformat()
    save_triggers(triggers)

    cycle = 0
    while not shutdown:
        cycle += 1
        try:
            market_open = is_market_open()
            poll_interval = POLL_INTERVAL_MARKET if market_open else POLL_INTERVAL_AFTER

            log.info(f'--- Cycle {cycle} | Market: {"OPEN" if market_open else "CLOSED"} | Interval: {poll_interval}s ---')

            account   = get_account()
            positions = get_positions()

            # Load current triggers (agents may have cleared some)
            triggers = load_triggers()
            prune_old_triggers(triggers)

            # Update state file (free — no LLM)
            update_state_file(account, positions, market_open)

            # Run all checks
            check_circuit_breaker(account, triggers)
            check_position_triggers(positions, triggers)
            check_momentum_triggers(market_open, triggers)
            check_eod_warning(market_open, triggers)

            # Save triggers
            save_triggers(triggers)

            active = [t for t in triggers['triggers'] if not t.get('resolved')]
            log.info(f'Active triggers: {len(active)} | '
                     + ', '.join(f"{t["type"]}({t["symbol"]})" for t in active[:5]))

        except Exception as e:
            log.error(f'Error in main loop cycle {cycle}: {e}', exc_info=True)

        # Sleep in small chunks so SIGTERM is responsive
        for _ in range(poll_interval):
            if shutdown:
                break
            time.sleep(1)

    log.info('=== Price Watcher stopped ===')


if __name__ == '__main__':
    main()
