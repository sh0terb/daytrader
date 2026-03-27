#!/usr/bin/env python3
"""
DayTrader Researcher - Pre-market Screener

Identifies top gainers, losers, and volume spikes in pre-market trading.
"""

import requests
import json
import os
from datetime import datetime
from typing import List, Dict, Any, Optional

class PreMarketScreener:
    """Screens for pre-market movers and volume spikes."""
    
    def __init__(self):
        """Initialize the screener."""
        # For now, we'll use Yahoo Finance as the data source
        # In production, this could integrate with multiple sources
        self.base_url = "https://query1.finance.yahoo.com/v7/finance"
        self.headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
        }
        self.session = requests.Session()
        self.session.headers.update(self.headers)
    
    def _make_request(self, endpoint: str, params: Dict = None) -> Optional[Dict]:
        """Make API request to Yahoo Finance."""
        try:
            url = f"{self.base_url}/{endpoint}"
            response = self.session.get(url, params=params or {}, timeout=10)
            response.raise_for_status()
            return response.json()
        except requests.RequestException as e:
            print(f"API request error: {e}")
            return None
        except json.JSONDecodeError as e:
            print(f"JSON decode error: {e}")
            return None
    
    def get_gainers(self, limit: int = 20) -> List[Dict[str, Any]]:
        """
        Get top pre-market gainers.
        
        Args:
            limit: Maximum number of gainers to return
            
        Returns:
            List of gaining stocks with details
        """
        gainers = []
        
        try:
            # Use Yahoo Finance screener for gainers
            params = {
                'symbols': 'GDX,GLD,^GSPC,^DJI,^IXIC',
                'fields': 'regularMarketPrice,regularMarketChange,regularMarketChangePercent,preMarketPrice,preMarketChange,preMarketChangePercent,regularMarketVolume,regularMarketDayHigh,regularMarketDayLow,marketCap'
            }
            
            data = self._make_request('quote', params)
            
            if data and 'quoteResponse' in data:
                quotes = data['quoteResponse'].get('result', [])
                
                for quote in quotes:
                    try:
                        # Check if it has pre-market data
                        if 'preMarketChangePercent' in quote and quote['preMarketChangePercent']:
                            change_pct = quote['preMarketChangePercent']
                            
                            if change_pct > 0:  # Only gainers
                                gainer = {
                                    'symbol': quote.get('symbol', ''),
                                    'name': quote.get('shortName', quote.get('longName', quote.get('symbol', ''))),
                                    'pre_market_price': quote.get('preMarketPrice', quote.get('regularMarketPrice', 0)),
                                    'pre_market_change': quote.get('preMarketChange', 0),
                                    'pre_market_change_percent': change_pct,
                                    'regular_market_price': quote.get('regularMarketPrice', 0),
                                    'volume': quote.get('regularMarketVolume', 0),
                                    'market_cap': quote.get('marketCap', 0),
                                    'day_high': quote.get('regularMarketDayHigh', 0),
                                    'day_low': quote.get('regularMarketDayLow', 0),
                                    'source': 'Yahoo Finance'
                                }
                                gainers.append(gainer)
                    
                    except Exception as e:
                        print(f"Error parsing quote: {e}")
                        continue
                
                # Sort by pre-market change percentage
                gainers.sort(key=lambda x: x['pre_market_change_percent'], reverse=True)
        
        except Exception as e:
            print(f"Error getting gainers: {e}")
        
        return gainers[:limit]
    
    def get_losers(self, limit: int = 20) -> List[Dict[str, Any]]:
        """
        Get top pre-market losers.
        
        Args:
            limit: Maximum number of losers to return
            
        Returns:
            List of losing stocks with details
        """
        losers = []
        
        try:
            # Similar to gainers but filter for negative changes
            params = {
                'symbols': 'GDX,GLD,^GSPC,^DJI,^IXIC',
                'fields': 'regularMarketPrice,regularMarketChange,regularMarketChangePercent,preMarketPrice,preMarketChange,preMarketChangePercent,regularMarketVolume,regularMarketDayHigh,regularMarketDayLow,marketCap'
            }
            
            data = self._make_request('quote', params)
            
            if data and 'quoteResponse' in data:
                quotes = data['quoteResponse'].get('result', [])
                
                for quote in quotes:
                    try:
                        # Check if it has pre-market data
                        if 'preMarketChangePercent' in quote and quote['preMarketChangePercent']:
                            change_pct = quote['preMarketChangePercent']
                            
                            if change_pct < 0:  # Only losers
                                loser = {
                                    'symbol': quote.get('symbol', ''),
                                    'name': quote.get('shortName', quote.get('longName', quote.get('symbol', ''))),
                                    'pre_market_price': quote.get('preMarketPrice', quote.get('regularMarketPrice', 0)),
                                    'pre_market_change': quote.get('preMarketChange', 0),
                                    'pre_market_change_percent': change_pct,
                                    'regular_market_price': quote.get('regularMarketPrice', 0),
                                    'volume': quote.get('regularMarketVolume', 0),
                                    'market_cap': quote.get('marketCap', 0),
                                    'day_high': quote.get('regularMarketDayHigh', 0),
                                    'day_low': quote.get('regularMarketDayLow', 0),
                                    'source': 'Yahoo Finance'
                                }
                                losers.append(loser)
                    
                    except Exception as e:
                        print(f"Error parsing quote: {e}")
                        continue
                
                # Sort by pre-market change percentage (most negative first)
                losers.sort(key=lambda x: x['pre_market_change_percent'])
        
        except Exception as e:
            print(f"Error getting losers: {e}")
        
        return losers[:limit]
    
    def get_volume_spikes(self, threshold: float = 3.0, limit: int = 20) -> List[Dict[str, Any]]:
        """
        Identify stocks with unusual volume spikes.
        
        Args:
            threshold: Volume multiplier vs. average (e.g., 3.0 = 3x average)
            limit: Maximum number of spikes to return
            
        Returns:
            List of stocks with volume spikes
        """
        spikes = []
        
        try:
            # This would ideally use a more sophisticated approach
            # For now, we'll identify stocks with high absolute volume
            params = {
                'symbols': 'AAPL,MSFT,GOOGL,TSLA,AMZN,META,NFLX,NVDA',
                'fields': 'regularMarketPrice,regularMarketVolume,averageDailyVolume3Month,regularMarketChangePercent'
            }
            
            data = self._make_request('quote', params)
            
            if data and 'quoteResponse' in data:
                quotes = data['quoteResponse'].get('result', [])
                
                for quote in quotes:
                    try:
                        current_volume = quote.get('regularMarketVolume', 0)
                        avg_volume = quote.get('averageDailyVolume3Month', 0)
                        
                        if avg_volume > 0 and current_volume > 0:
                            volume_ratio = current_volume / avg_volume
                            
                            if volume_ratio >= threshold:
                                spike = {
                                    'symbol': quote.get('symbol', ''),
                                    'name': quote.get('shortName', quote.get('longName', quote.get('symbol', ''))),
                                    'current_volume': current_volume,
                                    'average_volume': avg_volume,
                                    'volume_ratio': volume_ratio,
                                    'price_change_percent': quote.get('regularMarketChangePercent', 0),
                                    'source': 'Yahoo Finance'
                                }
                                spikes.append(spike)
                    
                    except Exception as e:
                        print(f"Error parsing volume data: {e}")
                        continue
                
                # Sort by volume ratio (highest first)
                spikes.sort(key=lambda x: x['volume_ratio'], reverse=True)
        
        except Exception as e:
            print(f"Error getting volume spikes: {e}")
        
        return spikes[:limit]
    
    def get_pre_market_gappers(self, min_gap: float = 2.0, limit: int = 20) -> List[Dict[str, Any]]:
        """
        Find stocks with significant gaps between close and pre-market price.
        
        Args:
            min_gap: Minimum gap percentage (e.g., 2.0 = 2% gap)
            limit: Maximum number of gappers to return
            
        Returns:
            List of stocks with significant gaps
        """
        gappers = []
        
        try:
            params = {
                'symbols': 'AAPL,MSFT,GOOGL,TSLA,AMZN,META,NFLX,NVDA',
                'fields': 'regularMarketPrice,regularMarketPreviousClose,preMarketPrice,regularMarketChangePercent'
            }
            
            data = self._make_request('quote', params)
            
            if data and 'quoteResponse' in data:
                quotes = data['quoteResponse'].get('result', [])
                
                for quote in quotes:
                    try:
                        prev_close = quote.get('regularMarketPreviousClose', 0)
                        pre_market = quote.get('preMarketPrice', 0)
                        
                        if prev_close > 0 and pre_market > 0:
                            gap_percent = ((pre_market - prev_close) / prev_close) * 100
                            
                            if abs(gap_percent) >= min_gap:
                                gapper = {
                                    'symbol': quote.get('symbol', ''),
                                    'name': quote.get('shortName', quote.get('longName', quote.get('symbol', ''))),
                                    'previous_close': prev_close,
                                    'pre_market_price': pre_market,
                                    'gap_percent': gap_percent,
                                    'gap_type': 'up' if gap_percent > 0 else 'down',
                                    'source': 'Yahoo Finance'
                                }
                                gappers.append(gapper)
                    
                    except Exception as e:
                        print(f"Error parsing gap data: {e}")
                        continue
                
                # Sort by absolute gap size (largest first)
                gappers.sort(key=lambda x: abs(x['gap_percent']), reverse=True)
        
        except Exception as e:
            print(f"Error getting gappers: {e}")
        
        return gappers[:limit]
    
    def get_comprehensive_screener(self, limit: int = 50) -> Dict[str, List[Dict[str, Any]]]:
        """
        Run comprehensive pre-market screen.
        
        Args:
            limit: Maximum number of results per category
            
        Returns:
            Dictionary with all screening results
        """
        print("Running comprehensive pre-market screen...")
        
        results = {
            'gainers': self.get_gainers(limit),
            'losers': self.get_losers(limit),
            'volume_spikes': self.get_volume_spikes(limit=limit),
            'gappers': self.get_pre_market_gappers(limit=limit),
            'timestamp': datetime.now().isoformat()
        }
        
        # Summary statistics
        results['summary'] = {
            'total_gainers': len(results['gainers']),
            'total_losers': len(results['losers']),
            'total_volume_spikes': len(results['volume_spikes']),
            'total_gappers': len(results['gappers']),
            'most_active_symbol': None,
            'highest_gainer': results['gainers'][0] if results['gainers'] else None,
            'biggest_loser': results['losers'][0] if results['losers'] else None,
            'largest_gap': results['gappers'][0] if results['gappers'] else None
        }
        
        # Find most active by volume
        all_volume = []
        all_volume.extend(results['gainers'])
        all_volume.extend(results['losers'])
        if all_volume:
            most_active = max(all_volume, key=lambda x: x.get('volume', 0))
            results['summary']['most_active_symbol'] = most_active
        
        print(f"Screen complete: {results['summary']['total_gainers']} gainers, {results['summary']['total_losers']} losers, {results['summary']['total_volume_spikes']} volume spikes, {results['summary']['total_gappers']} gappers")
        
        return results


