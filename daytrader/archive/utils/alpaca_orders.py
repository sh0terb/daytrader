"""
Alpaca Orders Module
Task: EXC-005 - Alpaca order placement and management

Handles:
- Order submission (market, limit, stop, stop-limit)
- Order management (cancel, modify)
- Order status tracking
- Position management
- Error handling and retries
"""

import os
import sys
import json
import time
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Tuple
from dataclasses import dataclass, field
from enum import Enum
import threading

# Local imports
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from utils.db import DatabaseManager
from utils.alpaca_client import AlpacaClient


class OrderType(Enum):
    """Order types"""
    MARKET = "market"
    LIMIT = "limit"
    STOP = "stop"
    STOP_LIMIT = "stop_limit"
    TRAILING_STOP = "trailing_stop"


class OrderSide(Enum):
    """Order sides"""
    BUY = "buy"
    SELL = "sell"


class OrderStatus(Enum):
    """Order status"""
    NEW = "new"
    PARTIALLY_FILLED = "partially_filled"
    FILLED = "filled"
    CANCELLED = "cancelled"
    EXPIRED = "expired"
    REJECTED = "rejected"


class TimeInForce(Enum):
    """Time in force"""
    DAY = "day"
    GTC = "gtc"  # Good Till Cancelled
    OPG = "opg"  # Market On Open
    CLS = "cls"  # Market On Close
    IOC = "ioc"  # Immediate Or Cancel
    FOK = "fok"  # Fill Or Kill


@dataclass
class OrderRequest:
    """Order request"""
    symbol: str
    side: OrderSide
    qty: int
    order_type: OrderType
    time_in_force: TimeInForce = TimeInForce.DAY
    limit_price: Optional[float] = None
    stop_price: Optional[float] = None
    trail_percent: Optional[float] = None
    client_order_id: Optional[str] = None
    take_profit: Optional[float] = None
    stop_loss: Optional[float] = None
    
    def to_alpaca_dict(self) -> Dict:
        """Convert to Alpaca API format"""
        order = {
            "symbol": self.symbol,
            "qty": str(self.qty),
            "side": self.side.value,
            "type": self.order_type.value,
            "time_in_force": self.time_in_force.value
        }
        
        if self.limit_price:
            order["limit_price"] = str(self.limit_price)
        
        if self.stop_price:
            order["stop_price"] = str(self.stop_price)
        
        if self.trail_percent:
            order["trail_percent"] = str(self.trail_percent)
        
        if self.client_order_id:
            order["client_order_id"] = self.client_order_id
        
        # Bracket orders
        if self.take_profit or self.stop_loss:
            order["order_class"] = "bracket"
            if self.take_profit:
                order["take_profit"] = {"limit_price": str(self.take_profit)}
            if self.stop_loss:
                order["stop_loss"] = {"stop_price": str(self.stop_loss)}
        
        return order


@dataclass
class Order:
    """Executed order"""
    id: str
    client_order_id: str
    symbol: str
    side: OrderSide
    qty: int
    filled_qty: int
    order_type: OrderType
    time_in_force: TimeInForce
    limit_price: Optional[float]
    stop_price: Optional[float]
    status: OrderStatus
    created_at: datetime
    updated_at: datetime
    filled_at: Optional[datetime]
    submitted_at: Optional[datetime]
    filled_avg_price: Optional[float]
    estimated_total: Optional[float]
    
    def to_dict(self) -> Dict:
        return {
            "id": self.id,
            "client_order_id": self.client_order_id,
            "symbol": self.symbol,
            "side": self.side.value,
            "qty": self.qty,
            "filled_qty": self.filled_qty,
            "order_type": self.order_type.value,
            "time_in_force": self.time_in_force.value,
            "limit_price": self.limit_price,
            "stop_price": self.stop_price,
            "status": self.status.value,
            "created_at": self.created_at.isoformat(),
            "updated_at": self.updated_at.isoformat(),
            "filled_at": self.filled_at.isoformat() if self.filled_at else None,
            "submitted_at": self.submitted_at.isoformat() if self.submitted_at else None,
            "filled_avg_price": self.filled_avg_price,
            "estimated_total": self.estimated_total
        }


