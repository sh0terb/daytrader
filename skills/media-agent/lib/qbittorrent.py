#!/usr/bin/env python3
"""
qBittorrent API Client

A wrapper for the qBittorrent WebUI API v2.
Supports torrent searching, downloading, monitoring, and management.
"""

import requests
import time
import re
from typing import Optional, List, Dict, Any
from dataclasses import dataclass
from enum import Enum


class TorrentStatus(Enum):
    """Torrent status enumeration based on qBittorrent states."""
    ERROR = "error"
    MISSING_FILES = "missingFiles"
    UPLOADING = "uploading"
    PAUSED_UP = "pausedUP"
    QUEUED_UP = "queuedUP"
    STALLED_UP = "stalledUP"
    CHECKING_UP = "checkingUP"
    FORCED_UP = "forcedUP"
    ALLOCATING = "allocating"
    DOWNLOADING = "downloading"
    METADATA = "metaDL"
    PAUSED_DL = "pausedDL"
    QUEUED_DL = "queuedDL"
    STALLED_DL = "stalledDL"
    CHECKING_DL = "checkingDL"
    FORCED_DL = "forcedDL"
    CHECKING_RESUME_DATA = "checkingResumeData"
    MOVING = "moving"
    UNKNOWN = "unknown"


@dataclass
class Torrent:
    """Represents a torrent in qBittorrent."""
    hash: str
    name: str
    state: str
    progress: float  # 0-1
    size: int  # bytes
    downloaded: int  # bytes
    uploaded: int  # bytes
    download_speed: int  # bytes/sec
    upload_speed: int  # bytes/sec
    eta: int  # seconds, -1 = unknown
    ratio: float
    category: str
    save_path: str
    added_on: int  # unix timestamp
    completion_on: int  # unix timestamp, -1 = not complete
    
    @property
    def is_downloading(self) -> bool:
        return self.state in ['downloading', 'metaDL', 'stalledDL', 'forcedDL']
    
    @property
    def is_completed(self) -> bool:
        return self.state in ['uploading', 'stalledUP', 'pausedUP', 'queuedUP', 'forcedUP']
    
    @property
    def is_stalled(self) -> bool:
        return self.state in ['stalledDL', 'stalledUP']
    
    @property
    def is_paused(self) -> bool:
        return self.state in ['pausedDL', 'pausedUP']
    
    @property
    def eta_human(self) -> str:
        """Return human-readable ETA."""
        if self.eta < 0:
            return "Unknown"
        if self.eta == 0:
            return "Complete"
        
        hours = self.eta // 3600
        minutes = (self.eta % 3600) // 60
        seconds = self.eta % 60
        
        if hours > 24:
            days = hours // 24
            return f"{days}d {hours % 24}h"
        elif hours > 0:
            return f"{hours}h {minutes}m"
        elif minutes > 0:
            return f"{minutes}m {seconds}s"
        else:
            return f"{seconds}s"
    
    @property
    def size_human(self) -> str:
        """Return human-readable size."""
        return self._format_size(self.size)
    
    @property
    def downloaded_human(self) -> str:
        """Return human-readable downloaded size."""
        return self._format_size(self.downloaded)
    
    @property
    def download_speed_human(self) -> str:
        """Return human-readable download speed."""
        return f"{self._format_size(self.download_speed)}/s"
    
    @staticmethod
    def _format_size(size: int) -> str:
        """Format bytes to human-readable string."""
        for unit in ['B', 'KB', 'MB', 'GB', 'TB']:
            if size < 1024:
                return f"{size:.1f} {unit}"
            size /= 1024
        return f"{size:.1f} PB"


@dataclass
class SearchResult:
    """Represents a search result from qBittorrent."""
    id: int
    name: str
    size: int
    seeds: int
    leechers: int
    site: str
    torrent_url: str
    
    @property
    def size_human(self) -> str:
        return Torrent._format_size(self.size)


