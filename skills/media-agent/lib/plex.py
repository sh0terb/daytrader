#!/usr/bin/env python3
"""
Plex Integration - Library scanning and metadata management

Provides integration with Plex Media Server for:
- Triggering library scans
- Uploading posters/thumbnails
- Getting library information
"""

import os
import sys
import requests
from typing import Optional, Dict, List
from dataclasses import dataclass


@dataclass
class PlexLibrary:
    """Plex library information."""
    key: str
    name: str
    type: str  # 'movie', 'show', 'music', etc.
    scanner: str
    agent: str
    locations: List[str]


class PlexClient:
    """Client for Plex Media Server API."""
    
    def __init__(self, host: str = "localhost", port: int = 32400, token: str = None):
        """Initialize Plex client."""
        self.base_url = f"http://{host}:{port}"
        self.token = token
        self.session = requests.Session()
        
        if token:
            self.session.headers.update({'X-Plex-Token': token})
    
    def test_connection(self) -> bool:
        """Test connection to Plex server."""
        try:
            response = self.session.get(f"{self.base_url}/")
            return response.status_code == 200
        except Exception as e:
            print(f"Plex connection error: {e}")
            return False
    
    def get_libraries(self) -> List[PlexLibrary]:
        """Get list of libraries."""
        try:
            response = self.session.get(f"{self.base_url}/library/sections")
            if response.status_code != 200:
                return []
            
            data = response.json()
            libraries = []
            
            for section in data.get('MediaContainer', {}).get('Directory', []):
                libraries.append(PlexLibrary(
                    key=section.get('key', ''),
                    name=section.get('title', ''),
                    type=section.get('type', ''),
                    scanner=section.get('scanner', ''),
                    agent=section.get('agent', ''),
                    locations=[loc.get('path', '') for loc in section.get('Location', [])]
                ))
            
            return libraries
        except Exception as e:
            print(f"Error getting libraries: {e}")
            return []
    
    def get_library_by_name(self, name: str) -> Optional[PlexLibrary]:
        """Get library by name."""
        libraries = self.get_libraries()
        for lib in libraries:
            if lib.name.lower() == name.lower():
                return lib
        return None
    
    def get_library_by_type(self, lib_type: str) -> List[PlexLibrary]:
        """Get libraries by type (movie, show, music)."""
        libraries = self.get_libraries()
        return [lib for lib in libraries if lib.type == lib_type]
    
    def scan_library(self, library_key: str) -> bool:
        """Trigger a library scan."""
        try:
            response = self.session.get(
                f"{self.base_url}/library/sections/{library_key}/refresh"
            )
            return response.status_code == 200
        except Exception as e:
            print(f"Error scanning library: {e}")
            return False
    
    def scan_path(self, library_key: str, path: str) -> bool:
        """Scan a specific path in a library."""
        try:
            response = self.session.get(
                f"{self.base_url}/library/sections/{library_key}/refresh",
                params={'path': path}
            )
            return response.status_code == 200
        except Exception as e:
            print(f"Error scanning path: {e}")
            return False
    
    def scan_all(self) -> bool:
        """Scan all libraries."""
        try:
            libraries = self.get_libraries()
            success = True
            for lib in libraries:
                if not self.scan_library(lib.key):
                    success = False
            return success
        except Exception as e:
            print(f"Error scanning all: {e}")
            return False
    
    def get_media_items(self, library_key: str) -> List[Dict]:
        """Get all media items in a library."""
        try:
            response = self.session.get(
                f"{self.base_url}/library/sections/{library_key}/all"
            )
            if response.status_code != 200:
                return []
            
            data = response.json()
            return data.get('MediaContainer', {}).get('Metadata', [])
        except Exception as e:
            print(f"Error getting media items: {e}")
            return []
    
    def find_media_by_path(self, library_key: str, path_prefix: str) -> List[Dict]:
        """Find media items by path prefix."""
        items = self.get_media_items(library_key)
        matching = []
        
        for item in items:
            media = item.get('Media', [])
            for m in media:
                parts = m.get('Part', [])
                for part in parts:
                    file_path = part.get('file', '')
                    if file_path.startswith(path_prefix):
                        matching.append(item)
                        break
        
        return matching
    
    def upload_poster(self, item_key: str, poster_path: str) -> bool:
        """Upload a poster for a media item."""
        try:
            if not os.path.exists(poster_path):
                return False
            
            with open(poster_path, 'rb') as f:
                response = self.session.post(
                    f"{self.base_url}{item_key}/posters",
                    files={'file': f}
                )
            
            return response.status_code == 200
        except Exception as e:
            print(f"Error uploading poster: {e}")
            return False
    
    def set_poster(self, item_key: str, poster_key: str) -> bool:
        """Set an existing poster as the primary poster."""
        try:
            response = self.session.put(
                f"{self.base_url}{item_key}/poster",
                params={'url': poster_key}
            )
            return response.status_code == 200
        except Exception as e:
            print(f"Error setting poster: {e}")
            return False
    
    def get_server_info(self) -> Dict:
        """Get server information."""
        try:
            response = self.session.get(f"{self.base_url}/")
            if response.status_code != 200:
                return {}
            
            data = response.json()
            server = data.get('MediaContainer', {})
            return {
                'name': server.get('friendlyName', ''),
                'version': server.get('version', ''),
                'platform': server.get('platform', ''),
                'platform_version': server.get('platformVersion', ''),
            }
        except Exception as e:
            print(f"Error getting server info: {e}")
            return {}


# CLI interface
if __name__ == "__main__":
    import sys
    
    if len(sys.argv) < 2:
        print("Plex Integration - Library scanning and metadata management")
        print()
        print("Usage:")
        print("  plex.py scan [library_name]")
        print("  plex.py libraries")
        print("  plex.py info")
        print()
        print("Requires PLEX_TOKEN environment variable or --token argument")
        sys.exit(1)
    
    # Get token from environment or argument
    token = os.environ.get('PLEX_TOKEN')
    if '--token' in sys.argv:
        idx = sys.argv.index('--token')
        if idx + 1 < len(sys.argv):
            token = sys.argv[idx + 1]
    
    if not token:
        print("Error: PLEX_TOKEN not set")
        print("Set PLEX_TOKEN environment variable or use --token")
        sys.exit(1)
    
    client = PlexClient(token=token)
    
    if not client.test_connection():
        print("Error: Cannot connect to Plex server")
        sys.exit(1)
    
    command = sys.argv[1]
    
    if command == 'libraries':
        libraries = client.get_libraries()
        for lib in libraries:
            print(f"{lib.name} ({lib.type}): {lib.key}")
            for loc in lib.locations:
                print(f"  - {loc}")
    
    elif command == 'scan':
        if len(sys.argv) > 2:
            library_name = sys.argv[2]
            lib = client.get_library_by_name(library_name)
            if lib:
                if client.scan_library(lib.key):
                    print(f"Scanning library: {lib.name}")
                else:
                    print(f"Failed to scan library: {lib.name}")
            else:
                print(f"Library not found: {library_name}")
        else:
            if client.scan_all():
                print("Scanning all libraries")
            else:
                print("Failed to scan libraries")
    
    elif command == 'info':
        info = client.get_server_info()
        print(f"Server: {info.get('name', 'Unknown')}")
        print(f"Version: {info.get('version', 'Unknown')}")
        print(f"Platform: {info.get('platform', 'Unknown')}")
    
    else:
        print(f"Unknown command: {command}")
        sys.exit(1)