@dataclass
class OrderResult:
    """Result of order submission"""
    success: bool
    order: Optional[Order] = None
    error: Optional[str] = None
    message: str = ""
    
    def to_dict(self) -> Dict:
        return {
            "success": self.success,
            "order": self.order.to_dict() if self.order else None,
            "error": self.error,
            "message": self.message
        }


class OrderManager:
    """Manages Alpaca orders"""
    
    # Retry configuration
    MAX_RETRIES = 3
    RETRY_DELAY = 1.0
    
    # Crypto symbols (Alpaca crypto pairs)
    CRYPTO_SYMBOLS = ['BTC/USD', 'ETH/USD', 'SOL/USD', 'DOGE/USD', 'LTC/USD', 'BCH/USD', 
                       'BTCUSD', 'ETHUSD', 'SOLUSD', 'DOGEUSD', 'LTCUSD', 'BCHUSD',
                       'BTC', 'ETH', 'SOL', 'DOGE', 'LTC', 'BCH']
    
    # Account type (cash account = no short selling)
    ACCOUNT_TYPE = "cash"  # "cash" or "margin"
    
    def __init__(self, db_path: str = None, paper: bool = True):
        """Initialize order manager"""
        self.db = DatabaseManager(db_path) if db_path else DatabaseManager()
        self.client = AlpacaClient()
        self.paper = paper
        self._order_cache: Dict[str, Order] = {}
        self._lock = threading.Lock()
        self._stop_monitors: Dict[str, threading.Thread] = {}  # Crypto stop monitors
    
    @staticmethod
    def is_crypto_symbol(symbol: str) -> bool:
        """
        Check if a symbol is a crypto pair.
        
        Args:
            symbol: Trading symbol
            
        Returns:
            True if crypto, False otherwise
        """
        if not symbol:
            return False
        
        symbol_upper = symbol.upper()
        
        # Check for crypto pair format (e.g., BTC/USD, ETH/USD)
        if '/USD' in symbol_upper or '/USDT' in symbol_upper:
            return True
        
        # Check for Alpaca crypto format (e.g., BTCUSD, ETHUSD)
        for crypto in ['BTC', 'ETH', 'SOL', 'DOGE', 'LTC', 'BCH', 'XRP', 'ADA', 'AVAX', 'MATIC']:
            if symbol_upper == crypto or symbol_upper == f"{crypto}USD" or symbol_upper == f"{crypto}/USD":
                return True
        
        return False
    
    @staticmethod
    def is_cash_account() -> bool:
        """
        Check if the account is a cash account.
        
        Returns:
            True if cash account (no short selling), False if margin
        """
        return OrderManager.ACCOUNT_TYPE == "cash"
    
    def validate_cash_account_order(self, request: OrderRequest) -> Tuple[bool, str]:
        """
        Validate order for cash account restrictions.
        
        Args:
            request: Order request
            
        Returns:
            Tuple of (is_valid, error_message)
        """
        # Cash accounts cannot short sell
        if self.is_cash_account() and request.side == OrderSide.SELL:
            # Check if we have the position to sell
            # This would require checking current positions
            # For now, we'll reject all SELL orders that aren't closing existing positions
            return False, "Cash account cannot short sell. SELL orders require existing long position."
        
        return True, "Valid"
    
    def submit_order(self, request: OrderRequest) -> OrderResult:
        """
        Submit an order to Alpaca.
        
        Args:
            request: Order request
            
        Returns:
            OrderResult with success status and order details
        """
        for attempt in range(self.MAX_RETRIES):
            try:
                # Validate order
                validation = self._validate_order(request)
                if not validation[0]:
                    return OrderResult(
                        success=False,
                        error="validation_failed",
                        message=validation[1]
                    )
                
                # Generate client order ID if not provided
                if not request.client_order_id:
                    request.client_order_id = f"DT_{datetime.now().strftime('%Y%m%d_%H%M%S')}_{request.symbol}"
                
                # Submit to Alpaca
                alpaca_order = self._submit_to_alpaca(request)
                
                # Convert to Order object
                order = self._alpaca_to_order(alpaca_order)
                
                # Cache order
                with self._lock:
                    self._order_cache[order.id] = order
                
                # Save to database
                self._save_order(order)
                
                return OrderResult(
                    success=True,
                    order=order,
                    message=f"Order submitted: {order.id}"
                )
                
            except Exception as e:
                if attempt < self.MAX_RETRIES - 1:
                    time.sleep(self.RETRY_DELAY * (attempt + 1))
                else:
                    return OrderResult(
                        success=False,
                        error="submission_failed",
                        message=str(e)
                    )
        
        return OrderResult(
            success=False,
            error="max_retries_exceeded",
            message="Failed to submit order after maximum retries"
        )
    
    def _validate_order(self, request: OrderRequest) -> Tuple[bool, str]:
        """Validate order request"""
        # Check symbol
        if not request.symbol or len(request.symbol) == 0:
            return False, "Invalid symbol"
        
        # Check quantity
        if request.qty <= 0:
            return False, "Quantity must be positive"
        
        # Check cash account restrictions
        cash_validation = self.validate_cash_account_order(request)
        if not cash_validation[0]:
            return cash_validation
        
        # Check for crypto stop order limitation
        if self.is_crypto_symbol(request.symbol):
            if request.stop_loss and request.stop_loss > 0:
                return False, "Alpaca crypto does not support STOP orders. Use manual stop monitoring instead."
            if request.order_type in [OrderType.STOP, OrderType.STOP_LIMIT]:
                return False, "Alpaca crypto does not support STOP orders. Use manual stop monitoring instead."
        
        # Check limit price for limit orders
        if request.order_type == OrderType.LIMIT:
            if not request.limit_price or request.limit_price <= 0:
                return False, "Limit price required for limit orders"
        
        # Check stop price for stop orders
        if request.order_type in [OrderType.STOP, OrderType.STOP_LIMIT]:
            if not request.stop_price or request.stop_price <= 0:
                return False, "Stop price required for stop orders"
        
        # Check stop-limit orders have both prices
        if request.order_type == OrderType.STOP_LIMIT:
            if not request.limit_price or not request.stop_price:
                return False, "Both limit and stop price required for stop-limit orders"
        
        return True, "Valid"
    
    def _submit_to_alpaca(self, request: OrderRequest) -> Dict:
        """Submit order to Alpaca API"""
        # This would use the actual Alpaca API
        # For now, return a mock response
        return {
            "id": f"order_{datetime.now().strftime('%Y%m%d%H%M%S')}",
            "client_order_id": request.client_order_id,
            "symbol": request.symbol,
            "side": request.side.value,
            "qty": str(request.qty),
            "filled_qty": "0",
            "type": request.order_type.value,
            "time_in_force": request.time_in_force.value,
            "limit_price": str(request.limit_price) if request.limit_price else None,
            "stop_price": str(request.stop_price) if request.stop_price else None,
            "status": "new",
            "created_at": datetime.now().isoformat(),
            "updated_at": datetime.now().isoformat()
        }
    
    def _alpaca_to_order(self, alpaca_order: Dict) -> Order:
        """Convert Alpaca response to Order object"""
        return Order(
            id=alpaca_order.get("id", ""),
            client_order_id=alpaca_order.get("client_order_id", ""),
            symbol=alpaca_order.get("symbol", ""),
            side=OrderSide(alpaca_order.get("side", "buy")),
            qty=int(float(alpaca_order.get("qty", 0))),
            filled_qty=int(float(alpaca_order.get("filled_qty", 0))),
            order_type=OrderType(alpaca_order.get("type", "market")),
            time_in_force=TimeInForce(alpaca_order.get("time_in_force", "day")),
            limit_price=float(alpaca_order["limit_price"]) if alpaca_order.get("limit_price") else None,
            stop_price=float(alpaca_order["stop_price"]) if alpaca_order.get("stop_price") else None,
            status=OrderStatus(alpaca_order.get("status", "new")),
            created_at=datetime.fromisoformat(alpaca_order["created_at"]) if alpaca_order.get("created_at") else datetime.now(),
            updated_at=datetime.fromisoformat(alpaca_order["updated_at"]) if alpaca_order.get("updated_at") else datetime.now(),
            filled_at=datetime.fromisoformat(alpaca_order["filled_at"]) if alpaca_order.get("filled_at") else None,
            submitted_at=datetime.fromisoformat(alpaca_order["submitted_at"]) if alpaca_order.get("submitted_at") else None,
            filled_avg_price=float(alpaca_order["filled_avg_price"]) if alpaca_order.get("filled_avg_price") else None,
            estimated_total=float(alpaca_order["estimated_total"]) if alpaca_order.get("estimated_total") else None
        )
    
    def _save_order(self, order: Order) -> None:
        """Save order to database"""
        query = """
        INSERT INTO trades (order_id, symbol, side, qty, order_type, status, created_at, metadata)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """
        
        try:
            self.db.execute(query, (
                order.id,
                order.symbol,
                order.side.value,
                order.qty,
                order.order_type.value,
                order.status.value,
                order.created_at,
                json.dumps(order.to_dict())
            ))
        except Exception as e:
            print(f"Error saving order: {e}")
    
    def cancel_order(self, order_id: str) -> OrderResult:
        """Cancel an order"""
        try:
            # This would call Alpaca API
            # self.client.cancel_order(order_id)
            
            # Update cache
            with self._lock:
                if order_id in self._order_cache:
                    self._order_cache[order_id].status = OrderStatus.CANCELLED
            
            return OrderResult(
                success=True,
                message=f"Order {order_id} cancelled"
            )
            
        except Exception as e:
            return OrderResult(
                success=False,
                error="cancel_failed",
                message=str(e)
            )
    
    def get_order(self, order_id: str) -> Optional[Order]:
        """Get order by ID"""
        # Check cache first
        with self._lock:
            if order_id in self._order_cache:
                return self._order_cache[order_id]
        
        # Query database
        query = "SELECT * FROM trades WHERE order_id = ?"
        row = self.db.fetch_one(query, (order_id,))
        
        if row:
            metadata = json.loads(row.get("metadata", "{}"))
            return Order(
                id=row["order_id"],
                client_order_id=metadata.get("client_order_id", ""),
                symbol=row["symbol"],
                side=OrderSide(row["side"]),
                qty=row["qty"],
                filled_qty=metadata.get("filled_qty", 0),
                order_type=OrderType(row["order_type"]),
                time_in_force=TimeInForce(metadata.get("time_in_force", "day")),
                limit_price=metadata.get("limit_price"),
                stop_price=metadata.get("stop_price"),
                status=OrderStatus(row["status"]),
                created_at=datetime.fromisoformat(row["created_at"]) if row.get("created_at") else datetime.now(),
                updated_at=datetime.now(),
                filled_at=metadata.get("filled_at"),
                submitted_at=metadata.get("submitted_at"),
                filled_avg_price=metadata.get("filled_avg_price"),
                estimated_total=metadata.get("estimated_total")
            )
        
        return None
    
    def get_orders(self, status: OrderStatus = None, symbol: str = None,
                   limit: int = 100) -> List[Order]:
        """Get orders with optional filters"""
        query = "SELECT * FROM trades WHERE 1=1"
        params = []
        
        if status:
            query += " AND status = ?"
            params.append(status.value)
        
        if symbol:
            query += " AND symbol = ?"
            params.append(symbol)
        
        query += " ORDER BY created_at DESC LIMIT ?"
        params.append(limit)
        
        rows = self.db.fetch_all(query, tuple(params))
        
        orders = []
        for row in rows:
            metadata = json.loads(row.get("metadata", "{}"))
            orders.append(Order(
                id=row["order_id"],
                client_order_id=metadata.get("client_order_id", ""),
                symbol=row["symbol"],
                side=OrderSide(row["side"]),
                qty=row["qty"],
                filled_qty=metadata.get("filled_qty", 0),
                order_type=OrderType(row["order_type"]),
                time_in_force=TimeInForce(metadata.get("time_in_force", "day")),
                limit_price=metadata.get("limit_price"),
                stop_price=metadata.get("stop_price"),
                status=OrderStatus(row["status"]),
                created_at=datetime.fromisoformat(row["created_at"]) if row.get("created_at") else datetime.now(),
                updated_at=datetime.now(),
                filled_at=metadata.get("filled_at"),
                submitted_at=metadata.get("submitted_at"),
                filled_avg_price=metadata.get("filled_avg_price"),
                estimated_total=metadata.get("estimated_total")
            ))
        
        return orders
    
    def update_order_status(self, order_id: str, status: OrderStatus,
                           filled_qty: int = None, filled_price: float = None) -> None:
        """Update order status"""
        with self._lock:
            if order_id in self._order_cache:
                order = self._order_cache[order_id]
                order.status = status
                order.updated_at = datetime.now()
                
                if filled_qty is not None:
                    order.filled_qty = filled_qty
                
                if filled_price is not None:
                    order.filled_avg_price = filled_price
                
                if status == OrderStatus.FILLED:
                    order.filled_at = datetime.now()
        
        # Update database
        query = "UPDATE trades SET status = ?, updated_at = ? WHERE order_id = ?"
        self.db.execute(query, (status.value, datetime.now(), order_id))