class qBittorrentClient:
    """Client for interacting with qBittorrent WebUI API."""
    
    def __init__(self, host: str = "localhost", port: int = 8090,
                 username: str = "admin", password: str = "adminadmin"):
        self.base_url = f"http://{host}:{port}/api/v2"
        self.username = username
        self.password = password
        self.session = requests.Session()
        self._authenticated = False
        
    def authenticate(self) -> bool:
        """Authenticate with qBittorrent and establish session."""
        try:
            response = self.session.post(
                f"{self.base_url}/auth/login",
                data={"username": self.username, "password": self.password}
            )
            # qBittorrent returns "Ok." on success
            if response.status_code == 200 and response.text.strip() in ["Ok.", "Ok"]:
                self._authenticated = True
                return True
            # If localhost bypass is enabled, try without auth
            if response.status_code == 200:
                self._authenticated = True
                return True
            return False
        except Exception as e:
            print(f"Authentication error: {e}")
            return False
    
    def _ensure_authenticated(self) -> bool:
        """Ensure we have an authenticated session."""
        if not self._authenticated:
            return self.authenticate()
        return True
    
    def _request(self, endpoint: str, method: str = "GET", 
                 params: Dict = None, data: Dict = None) -> Optional[Any]:
        """Make an API request to qBittorrent."""
        if not self._ensure_authenticated():
            raise Exception("Not authenticated with qBittorrent")
        
        url = f"{self.base_url}/{endpoint}"
        try:
            if method == "GET":
                response = self.session.get(url, params=params)
            elif method == "POST":
                response = self.session.post(url, params=params, data=data)
            else:
                raise ValueError(f"Unsupported method: {method}")
            
            if response.status_code == 200:
                try:
                    return response.json()
                except:
                    return response.text
            elif response.status_code == 403:
                # Re-authenticate and retry
                self._authenticated = False
                if self._ensure_authenticated():
                    return self._request(endpoint, method, params, data)
            return None
        except Exception as e:
            print(f"Request error: {e}")
            return None
    
    # ===================
    # Application Methods
    # ===================
    
    def get_version(self) -> Optional[str]:
        """Get qBittorrent version."""
        return self._request("app/version")
    
    def get_api_version(self) -> Optional[str]:
        """Get API version."""
        return self._request("app/webapiVersion")
    
    # ==================
    # Torrent Methods
    # ==================
    
    def get_torrents(self, category: str = None, 
                     status_filter: str = None) -> List[Torrent]:
        """
        Get list of torrents.
        
        Args:
            category: Filter by category
            status_filter: Filter by status (all, downloading, completed, etc.)
        
        Returns:
            List of Torrent objects
        """
        params = {}
        if category:
            params["category"] = category
        if status_filter:
            params["filter"] = status_filter
        
        data = self._request("torrents/info", params=params)
        if not data:
            return []
        
        torrents = []
        for t in data:
            torrents.append(Torrent(
                hash=t.get("hash", ""),
                name=t.get("name", ""),
                state=t.get("state", "unknown"),
                progress=t.get("progress", 0),
                size=t.get("size", 0),
                downloaded=t.get("downloaded", 0),
                uploaded=t.get("uploaded", 0),
                download_speed=t.get("dlspeed", 0),
                upload_speed=t.get("upspeed", 0),
                eta=t.get("eta", -1),
                ratio=t.get("ratio", 0),
                category=t.get("category", ""),
                save_path=t.get("save_path", ""),
                added_on=t.get("added_on", 0),
                completion_on=t.get("completion_on", -1)
            ))
        return torrents
    
    def get_torrent(self, torrent_hash: str) -> Optional[Torrent]:
        """Get a specific torrent by hash."""
        data = self._request("torrents/properties", params={"hash": torrent_hash})
        if not data:
            return None
        
        # Get additional info
        torrents = self.get_torrents()
        for t in torrents:
            if t.hash == torrent_hash:
                return t
        return None
    
    def get_torrent_files(self, torrent_hash: str) -> List[Dict]:
        """Get list of files in a torrent."""
        return self._request("torrents/files", params={"hash": torrent_hash}) or []
    
    def add_torrent(self, url: str = None, torrent_file: str = None,
                    category: str = None, save_path: str = None,
                    paused: bool = False) -> bool:
        """
        Add a new torrent.
        
        Args:
            url: Torrent URL or magnet link
            torrent_file: Path to .torrent file
            category: Category to assign
            save_path: Custom save path
            paused: Add in paused state
        
        Returns:
            True if successful
        """
        data = {}
        if url:
            data["urls"] = url
        if category:
            data["category"] = category
        if save_path:
            data["savepath"] = save_path
        if paused:
            data["paused"] = "true"
        
        files = None
        if torrent_file:
            files = {"torrents": open(torrent_file, "rb")}
        
        try:
            response = self.session.post(
                f"{self.base_url}/torrents/add",
                data=data,
                files=files
            )
            return response.status_code == 200
        except Exception as e:
            print(f"Error adding torrent: {e}")
            return False
    
    def remove_torrent(self, torrent_hash: str, delete_files: bool = False) -> bool:
        """
        Remove a torrent.
        
        Args:
            torrent_hash: Torrent hash
            delete_files: Also delete downloaded files
        
        Returns:
            True if successful
        """
        data = {
            "hashes": torrent_hash,
            "deleteFiles": "true" if delete_files else "false"
        }
        result = self._request("torrents/delete", method="POST", data=data)
        return result is not None
    
    def pause_torrent(self, torrent_hash: str) -> bool:
        """Pause a torrent."""
        result = self._request("torrents/pause", method="POST", 
                              data={"hashes": torrent_hash})
        return result is not None
    
    def resume_torrent(self, torrent_hash: str) -> bool:
        """Resume a torrent."""
        result = self._request("torrents/resume", method="POST", 
                              data={"hashes": torrent_hash})
        return result is not None
    
    def set_category(self, torrent_hash: str, category: str) -> bool:
        """Set category for a torrent."""
        result = self._request("torrents/setCategory", method="POST",
                              data={"hashes": torrent_hash, "category": category})
        return result is not None
    
    # ================
    # Search Methods
    # ================
    
    def start_search(self, query: str, plugins: str = "all") -> Optional[int]:
        """
        Start a torrent search.
        
        Args:
            query: Search query
            plugins: Search plugins to use (comma-separated, or "all")
        
        Returns:
            Search job ID
        """
        result = self._request("search/start", method="POST",
                              data={"pattern": query, "plugins": plugins})
        if result:
            return result.get("id")
        return None
    
    def get_search_status(self, search_id: int = None) -> List[Dict]:
        """Get status of search jobs."""
        params = {}
        if search_id:
            params["id"] = search_id
        return self._request("search/status", params=params) or []
    
    def get_search_results(self, search_id: int, limit: int = 50,
                          offset: int = 0) -> Dict:
        """
        Get search results.
        
        Args:
            search_id: Search job ID
            limit: Max results to return
            offset: Result offset
        
        Returns:
            Dict with results and total count
        """
        params = {"id": search_id, "limit": limit, "offset": offset}
        return self._request("search/results", params=params) or {}
    
    def stop_search(self, search_id: int) -> bool:
        """Stop a search job."""
        result = self._request("search/stop", method="POST",
                              data={"id": search_id})
        return result is not None
    
    def search(self, query: str, timeout: int = 30) -> List[SearchResult]:
        """
        Perform a synchronous search and return results.
        
        Args:
            query: Search query
            timeout: Max seconds to wait for results
        
        Returns:
            List of SearchResult objects
        """
        search_id = self.start_search(query)
        if not search_id:
            return []
        
        # Wait for search to complete
        start_time = time.time()
        while time.time() - start_time < timeout:
            status = self.get_search_status(search_id)
            if status and len(status) > 0:
                if status[0].get("status") == "Stopped":
                    break
            time.sleep(1)
        
        # Get results
        all_results = []
        offset = 0
        limit = 100
        
        while True:
            data = self.get_search_results(search_id, limit=limit, offset=offset)
            results = data.get("results", [])
            if not results:
                break
            
            for r in results:
                all_results.append(SearchResult(
                    id=r.get("id", 0),
                    name=r.get("fileName", ""),
                    size=r.get("fileSize", 0),
                    seeds=r.get("nbSeeders", 0),
                    leechers=r.get("nbLeechers", 0),
                    site=r.get("siteUrl", ""),
                    torrent_url=r.get("fileUrl", "")
                ))
            
            if len(results) < limit:
                break
            offset += limit
        
        # Clean up
        self.stop_search(search_id)
        
        return all_results
    
    # ================
    # Category Methods
    # ================
    
    def get_categories(self) -> List[Dict]:
        """Get list of categories."""
        return self._request("torrents/categories") or []
    
    def create_category(self, name: str, save_path: str = None) -> bool:
        """Create a new category."""
        data = {"category": name}
        if save_path:
            data["savePath"] = save_path
        result = self._request("torrents/createCategory", method="POST", data=data)
        return result is not None
    
    # ================
    # Transfer Methods
    # ================
    
    def get_global_speed_limits(self) -> Dict:
        """Get global download/upload speed limits."""
        return self._request("transfer/speedLimitsMode") or {}
    
    def get_download_speed_limit(self) -> int:
        """Get global download speed limit in bytes/sec."""
        return self._request("transfer/downloadLimit") or 0
    
    def get_upload_speed_limit(self) -> int:
        """Get global upload speed limit in bytes/sec."""
        return self._request("transfer/uploadLimit") or 0


