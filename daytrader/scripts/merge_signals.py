#!/usr/bin/env python3
"""
Signal Merger - Combines crypto and stock signals into unified format for executor
Run before each executor cycle to ensure all signals are available
"""

import json
import os
import uuid
from datetime import datetime
from typing import Any, Dict, List, Optional

STATE_DIR = os.path.dirname(os.path.abspath(__file__)) + "/../state"


def load_json_file(filepath: str) -> Optional[Any]:
    """Load JSON file or return None on error."""
    try:
        with open(filepath, 'r') as f:
            return json.load(f)
    except (FileNotFoundError, json.JSONDecodeError):
        return None


def normalize_signal(signal: Dict[str, Any]) -> Dict[str, Any]:
    """Normalize signal fields: ticker→instrument, decimal confidence→integer."""
    # Normalize 'ticker' → 'instrument' (quant sometimes writes ticker instead)
    if "instrument" not in signal and "symbol" not in signal:
        ticker = signal.get("ticker", "")
        if ticker:
            signal["instrument"] = str(ticker)

    # Normalize decimal confidence → integer percentage (e.g. 0.7 → 70)
    conf = signal.get("confidence", 0)
    if isinstance(conf, float) and conf <= 1.0:
        signal["confidence"] = int(conf * 100)

    return signal


def ensure_signal_id(signal: Dict[str, Any]) -> Dict[str, Any]:
    """Add signal_id if missing, using instrument/symbol/ticker in that order."""
    if "signal_id" not in signal:
        sym = signal.get("instrument", signal.get("symbol", signal.get("ticker", "UNKNOWN")))
        short_id: str = uuid.uuid4().hex[0:8]
        signal["signal_id"] = f"SIG-{sym}-{short_id}"
    if "status" not in signal:
        signal["status"] = "NEW"
    return signal


