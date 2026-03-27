#!/usr/bin/env python3
"""
Timezone utilities for daytrader system.
Ensures all timestamps use EST/EDT (America/New_York) for US market hours.
"""

from datetime import datetime
from typing import Optional

def get_est_now() -> datetime:
    """Get current time in EST/EDT (America/New_York timezone)."""
    try:
        import pytz
        return datetime.now(pytz.timezone('America/New_York'))
    except ImportError:
        # Fallback: use local time and assume it's EST
        # This is less accurate but works if pytz isn't installed
        import time
        is_dst = time.localtime().tm_isdst
        offset = -4 if is_dst else -5  # EDT is -4, EST is -5
        from datetime import timezone, timedelta
        tz = timezone(timedelta(hours=offset))
        return datetime.now(tz)

def get_utc_now() -> datetime:
    """Get current time in UTC."""
    return datetime.utcnow()

def is_market_open(check_date: Optional[datetime] = None) -> bool:
    """
    Check if US equity markets are open (9:30 AM - 4:00 PM EST/EDT).

    Args:
        check_date: DateTime to check (defaults to now)

    Returns:
        True if markets are open, False otherwise
    """
    est = check_date if check_date else get_est_now()

    # Markets closed on weekends
    if est.weekday() >= 5:  # Saturday = 5, Sunday = 6
        return False

    # Market hours: 9:30 AM - 4:00 PM EST/EDT
    market_open = est.replace(hour=9, minute=30, second=0, microsecond=0)
    market_close = est.replace(hour=16, minute=0, second=0, microsecond=0)

    return market_open <= est <= market_close

def is_pre_market(check_date: Optional[datetime] = None) -> bool:
    """Check if currently in pre-market hours (4:00 AM - 9:30 AM EST)."""
    est = check_date if check_date else get_est_now()

    if est.weekday() >= 5:
        return False

    pre_market_start = est.replace(hour=4, minute=0, second=0, microsecond=0)
    market_open = est.replace(hour=9, minute=30, second=0, microsecond=0)

    return pre_market_start <= est < market_open

def is_after_hours(check_date: Optional[datetime] = None) -> bool:
    """Check if currently in after-hours (4:00 PM - 8:00 PM EST)."""
    est = check_date if check_date else get_est_now()

    if est.weekday() >= 5:
        return False

    market_close = est.replace(hour=16, minute=0, second=0, microsecond=0)
    after_hours_end = est.replace(hour=20, minute=0, second=0, microsecond=0)

    return market_close <= est < after_hours_end

def get_market_session(check_date: Optional[datetime] = None) -> str:
    """
    Get current market session.

    Returns:
        'pre_market', 'open', 'after_hours', or 'closed'
    """
    est = check_date if check_date else get_est_now()

    if est.weekday() >= 5:
        return 'closed'

    if is_pre_market(est):
        return 'pre_market'
    elif is_market_open(est):
        return 'open'
    elif is_after_hours(est):
        return 'after_hours'
    else:
        return 'closed'

def format_est_timestamp(dt: Optional[datetime] = None, fmt: str = "%Y-%m-%d %H:%M:%S %Z") -> str:
    """Format timestamp in EST/EDT."""
    if dt is None:
        dt = get_est_now()
    return dt.strftime(fmt)

def get_next_market_open() -> datetime:
    """Get datetime of next market open."""
    est = get_est_now()

    # If it's weekend or after hours, find next open
    if est.weekday() >= 5 or est.hour >= 16:
        # Move to next day
        from datetime import timedelta
        days_ahead = 7 - est.weekday() if est.weekday() >= 5 else 1
        next_day = est + timedelta(days=days_ahead)
        return next_day.replace(hour=9, minute=30, second=0, microsecond=0)
    elif est.hour < 9 or (est.hour == 9 and est.minute < 30):
        # Same day, before open
        return est.replace(hour=9, minute=30, second=0, microsecond=0)
    else:
        # Market is open, return now
        return est

if __name__ == "__main__":
    # Test the functions
    print(f"Current EST: {format_est_timestamp()}")
    print(f"Market session: {get_market_session()}")
    print(f"Is market open: {is_market_open()}")
    print(f"Is pre-market: {is_pre_market()}")
    print(f"Is after-hours: {is_after_hours()}")
    print(f"Next market open: {format_est_timestamp(get_next_market_open())}")