# ================
# Utility Functions
# ================

def format_eta(seconds: int) -> str:
    """Format seconds into human-readable ETA."""
    if seconds < 0:
        return "Unknown"
    if seconds == 0:
        return "Complete"
    
    hours = seconds // 3600
    minutes = (seconds % 3600) // 60
    secs = seconds % 60
    
    if hours > 24:
        days = hours // 24
        return f"{days}d {hours % 24}h {minutes}m"
    elif hours > 0:
        return f"{hours}h {minutes}m {secs}s"
    elif minutes > 0:
        return f"{minutes}m {secs}s"
    else:
        return f"{secs}s"


def parse_media_info(filename: str) -> Dict:
    """
    Parse media information from filename.
    
    Returns dict with:
        - title: Media title
        - year: Release year
        - resolution: Video resolution (4K, 1080p, etc.)
        - audio: Audio codec
        - type: 'movie' or 'tv'
        - season: Season number (if TV)
        - episode: Episode number (if TV)
    """
    info = {
        'title': '',
        'year': None,
        'resolution': None,
        'audio': None,
        'type': 'movie',
        'season': None,
        'episode': None,
        'episode_name': None
    }
    
    # Resolution patterns
    res_patterns = [
        (r'4k|2160p|uhd', '4K'),
        (r'1080p|fhd', '1080p'),
        (r'720p|hd', '720p'),
        (r'480p|sd', '480p'),
    ]
    
    for pattern, res in res_patterns:
        if re.search(pattern, filename, re.IGNORECASE):
            info['resolution'] = res
            break
    
    # Audio patterns
    audio_patterns = [
        (r'dts-hd\.?ma|dts-hd', 'DTS-HD MA'),
        (r'dts:x|dts-x|dtsx', 'DTS:X'),
        (r'dts', 'DTS'),
        (r'truehd|atmos', 'TrueHD'),
        (r'dd5\.1|ddp5\.1|dolby.?digital', 'DD5.1'),
        (r'aac', 'AAC'),
        (r'ac3', 'AC3'),
    ]
    
    for pattern, audio in audio_patterns:
        if re.search(pattern, filename, re.IGNORECASE):
            info['audio'] = audio
            break
    
    # Year pattern
    year_match = re.search(r'[\(\[\.]?(19\d{2}|20\d{2})[\)\]\.]?', filename)
    if year_match:
        info['year'] = int(year_match.group(1))
    
    # TV show patterns (S01E01, 1x01, etc.)
    tv_match = re.search(r'[sS](\d{1,2})[eE](\d{1,2})|[sS](\d{1,2})\s*[eE](\d{1,2})|(\d{1,2})x(\d{1,2})', filename)
    if tv_match:
        info['type'] = 'tv'
        if tv_match.group(1):
            info['season'] = int(tv_match.group(1))
            info['episode'] = int(tv_match.group(2))
        elif tv_match.group(3):
            info['season'] = int(tv_match.group(3))
            info['episode'] = int(tv_match.group(4))
        elif tv_match.group(5):
            info['season'] = int(tv_match.group(5))
            info['episode'] = int(tv_match.group(6))
    
    # Title extraction (everything before year or season/episode)
    title = filename
    # Remove extension
    title = re.sub(r'\.\w{3,4}$', '', title)
    # Remove quality info
    title = re.sub(r'[\.\-]?(4k|2160p|1080p|720p|480p|uhd|bluray|web-?dl|hdtv|webrip|dvdrip|brrip)[\.\-]?', ' ', title, flags=re.IGNORECASE)
    # Remove audio info
    title = re.sub(r'[\.\-]?(dts-hd\.?ma|dts|x264|x265|h264|h265|hevc|aac|ac3|dd5\.1|truehd|atmos)[\.\-]?', ' ', title, flags=re.IGNORECASE)
    # Remove release group
    title = re.sub(r'[\.\-]?\w+$', '', title)
    # Clean up
    title = re.sub(r'[\.\-]', ' ', title)
    title = re.sub(r'\s+', ' ', title).strip()
    
    info['title'] = title
    
    return info


if __name__ == "__main__":
    # Test the client
    client = qBittorrentClient(
        host="localhost",
        port=8090,
        username="admin",
        password="adminadmin"
    )
    
    # Test authentication
    if client.authenticate():
        print(f"qBittorrent version: {client.get_version()}")
        
        # Get torrents
        torrents = client.get_torrents()
        print(f"\nFound {len(torrents)} torrents:")
        for t in torrents[:5]:
            print(f"  - {t.name[:50]}... ({t.progress*100:.1f}%)")
    else:
        print("Failed to authenticate")