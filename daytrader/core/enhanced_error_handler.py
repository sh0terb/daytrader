"""
Enhanced error handler with adaptive rate limiting and exchange-specific recovery
"""
import asyncio
import time
import logging
from typing import Dict, Any, Optional, Tuple
from functools import wraps
from dataclasses import dataclass
import ccxt

@dataclass
class ExchangeLimits:
    """Rate limits for different exchanges"""
    requests_per_second: float
    burst_tolerance: int
    retry_delays: Tuple[float, ...]

EXCHANGE_LIMITS = {
    'binance': ExchangeLimits(
        requests_per_second=6,  # Weighted limit
        burst_tolerance=5,
        retry_delays=(1, 2, 5, 10, 30)
    ),
    'kraken': ExchangeLimits(
        requests_per_second=0.5,  # Very strict
        burst_tolerance=2,
        retry_delays=(2, 5, 15, 30, 60)
    ),
    'coinbasepro': ExchangeLimits(
        requests_per_second=3,
        burst_tolerance=3,
        retry_delays=(1, 3, 10, 30)
    )
}

class AdaptiveRateLimiter:
    """Adaptive rate limiter that adjusts to exchange limits"""
    
    def __init__(self, exchange_name: str):
        self.exchange_name = exchange_name.lower()
        self.limits = EXCHANGE_LIMITS.get(self.exchange_name, ExchangeLimits(
            requests_per_second=2,
            burst_tolerance=3,
            retry_delays=(1, 2, 5, 10)
        ))
        
        self.request_times = []
        self.lock = asyncio.Lock()
        self.consecutive_errors = 0
        
    async def acquire(self):
        """Acquire permission to make a request"""
        async with self.lock:
            now = time.time()
            
            # Clean old requests
            self.request_times = [t for t in self.request_times 
                                if now - t < 60]  # Keep last 60 seconds
            
            # Check if we're approaching limits
            recent_requests = len([t for t in self.request_times 
                                 if now - t < 1])  # Last second
            
            if recent_requests >= self.limits.requests_per_second:
                wait_time = 1.0 / self.limits.requests_per_second
                logging.warning(f"Rate limit approaching for {self.exchange_name}, "
                              f"waiting {wait_time:.2f}s")
                await asyncio.sleep(wait_time)
            
            # Add jitter to prevent synchronized requests
            jitter = (hash(f"{self.exchange_name}{now}") % 100) / 1000.0  # 0-100ms
            await asyncio.sleep(jitter)
            
            self.request_times.append(time.time())
    
    def record_error(self):
        """Record an error and adjust behavior"""
        self.consecutive_errors += 1
        
    def record_success(self):
        """Record a successful request"""
        self.consecutive_errors = 0
    
    def get_retry_delay(self, attempt: int) -> float:
        """Get retry delay with exponential backoff"""
        if attempt < len(self.limits.retry_delays):
            base_delay = self.limits.retry_delays[attempt]
        else:
            base_delay = self.limits.retry_delays[-1] * (2 ** (attempt - len(self.limits.retry_delays) + 1))
        
        # Add jitter
        jitter = (hash(f"retry{attempt}{time.time()}") % 50) / 100.0  # 0-500ms
        return base_delay + jitter