def merge_signals() -> Dict[str, Any]:
    """Merge crypto_signals.json and stock_signals.json into quant_signals.json"""

    merged: Dict[str, Any] = {
        "timestamp": datetime.now().isoformat(),
        "last_heartbeat": datetime.now().isoformat(),
        "market_status": "UNKNOWN",
        "analyses": {},
        "signals": [],
        "positions": {},
        "circuit_breaker": {"tier": "green"},
        "sources": [],
    }

    # ── Crypto signals ────────────────────────────────────────────────────────
    crypto_path = os.path.join(STATE_DIR, "crypto_signals.json")
    crypto_data = load_json_file(crypto_path)

    if crypto_data is not None:
        crypto_signals: List[Dict[str, Any]] = []

        if isinstance(crypto_data, dict):
            positions = crypto_data.get("positions", {})
            if isinstance(positions, dict):
                for symbol, pos in positions.items():
                    if isinstance(pos, dict):
                        merged["positions"][symbol] = pos
                        merged["analyses"][symbol] = {
                            "trend": pos.get("trend", "neutral"),
                            "current_price": pos.get("current_price", 0),
                            "status": pos.get("status", "UNKNOWN"),
                        }
            elif isinstance(positions, list):
                for pos in positions:
                    if isinstance(pos, dict):
                        symbol = pos.get("symbol", "UNKNOWN")
                        merged["positions"][symbol] = pos
                        merged["analyses"][symbol] = {
                            "trend": pos.get("trend", "neutral"),
                            "current_price": pos.get("current_price", 0),
                            "status": pos.get("status", "UNKNOWN"),
                        }

            raw = crypto_data.get("signals", [])
            if isinstance(raw, list):
                crypto_signals = [s for s in raw if isinstance(s, dict)]
            new_raw = crypto_data.get("new_signals", [])
            if isinstance(new_raw, list):
                crypto_signals += [s for s in new_raw if isinstance(s, dict)]

            merged["sources"].append(f"crypto_signals:{crypto_data.get('last_generation', 'unknown')}")
            merged["market_status"] = crypto_data.get("market_status", merged["market_status"])
            merged["circuit_breaker"] = crypto_data.get("circuit_breaker", merged["circuit_breaker"])

        elif isinstance(crypto_data, list):
            crypto_signals = [s for s in crypto_data if isinstance(s, dict)]
            merged["sources"].append("crypto_signals:list_format")

        for sig in crypto_signals:
            sig = normalize_signal(sig)
            sig = ensure_signal_id(sig)
            merged["signals"].append(sig)

    # ── Stock signals ─────────────────────────────────────────────────────────
    stock_path = os.path.join(STATE_DIR, "stock_signals.json")
    stock_data = load_json_file(stock_path)

    if stock_data is not None:
        stock_signals: List[Dict[str, Any]] = []

        if isinstance(stock_data, dict):
            raw = stock_data.get("signals", [])
            if isinstance(raw, list):
                stock_signals = [s for s in raw if isinstance(s, dict)]
            merged["sources"].append(f"stock_signals:{stock_data.get('last_generation', 'unknown')}")
        elif isinstance(stock_data, list):
            stock_signals = [s for s in stock_data if isinstance(s, dict)]
            merged["sources"].append("stock_signals:list_format")

        for sig in stock_signals:
            sig = normalize_signal(sig)
            sig = ensure_signal_id(sig)
            merged["signals"].append(sig)

    # ── Position / Stop Loss signals ──────────────────────────────────────────
    pos_path = os.path.join(STATE_DIR, "position_signals.json")
    pos_data = load_json_file(pos_path)

    if pos_data is not None:
        pos_signals: List[Dict[str, Any]] = []

        if isinstance(pos_data, dict):
            raw = pos_data.get("signals", [])
            if isinstance(raw, list):
                pos_signals = [s for s in raw if isinstance(s, dict)]
            merged["sources"].append(f"position_signals:{pos_data.get('timestamp', 'unknown')}")
        elif isinstance(pos_data, list):
            pos_signals = [s for s in pos_data if isinstance(s, dict)]
            merged["sources"].append("position_signals:list_format")

        for sig in pos_signals:
            sig = normalize_signal(sig)
            sig = ensure_signal_id(sig)
            # Exits should bypass typical thresholds by default but ensure confidence is high
            if sig.get("confidence", 0) < 90:
                sig["confidence"] = 95
            merged["signals"].append(sig)

    # ── Current state overlay ─────────────────────────────────────────────────
    state_path = os.path.join(STATE_DIR, "current_state.json")
    state_data = load_json_file(state_path)

    if isinstance(state_data, dict):
        state_positions = state_data.get("positions", {})
        if isinstance(state_positions, dict):
            for symbol, pos in state_positions.items():
                if symbol not in merged["positions"]:
                    merged["positions"][symbol] = pos
        if "circuit_breaker" in state_data:
            merged["circuit_breaker"] = state_data["circuit_breaker"]
        if "market_status" in state_data:
            merged["market_status"] = state_data["market_status"]

    # ── Categorize ────────────────────────────────────────────────────────────
    merged["crypto_signals"] = [
        s for s in merged["signals"]
        if str(s.get("instrument", s.get("symbol", ""))).endswith("USD")
    ]
    merged["stock_signals"] = [
        s for s in merged["signals"]
        if not str(s.get("instrument", s.get("symbol", ""))).endswith("USD")
    ]

    merged["stats"] = {
        "total_signals": len(merged["signals"]),
        "crypto_signals_count": len(merged["crypto_signals"]),
        "stock_signals_count": len(merged["stock_signals"]),
        "positions_count": len(merged["positions"]),
        "new_signals": len([s for s in merged["signals"] if s.get("status") == "NEW"]),
    }

    # ── Write output ──────────────────────────────────────────────────────────
    output_path = os.path.join(STATE_DIR, "quant_signals.json")
    with open(output_path, 'w') as f:
        json.dump(merged, f, indent=2)

    return merged


if __name__ == "__main__":
    result = merge_signals()
    stats: Dict[str, Any] = result.get("stats", {})
    print(f"Merged {stats.get('total_signals', 0)} signals "
          f"({stats.get('crypto_signals_count', 0)} crypto, "
          f"{stats.get('stock_signals_count', 0)} stock)")
    print(f"Sources: {', '.join(result.get('sources', []))}")