# Alias for backwards compatibility
StockScreener = PreMarketScreener


def main():
    """Example usage of the pre-market screener."""
    screener = PreMarketScreener()
    
    # Run comprehensive screen
    print("\n=== Running Pre-Market Screener ===")
    results = screener.get_comprehensive_screener(limit=10)
    
    # Display results
    print(f"\n📈 Top 5 Gainers:")
    for i, gainer in enumerate(results['gainers'][:5], 1):
        print(f"{i}. {gainer['symbol']} - {gainer['pre_market_change_percent']:.2f}%")
    
    print(f"\n📉 Top 5 Losers:")
    for i, loser in enumerate(results['losers'][:5], 1):
        print(f"{i}. {loser['symbol']} - {loser['pre_market_change_percent']:.2f}%")
    
    print(f"\n🔊 Top 5 Volume Spikes:")
    for i, spike in enumerate(results['volume_spikes'][:5], 1):
        print(f"{i}. {spike['symbol']} - {spike['volume_ratio']:.1f}x average")
    
    print(f"\n📊 Top 5 Gappers:")
    for i, gapper in enumerate(results['gappers'][:5], 1):
        print(f"{i}. {gapper['symbol']} - {gapper['gap_percent']:.2f}% {gapper['gap_type']}")


if __name__ == "__main__":
    main()