class TradingErrorHandler:
    def __init__(self):
        self.rate_limiters: Dict[str, AdaptiveRateLimiter] = {}
        self.exchange_health: Dict[str, Dict[str, Any]] = {}
        
    def get_rate_limiter(self, exchange_name: str) -> AdaptiveRateLimiter:
        """Get or create rate limiter for exchange"""
        if exchange_name not in self.rate_limiters:
            self.rate_limiters[exchange_name] = AdaptiveRateLimiter(exchange_name)
        return self.rate_limiters[exchange_name]
    
    def update_exchange_health(self, exchange_name: str, error_type: str, recovered: bool = False):
        """Track exchange health status"""
        if exchange_name not in self.exchange_health:
            self.exchange_health[exchange_name] = {
                'consecutive_errors': 0,
                'last_error_time': None,
                'error_types': set(),
                'is_healthy': True
            }
        
        health = self.exchange_health[exchange_name]
        if recovered:
            health['consecutive_errors'] = 0
            health['is_healthy'] = True
        else:
            health['consecutive_errors'] += 1
            health['last_error_time'] = time.time()
            health['error_types'].add(error_type)
            
            # Mark as unhealthy after too many errors
            if health['consecutive_errors'] >= 5:
                health['is_healthy'] = False
    
    def is_exchange_healthy(self, exchange_name: str) -> bool:
        """Check if exchange is healthy"""
        if exchange_name not in self.exchange_health:
            return True
        return self.exchange_health[exchange_name]['is_healthy']
    
    async def handle_exchange_error(self, exchange_name: str, error: Exception, 
                                   context: Dict[str, Any]) -> Dict[str, Any]:
        """Handle exchange-specific errors with adaptive recovery"""
        error_type = self._classify_error(error)
        rate_limiter = self.get_rate_limiter(exchange_name)
        
        # Record the error
        rate_limiter.record_error()
        self.update_exchange_health(exchange_name, error_type, recovered=False)
        
        # Classify error and determine recovery strategy
        if error_type == 'rate_limit':
            return await self._handle_rate_limit(exchange_name, error, context, rate_limiter)
        elif error_type == 'insufficient_funds':
            return await self._handle_insufficient_funds(exchange_name, error, context)
        elif error_type == 'network':
            return await self._handle_network_error(exchange_name, error, context, rate_limiter)
        elif error_type == 'exchange_unavailable':
            return await self._handle_exchange_unavailable(exchange_name, error, context)
        else:
            return await self._handle_generic_error(exchange_name, error, context, rate_limiter)
    
    def _classify_error(self, error: Exception) -> str:
        """Classify error type for appropriate handling"""
        error_msg = str(error).lower()
        
        if any(term in error_msg for term in ['rate limit', 'too many requests', 'eapi:ratelimit']):
            return 'rate_limit'
        elif any(term in error_msg for term in ['insufficient funds', 'balance', 'not enough']):
            return 'insufficient_funds'
        elif any(term in error_msg for term in ['timeout', 'connection', 'network', 'econn']):
            return 'network'
        elif any(term in error_msg for term in ['exchange busy', 'maintenance', 'unavailable']):
            return 'exchange_unavailable'
        elif isinstance(error, ccxt.NetworkError):
            return 'network'
        elif isinstance(error, ccxt.ExchangeNotAvailable):
            return 'exchange_unavailable'
        elif isinstance(error, ccxt.InsufficientFunds):
            return 'insufficient_funds'
        elif isinstance(error, ccxt.RateLimitExceeded):
            return 'rate_limit'
        else:
            return 'generic'
    
    async def _handle_rate_limit(self, exchange_name: str, error: Exception, 
                                context: Dict[str, Any], rate_limiter: AdaptiveRateLimiter) -> Dict[str, Any]:
        """Handle rate limiting with exponential backoff"""
        attempt = context.get('attempt', 0)
        max_attempts = context.get('max_attempts', 5)
        
        if attempt >= max_attempts:
            logging.error(f"Max retries reached for rate limit on {exchange_name}")
            return {'action': 'fail', 'retry': False, 'error': str(error)}
        
        delay = rate_limiter.get_retry_delay(attempt)
        logging.warning(f"Rate limited on {exchange_name}, waiting {delay:.2f}s "
                       f"(attempt {attempt + 1}/{max_attempts})")
        
        await asyncio.sleep(delay)
        
        return {
            'action': 'retry',
            'retry': True,
            'delay': delay,
            'attempt': attempt + 1
        }
    
    async def _handle_insufficient_funds(self, exchange_name: str, error: Exception, 
                                        context: Dict[str, Any]) -> Dict[str, Any]:
        """Handle insufficient funds with balance verification"""
        symbol = context.get('symbol', 'unknown')
        side = context.get('side', 'unknown')
        amount = context.get('amount', 0)
        
        logging.error(f"Insufficient funds on {exchange_name} for {side} {amount} {symbol}: {error}")
        
        # In paper trading, this might be a simulation issue
        if context.get('paper_trading', False):
            logging.warning("Insufficient funds in paper trading mode - checking balance sync")
            return {
                'action': 'retry_with_balance_check',
                'retry': True,
                'delay': 1.0,
                'verify_balance': True
            }
        
        # In live trading, reduce position size and retry once
        if context.get('attempt', 0) == 0:
            return {
                'action': 'retry_with_reduced_size',
                'retry': True,
                'reduce_by': 0.2,  # Reduce by 20%
                'delay': 0.5,
                'attempt': 1
            }
        
        return {'action': 'skip', 'retry': False, 'error': str(error)}
    
    async def _handle_network_error(self, exchange_name: str, error: Exception, 
                                   context: Dict[str, Any], rate_limiter: AdaptiveRateLimiter) -> Dict[str, Any]:
        """Handle network errors with exponential backoff"""
        attempt = context.get('attempt', 0)
        max_attempts = context.get('max_attempts', 3)
        
        if attempt >= max_attempts:
            logging.error(f"Max retries reached for network error on {exchange_name}")
            return {'action': 'fail', 'retry': False, 'error': str(error)}
        
        delay = rate_limiter.get_retry_delay(attempt) * 2  # Network errors need longer delays
        logging.warning(f"Network error on {exchange_name}: {error}, "
                       f"retrying in {delay:.2f}s (attempt {attempt + 1}/{max_attempts})")
        
        await asyncio.sleep(delay)
        
        return {
            'action': 'retry',
            'retry': True,
            'delay': delay,
            'attempt': attempt + 1
        }
    
    async def _handle_exchange_unavailable(self, exchange_name: str, error: Exception, 
                                          context: Dict[str, Any]) -> Dict[str, Any]:
        """Handle exchange maintenance/unavailability"""
        logging.error(f"Exchange {exchange_name} unavailable: {error}")
        
        # Wait longer for exchange issues
        await asyncio.sleep(60)
        
        return {
            'action': 'retry',
            'retry': True,
            'delay': 60,
            'check_health': True
        }
    
    async def _handle_generic_error(self, exchange_name: str, error: Exception, 
                                   context: Dict[str, Any], rate_limiter: AdaptiveRateLimiter) -> Dict[str, Any]:
        """Handle generic errors"""
        attempt = context.get('attempt', 0)
        max_attempts = context.get('max_attempts', 2)
        
        if attempt >= max_attempts:
            logging.error(f"Max retries reached for generic error on {exchange_name}: {error}")
            return {'action': 'fail', 'retry': False, 'error': str(error)}
        
        delay = rate_limiter.get_retry_delays(attempt) if hasattr(rate_limiter, 'get_retry_delays') else 2 ** attempt
        logging.warning(f"Generic error on {exchange_name}: {error}, "
                       f"retrying in {delay:.2f}s (attempt {attempt + 1}/{max_attempts})")
        
        await asyncio.sleep(delay)
        
        return {
            'action': 'retry',
            'retry': True,
            'delay': delay,
            'attempt': attempt + 1
        }

