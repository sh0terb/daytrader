#!/usr/bin/env python3
"""
NYS Statute Cache
Uses Redis to cache frequently accessed statutes (e.g., CPLR, PEN, CPL) 
to avoid repeated ChromaDB/embedding lookups.
"""

import redis
import json
import argparse
import requests
from typing import Optional

# Configuration
REDIS_HOST = "localhost"
REDIS_PORT = 6379
HOT_PREFIX = "statute:hot:"
CACHE_TTL = 7 * 24 * 60 * 60  # 7 days for hot statutes
API_URL = "http://localhost:8095/legal/statute"

class StatuteCache:
    def __init__(self, host=REDIS_HOST, port=REDIS_PORT):
        self.r = redis.Redis(host=host, port=port, decode_responses=True)
        # Test connection gracefully
        try:
            self.r.ping()
            self.connected = True
        except redis.ConnectionError:
            print("Warning: Redis not reachable. Caching disabled.")
            self.connected = False

    def _make_key(self, law_code: str, section: str) -> str:
        return f"{HOT_PREFIX}{law_code.upper()}:{section}"

    def get_statute(self, law_code: str, section: str) -> Optional[dict]:
        """Try to fetch from cache, otherwise hit the search API and cache it."""
        if not self.connected:
            return self._fetch_from_api(law_code, section)
            
        key = self._make_key(law_code, section)
        cached = self.r.get(key)
        
        if cached:
            print(f"✓ Cache hit for {law_code} {section}")
            return json.loads(cached)
            
        # Cache miss
        print(f"✗ Cache miss for {law_code} {section}, fetching from API...")
        data = self._fetch_from_api(law_code, section)
        
        if data:
            self.r.setex(key, CACHE_TTL, json.dumps(data))
            
        return data
        
    def _fetch_from_api(self, law_code: str, section: str) -> Optional[dict]:
        try:
            r = requests.get(f"{API_URL}/{law_code}/{section}", timeout=5)
            r.raise_for_status()
            return r.json()
        except Exception as e:
            print(f"API Error for {law_code} {section}: {e}")
            return None

    def preload_hot_statutes(self):
        """Preload commonly used statutes if known."""
        # e.g., CPLR 3211, 3212
        hot_list = [
            ("CPLR", "3211"),
            ("CPLR", "3212"),
            ("CPL", "190.15") # The one we indexed in the test
        ]
        
        print("Preloading hot statutes...")
        for code, sec in hot_list:
            self.get_statute(code, sec)
        print("Done preloading.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--get", nargs=2, metavar=('CODE', 'SECTION'), help="Get a statute (e.g. CPLR 3212)")
    parser.add_argument("--preload", action="store_true", help="Preload common NY statutes")
    args = parser.parse_args()
    
    cache = StatuteCache()
    
    if args.get:
        code, sec = args.get
        data = cache.get_statute(code, sec)
        if data:
            print(f"\nTitle: {data.get('title')}")
            print(f"Text Preview: {data.get('text', '')[:150]}...")
        else:
            print("Not found.")
            
    if args.preload:
        cache.preload_hot_statutes()
