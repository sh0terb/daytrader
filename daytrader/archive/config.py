"""
Configuration settings for the day trading bot.
"""
import os
from dotenv import load_dotenv

# Load environment variables
load_dotenv()


def CHECK_API_KEYS():
    """Check if API keys are configured."""
    api_key = os.getenv('ALPACA_API_KEY', '')
    secret_key = os.getenv('ALPACA_SECRET_KEY', '')
    # Return True if keys are set (even if they're test keys)
    return bool(api_key) and bool(secret_key)

# Alpaca API credentials
ALPACA_API_KEY = os.getenv('ALPACA_API_KEY', 'PKTEST_TEST')
ALPACA_SECRET_KEY = os.getenv('ALPACA_SECRET_KEY', 'TEST_SECRET')
ALPACA_BASE_URL = os.getenv('ALPACA_BASE_URL', 'https://paper-api.alpaca.markets')

# Trading parameters
SYMBOLS = ['AAPL', 'MSFT', 'GOOGL', 'AMZN', 'NVDA', 'TSLA', 'META', 'AMD']
TRADE_SYMBOLS = SYMBOLS  # Alias for compatibility
TIMEFRAME = '5Min'  # 5-minute bars
LOOKBACK_PERIOD = 100  # Number of bars to analyze

# Strategy parameters
RSI_OVERSOLD = 30
RSI_OVERBOUGHT = 70
MACD_FAST = 12
MACD_SLOW = 26
MACD_SIGNAL = 9
BB_PERIOD = 20
BB_STD = 2

# Risk management
MAX_POSITIONS = 5
MAX_POSITION_SIZE = 100  # Maximum shares per position
MAX_TRADES_PER_DAY = 20  # Maximum number of trades per day
STOP_LOSS_PERCENT = 2.0  # Stop loss percentage
TAKE_PROFIT_PERCENT = 3.0  # Take profit percentage
MAX_DAILY_LOSS = 500  # Maximum daily loss in dollars
RISK_PER_TRADE = 0.02  # 2% of account per trade
MAX_CAPITAL_DEPLOYMENT = 0.50  # Maximum 50% of capital deployed at once

# Market hours (Eastern Time)
MARKET_OPEN_HOUR = 9
MARKET_OPEN_MINUTE = 30
MARKET_CLOSE_HOUR = 16
MARKET_CLOSE_MINUTE = 0