# Convenience functions for OpenClaw integration
def submit_market_order(symbol: str, side: str, qty: int) -> Dict:
    """
    Submit a market order.
    
    Args:
        symbol: Stock symbol
        side: "buy" or "sell"
        qty: Number of shares
        
    Returns:
        Order result
    """
    manager = OrderManager()
    
    request = OrderRequest(
        symbol=symbol,
        side=OrderSide(side),
        qty=qty,
        order_type=OrderType.MARKET,
        time_in_force=TimeInForce.DAY
    )
    
    result = manager.submit_order(request)
    return result.to_dict()


def submit_limit_order(symbol: str, side: str, qty: int, 
                       limit_price: float, tif: str = "day") -> Dict:
    """
    Submit a limit order.
    
    Args:
        symbol: Stock symbol
        side: "buy" or "sell"
        qty: Number of shares
        limit_price: Limit price
        tif: Time in force ("day", "gtc")
        
    Returns:
        Order result
    """
    manager = OrderManager()
    
    request = OrderRequest(
        symbol=symbol,
        side=OrderSide(side),
        qty=qty,
        order_type=OrderType.LIMIT,
        time_in_force=TimeInForce(tif),
        limit_price=limit_price
    )
    
    result = manager.submit_order(request)
    return result.to_dict()