# Global error handler instance
error_handler = TradingErrorHandler()

def with_error_handler(exchange_name: str, **handler_kwargs):
    """Decorator to add error handling to exchange methods"""
    def decorator(func):
        @wraps(func)
        async def wrapper(*args, **kwargs):
            context = {
                'exchange': exchange_name,
                'attempt': 0,
                'max_attempts': handler_kwargs.get('max_attempts', 3),
                **kwargs
            }
            
            rate_limiter = error_handler.get_rate_limiter(exchange_name)
            
            while context['attempt'] < context['max_attempts']:
                try:
                    # Acquire rate limit token
                    await rate_limiter.acquire()
                    
                    # Check exchange health
                    if not error_handler.is_exchange_healthy(exchange_name):
                        logging.warning(f"Exchange {exchange_name} marked as unhealthy, waiting...")
                        await asyncio.sleep(30)
                        continue
                    
                    # Execute the function
                    result = await func(*args, **kwargs)
                    
                    # Record success
                    rate_limiter.record_success()
                    error_handler.update_exchange_health(exchange_name, '', recovered=True)
                    
                    return result
                    
                except Exception as e:
                    # Handle the error
                    error_result = await error_handler.handle_exchange_error(
                        exchange_name, e, context
                    )
                    
                    if not error_result['retry']:
                        raise Exception(f"{exchange_name} error: {error_result.get('error', 'Unknown error')}")
                    
                    # Update context for next attempt
                    context['attempt'] = error_result.get('attempt', context['attempt'] + 1)
                    context['paper_trading'] = kwargs.get('paper_trading', False)
                    
                    # Wait before retry
                    delay = error_result.get('delay', 1.0)
                    await asyncio.sleep(delay)
            
            # Max attempts reached
            raise Exception(f"Max retries reached for {exchange_name}")
        
        return wrapper
    return decorator