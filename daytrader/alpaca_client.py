import os
import logging
from typing import Dict, List, Optional, Any
from datetime import datetime, timedelta
import requests
from dotenv import load_dotenv

# Load environment variables from the directory where this file is located
dotenv_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), '.env')
load_dotenv(dotenv_path=dotenv_path)

class AlpacaClient:
    def __init__(self):
        self.api_key = os.getenv('APCA_API_KEY_ID')
        self.secret_key = os.getenv('APCA_API_SECRET_KEY')
        self.base_url = 'https://paper-api.alpaca.markets/v2'
        
        if not self.api_key or not self.secret_key:
            raise ValueError("Alpaca API credentials not found in environment variables")
        
        self.headers = {
            'APCA-API-KEY-ID': self.api_key,
            'APCA-API-SECRET-KEY': self.secret_key
        }
        
        self.logger = logging.getLogger(__name__)
        
    def get_account(self) -> Dict[str, Any]:
        """Get account information"""
        try:
            response = requests.get(f'{self.base_url}/account', headers=self.headers)
            response.raise_for_status()
            return response.json()
        except Exception as e:
            self.logger.error(f"Error getting account info: {e}")
            raise
    
    def get_positions(self) -> List[Dict[str, Any]]:
        """Get current positions"""
        try:
            response = requests.get(f'{self.base_url}/positions', headers=self.headers)
            response.raise_for_status()
            return response.json()
        except Exception as e:
            self.logger.error(f"Error getting positions: {e}")
            raise
    
    def get_position(self, symbol: str) -> Optional[Dict[str, Any]]:
        """Get specific position for a symbol"""
        try:
            response = requests.get(f'{self.base_url}/positions/{symbol}', headers=self.headers)
            if response.status_code == 404:
                return None
            response.raise_for_status()
            return response.json()
        except Exception as e:
            self.logger.error(f"Error getting position for {symbol}: {e}")
            raise
    
    def get_asset(self, symbol: str) -> Dict[str, Any]:
        """Get asset information"""
        try:
            response = requests.get(f'{self.base_url}/assets/{symbol}', headers=self.headers)
            response.raise_for_status()
            return response.json()
        except Exception as e:
            self.logger.error(f"Error getting asset info for {symbol}: {e}")
            raise
    
    def get_bars(self, symbol: str, timeframe: str = '1Min', 
                 start: Optional[datetime] = None, 
                 end: Optional[datetime] = None,
                 limit: int = 100) -> List[Dict[str, Any]]:
        """Get historical bars for a symbol"""
        try:
            params = {
                'symbols': symbol,
                'timeframe': timeframe,
                'limit': limit
            }
            
            if start:
                params['start'] = start.isoformat()
            if end:
                params['end'] = end.isoformat()
            
            response = requests.get(f'{self.base_url}/bars', headers=self.headers, params=params)
            response.raise_for_status()
            data = response.json()
            
            # Return bars for the requested symbol
            return data.get('bars', {}).get(symbol, [])
        except Exception as e:
            self.logger.error(f"Error getting bars for {symbol}: {e}")
            raise
    
    def get_latest_quote(self, symbol: str) -> Dict[str, Any]:
        """Get latest quote for a symbol"""
        try:
            response = requests.get(f'{self.base_url}/quotes/latest?symbols={symbol}', 
                                   headers=self.headers)
            response.raise_for_status()
            data = response.json()
            return data.get('quotes', {}).get(symbol, {})
        except Exception as e:
            self.logger.error(f"Error getting latest quote for {symbol}: {e}")
            raise
    
    def get_latest_trade(self, symbol: str) -> Dict[str, Any]:
        """Get latest trade for a symbol"""
        try:
            response = requests.get(f'{self.base_url}/trades/latest?symbols={symbol}', 
                                   headers=self.headers)
            response.raise_for_status()
            data = response.json()
            return data.get('trades', {}).get(symbol, {})
        except Exception as e:
            self.logger.error(f"Error getting latest trade for {symbol}: {e}")
            raise
    
    def place_order(self, symbol: str, qty: float, side: str, 
                   order_type: str = 'market', time_in_force: str = 'day',
                   limit_price: Optional[float] = None,
                   stop_price: Optional[float] = None,
                   trail_price: Optional[float] = None,
                   trail_percent: Optional[float] = None) -> Dict[str, Any]:
        """Place an order"""
        try:
            data = {
                'symbol': symbol,
                'qty': qty,
                'side': side,
                'type': order_type,
                'time_in_force': time_in_force
            }
            
            # Add optional parameters
            if limit_price:
                data['limit_price'] = limit_price
            if stop_price:
                data['stop_price'] = stop_price
            if trail_price:
                data['trail_price'] = trail_price
            if trail_percent:
                data['trail_percent'] = trail_percent
            
            response = requests.post(f'{self.base_url}/orders', 
                                   headers=self.headers, 
                                   json=data)
            response.raise_for_status()
            return response.json()
        except Exception as e:
            self.logger.error(f"Error placing order for {symbol}: {e}")
            raise
    
    def get_orders(self, status: str = 'open', limit: int = 50) -> List[Dict[str, Any]]:
        """Get orders"""
        try:
            params = {
                'status': status,
                'limit': limit
            }
            response = requests.get(f'{self.base_url}/orders', 
                                  headers=self.headers, 
                                  params=params)
            response.raise_for_status()
            return response.json()
        except Exception as e:
            self.logger.error(f"Error getting orders: {e}")
            raise
    
    def get_order(self, order_id: str) -> Dict[str, Any]:
        """Get specific order"""
        try:
            response = requests.get(f'{self.base_url}/orders/{order_id}', 
                                  headers=self.headers)
            response.raise_for_status()
            return response.json()
        except Exception as e:
            self.logger.error(f"Error getting order {order_id}: {e}")
            raise
    
    def cancel_order(self, order_id: str) -> None:
        """Cancel an order"""
        try:
            response = requests.delete(f'{self.base_url}/orders/{order_id}', 
                                     headers=self.headers)
            response.raise_for_status()
        except Exception as e:
            self.logger.error(f"Error canceling order {order_id}: {e}")
            raise
    
    def cancel_all_orders(self) -> None:
        """Cancel all orders"""
        try:
            response = requests.delete(f'{self.base_url}/orders', 
                                     headers=self.headers)
            response.raise_for_status()
        except Exception as e:
            self.logger.error(f"Error canceling all orders: {e}")
            raise
    
    def get_portfolio_history(self, period: str = '1M', timeframe: str = '1D') -> Dict[str, Any]:
        """Get portfolio history"""
        try:
            params = {
                'period': period,
                'timeframe': timeframe
            }
            response = requests.get(f'{self.base_url}/account/portfolio/history', 
                                  headers=self.headers, 
                                  params=params)
            response.raise_for_status()
            return response.json()
        except Exception as e:
            self.logger.error(f"Error getting portfolio history: {e}")
            raise
    
    def get_clock(self) -> Dict[str, Any]:
        """Get market clock"""
        try:
            response = requests.get(f'{self.base_url}/clock', headers=self.headers)
            response.raise_for_status()
            return response.json()
        except Exception as e:
            self.logger.error(f"Error getting market clock: {e}")
            raise
    
    def get_calendar(self, start: Optional[str] = None, end: Optional[str] = None) -> List[Dict[str, Any]]:
        """Get market calendar"""
        try:
            params = {}
            if start:
                params['start'] = start
            if end:
                params['end'] = end
                
            response = requests.get(f'{self.base_url}/calendar', 
                                  headers=self.headers, 
                                  params=params)
            response.raise_for_status()
            return response.json()
        except Exception as e:
            self.logger.error(f"Error getting market calendar: {e}")
            raise