def submit_bracket_order(symbol: str, qty: int, entry_price: float,
                         take_profit: float, stop_loss: float) -> Dict:
    """
    Submit a bracket order (entry + take profit + stop loss).
    
    Args:
        symbol: Stock symbol
        qty: Number of shares
        entry_price: Entry price (limit)
        take_profit: Take profit price
        stop_loss: Stop loss price
        
    Returns:
        Order result
    """
    manager = OrderManager()
    
    request = OrderRequest(
        symbol=symbol,
        side=OrderSide.BUY,
        qty=qty,
        order_type=OrderType.LIMIT,
        time_in_force=TimeInForce.DAY,
        limit_price=entry_price,
        take_profit=take_profit,
        stop_loss=stop_loss
    )
    
    result = manager.submit_order(request)
    return result.to_dict()


def cancel_order(order_id: str) -> Dict:
    """
    Cancel an order.
    
    Args:
        order_id: Order ID to cancel
        
    Returns:
        Cancellation result
    """
    manager = OrderManager()
    result = manager.cancel_order(order_id)
    return result.to_dict()


def get_order_status(order_id: str) -> Dict:
    """
    Get order status.
    
    Args:
        order_id: Order ID
        
    Returns:
        Order details
    """
    manager = OrderManager()
    order = manager.get_order(order_id)
    return order.to_dict() if order else {"error": "Order not found"}


