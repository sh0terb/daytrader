#!/usr/bin/env python3
"""
NYS CPLR Deadline Calculator
Calculates common New York civil litigation deadlines, accounting for 
weekends, holidays (basic), and mailing rules (CPLR 2103(b)(2)).
"""

import argparse
from datetime import datetime, timedelta

# Simplified list of static NY/Federal holidays (would need dynamic logic for real use)
NY_HOLIDAYS_MMDD = [
    "01-01", # New Years
    "06-19", # Juneteenth
    "07-04", # Independence Day
    "11-11", # Veterans Day
    "12-25"  # Christmas
    # Floating holidays like Thanksgiving, Labor Day are skipped in this basic version
]

def is_weekend_or_holiday(date: datetime) -> bool:
    """Check if date is a Saturday, Sunday, or static NY holiday."""
    if date.weekday() >= 5: # 5=Sat, 6=Sun
        return True
    
    mmdd = date.strftime("%m-%d")
    if mmdd in NY_HOLIDAYS_MMDD:
        return True
        
    return False

def get_next_business_day(date: datetime) -> datetime:
    """Advance to the next business day if landing on a weekend/holiday."""
    while is_weekend_or_holiday(date):
        date += timedelta(days=1)
    return date

def calculate_deadline(start_date: str, days: int, add_mailing: bool = False) -> str:
    """
    Compute deadline.
    Under Gen. Const. Law § 25-a, if a deadline falls on a weekend/holiday, 
    it rolls to the next business day.
    CPLR 2103(b)(2) adds 5 days if served by mail within state.
    """
    try:
        dt = datetime.strptime(start_date, "%Y-%m-%d")
    except ValueError:
        return "Error: Start date must be YYYY-MM-DD"

    target = dt + timedelta(days=days)
    
    # Add mailing days if requested
    if add_mailing:
        target += timedelta(days=5)
        
    # Roll to next business day
    final_dt = get_next_business_day(target)
    
    return final_dt.strftime("%Y-%m-%d")

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="NYS CPLR Deadline Calculator")
    parser.add_argument("start_date", help="YYYY-MM-DD format")
    parser.add_argument("days", type=int, help="Number of days")
    parser.add_argument("--mail", action="store_true", help="Add 5 days for CPLR 2103(b) mailing")
    
    args = parser.parse_args()
    
    result = calculate_deadline(args.start_date, args.days, args.mail)
    print(f"Start: {args.start_date}")
    print(f"Days:  {args.days}{' (+ 5 for mail)' if args.mail else ''}")
    print(f"--> Deadline: {result}")