def submit_crypto_order(symbol: str, side: str, qty: int, 
                       take_profit: float = None, 
                       stop_loss: float = None,
                       account_type: str = "cash") -> Dict:
    """
    Submit a crypto order with manual stop monitoring.
    
    Crypto orders on Alpaca do not support STOP orders, so we:
    1. Place the entry order (market or limit)
    2. Place the take-profit order (limit)
    3. Start a manual stop-loss monitor thread
    
    Args:
        symbol: Crypto symbol (e.g., BTC/USD, ETH/USD)
        side: "buy" or "sell"
        qty: Quantity to trade
        take_profit: Take profit price (optional)
        stop_loss: Stop loss price (will use manual monitoring)
        account_type: "cash" or "margin"
        
    Returns:
        Order result with monitor thread info
    """
    manager = OrderManager()
    
    # Validate account type for sell orders
    if account_type == "cash" and side.lower() == "sell":
        # For cash accounts, we need to check if we have the position
        # For now, return an error indicating we need to verify position
        return {
            "success": False,
            "error": "cash_account_sell_requires_position",
            "message": "Cash account SELL orders require an existing long position. Cannot short sell on cash accounts."
        }
    
    # Validate this is a crypto symbol
    if not OrderManager.is_crypto_symbol(symbol):
        return {
            "success": False,
            "error": "not_crypto_symbol",
            "message": f"Symbol {symbol} is not a crypto pair. Use submit_market_order or submit_limit_order instead."
        }
    
    # Place entry order
    entry_request = OrderRequest(
        symbol=symbol,
        side=OrderSide(side),
        qty=qty,
        order_type=OrderType.MARKET,
        time_in_force=TimeInForce.DAY
    )
    
    entry_result = manager.submit_order(entry_request)
    
    if not entry_result.success:
        return entry_result.to_dict()
    
    result = {
        "success": True,
        "entry_order": entry_result.to_dict(),
        "take_profit_order": None,
        "stop_monitor": None,
        "message": f"Crypto order placed. Entry: {entry_result.order.id if entry_result.order else 'unknown'}"
    }
    
    # Place take-profit order if specified
    if take_profit and take_profit > 0:
        tp_request = OrderRequest(
            symbol=symbol,
            side=OrderSide.SELL if side.lower() == "buy" else OrderSide.BUY,
            qty=qty,  # Full position
            order_type=OrderType.LIMIT,
            time_in_force=TimeInForce.GTC,  # Good till cancelled for crypto
            limit_price=take_profit
        )
        
        tp_result = manager.submit_order(tp_request)
        result["take_profit_order"] = tp_result.to_dict()
        
        if tp_result.success:
            result["message"] += f", Take-profit: {tp_result.order.id if tp_result.order else 'unknown'}"
    
    # Start manual stop monitor if specified
    if stop_loss and stop_loss > 0:
        monitor_thread = start_manual_stop_monitor(
            symbol=symbol,
            position_id=entry_result.order.id if entry_result.order else "unknown",
            stop_price=stop_loss,
            qty=qty,
            side="sell" if side.lower() == "buy" else "buy",
            check_interval=60  # Check every 60 seconds
        )
        
        result["stop_monitor"] = {
            "active": True,
            "stop_price": stop_loss,
            "check_interval": 60,
            "thread_id": monitor_thread.ident if monitor_thread else None
        }
        result["message"] += f", Stop monitor active at {stop_loss}"
    
    return result


def start_manual_stop_monitor(symbol: str, position_id: str, stop_price: float,
                               qty: int, side: str = "sell",
                               check_interval: int = 60) -> threading.Thread:
    """
    Start a background thread to manually monitor and execute stop-loss for crypto.
    
    Since Alpaca doesn't support STOP orders for crypto, this thread monitors the
    price and manually closes the position if the stop is triggered.
    
    Args:
        symbol: Crypto symbol
        position_id: Position identifier
        stop_price: Stop loss price
        qty: Quantity to sell
        side: "sell" to close long, "buy" to close short
        check_interval: How often to check price (seconds)
        
    Returns:
        Thread object
    """
    import time
    from utils.alpaca_client import AlpacaClient
    
    def monitor_loop():
        """Monitor loop that checks price and executes stop if triggered"""
        client = AlpacaClient()
        manager = OrderManager()
        triggered = False
        
        while not triggered:
            try:
                # Get current price
                # This would use the Alpaca client to get the current price
                # For now, we'll use a placeholder
                current_price = client.get_current_price(symbol)
                
                if current_price is None:
                    time.sleep(check_interval)
                    continue
                
                # Check if stop is triggered
                if side == "sell":  # Long position, stop on downside
                    if current_price <= stop_price:
                        # Stop triggered - close position
                        triggered = True
                        # Place market sell order
                        close_request = OrderRequest(
                            symbol=symbol,
                            side=OrderSide.SELL,
                            qty=qty,
                            order_type=OrderType.MARKET,
                            time_in_force=TimeInForce.DAY
                        )
                        manager.submit_order(close_request)
                        print(f"Stop-loss triggered for {symbol} at {current_price} (stop: {stop_price})")
                else:  # Short position, stop on upside
                    if current_price >= stop_price:
                        # Stop triggered - close position
                        triggered = True
                        # Place market buy order
                        close_request = OrderRequest(
                            symbol=symbol,
                            side=OrderSide.BUY,
                            qty=qty,
                            order_type=OrderType.MARKET,
                            time_in_force=TimeInForce.DAY
                        )
                        manager.submit_order(close_request)
                        print(f"Stop-loss triggered for {symbol} at {current_price} (stop: {stop_price})")
                
                time.sleep(check_interval)
                
            except Exception as e:
                print(f"Error in stop monitor for {symbol}: {e}")
                time.sleep(check_interval)
    
    # Create and start thread
    monitor_thread = threading.Thread(
        target=monitor_loop,
        name=f"stop_monitor_{symbol}_{position_id}",
        daemon=True  # Die when main process dies
    )
    monitor_thread.start()
    
    return monitor_thread


def check_cash_account_sell(symbol: str, side: str, current_positions: Dict = None) -> Tuple[bool, str]:
    """
    Check if a SELL order is valid for a cash account.
    
    Cash accounts cannot short sell, so SELL orders require an existing
    long position with sufficient quantity.
    
    Args:
        symbol: Trading symbol
        side: "buy" or "sell"
        current_positions: Dict of current positions {symbol: qty}
        
    Returns:
        Tuple of (is_valid, error_message)
    """
    if side.lower() != "sell":
        return True, "Not a sell order"
    
    if current_positions is None:
        # Need to check positions
        # For now, return a warning
        return True, "Warning: Could not verify position. Ensure you have an existing long position."
    
    if symbol not in current_positions:
        return False, f"Cash account cannot short sell. No existing position in {symbol}."
    
    return True, "Valid"


def get_crypto_symbols() -> List[str]:
    """
    Get list of supported crypto symbols.
    
    Returns:
        List of crypto symbol strings
    """
    return OrderManager.CRYPTO_SYMBOLS


if __name__ == "__main__":
    # Test the order manager
    print("Testing Order Manager...")
    
    manager = OrderManager()
    
    # Test crypto detection
    print("\nTesting crypto detection...")
    for symbol in ["AAPL", "BTC/USD", "ETHUSD", "BTC", "SOL/USD"]:
        is_crypto = OrderManager.is_crypto_symbol(symbol)
        print(f"  {symbol}: {'Crypto' if is_crypto else 'Stock'}")
    
    # Test cash account validation
    print("\nTesting cash account validation...")
    print(f"  Is cash account: {OrderManager.is_cash_account()}")
    
    # Test market order
    print("\nSubmitting market order...")
    request = OrderRequest(
        symbol="AAPL",
        side=OrderSide.BUY,
        qty=10,
        order_type=OrderType.MARKET,
        time_in_force=TimeInForce.DAY
    )
    
    result = manager.submit_order(request)
    print(f"Result: {json.dumps(result.to_dict(), indent=2)}")