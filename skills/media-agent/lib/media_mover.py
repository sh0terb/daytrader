#!/usr/bin/env python3
"""
Media Mover - Move and organize completed downloads

Handles the workflow of:
1. Detecting completed downloads
2. Renaming files according to naming convention
3. Moving to appropriate category folder
4. Verifying file integrity
5. Triggering Plex library scan
"""

import os
import sys
import time
import shutil
import subprocess
from pathlib import Path
from typing import Dict, List, Optional, Tuple
from dataclasses import dataclass
import json

# Add lib to path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from lib.organizer import FileOrganizer, MediaInfo
from lib.qbittorrent import qBittorrentClient


@dataclass
class MoveResult:
    """Result of a file move operation."""
    success: bool
    source: str
    destination: str
    message: str
    category: str


class MediaMover:
    """Move and organize completed downloads."""
    
    def __init__(self, config: Dict):
        """Initialize with configuration."""
        self.config = config
        self.organizer = FileOrganizer()
        
        # Category to directory mapping
        self.category_dirs = config.get('categories', {})
        
        # Media paths with priorities
        self.media_paths = config.get('storage', {}).get('media', [])
        
        # Downloads directory
        self.downloads_dir = config.get('storage', {}).get('downloads', '/home/sh0ter/downloads')
        
        # Plex config
        self.plex_config = config.get('plex', {})
    
    def get_destination_dir(self, category: str, media_info: MediaInfo) -> Optional[str]:
        """Get the destination directory for a file."""
        # Normalize category
        category = self._normalize_category(category)
        
        # Get base directory for category
        base_dir = self.category_dirs.get(category)
        if not base_dir:
            # Fallback to first media path
            for media_config in self.media_paths:
                if category in media_config.get('categories', []):
                    base_dir = media_config.get('path')
                    break
        
        if not base_dir:
            return None
        
        # For TV shows, create show subdirectory
        if media_info.media_type == 'tv':
            show_dir = os.path.join(base_dir, media_info.title)
            return show_dir
        
        # For movies, use base directory directly
        return base_dir
    
    def _normalize_category(self, category: str) -> str:
        """Normalize category name."""
        category_map = {
            'tv': 'TV Shows',
            'television': 'TV Shows',
            'movie': 'Movies',
            'movies': 'Movies',
            'anime': 'Anime',
            'music': 'Music',
            'adult': 'Adult',
            'xxx': 'Adult',
        }
        return category_map.get(category.lower(), category)
    
    def check_disk_space(self, dest_dir: str, file_size: int, 
                         min_free_gb: int = 100) -> Tuple[bool, str]:
        """Check if there's enough disk space."""
        try:
            import shutil
            usage = shutil.disk_usage(dest_dir)
            free_gb = usage.free / (1024**3)
            
            if free_gb < min_free_gb:
                return False, f"Low disk space: {free_gb:.1f}GB free"
            
            if file_size > usage.free:
                return False, f"Not enough space: need {file_size/(1024**3):.1f}GB, have {free_gb:.1f}GB"
            
            return True, f"OK: {free_gb:.1f}GB free"
        except Exception as e:
            return False, f"Error checking disk space: {e}"
    
    def get_best_storage_path(self, category: str) -> Optional[str]:
        """Get the best storage path based on available space."""
        import shutil
        
        best_path = None
        max_free = 0
        
        for media_config in self.media_paths:
            path = media_config.get('path', '')
            categories = media_config.get('categories', [])
            priority = media_config.get('priority', 99)
            
            # Check if category matches
            if category not in categories and 'all' not in categories:
                continue
            
            if os.path.exists(path):
                usage = shutil.disk_usage(path)
                if usage.free > max_free:
                    max_free = usage.free
                    best_path = path
        
        return best_path or self.category_dirs.get(category)
    
    def move_file(self, source: str, category: str = None, 
                   dry_run: bool = False) -> MoveResult:
        """Move a file to the appropriate destination."""
        source_path = Path(source)
        
        if not source_path.exists():
            return MoveResult(False, source, "", f"Source not found: {source}", category or "Unknown")
        
        # Parse file info
        media_info = self.organizer.parse_filename(source_path.name)
        
        # Determine category
        if not category:
            category = self.organizer._guess_category(source_path.name, media_info)
        
        # Get destination directory
        dest_dir = self.get_destination_dir(category, media_info)
        if not dest_dir:
            dest_dir = self.get_best_storage_path(category)
        
        if not dest_dir:
            return MoveResult(False, source, "", "No destination directory found", category)
        
        # Create destination if needed
        if not dry_run:
            os.makedirs(dest_dir, exist_ok=True)
        
        # Generate new filename
        new_name = media_info.get_new_name()
        dest_path = Path(dest_dir) / new_name
        
        # Check disk space
        file_size = source_path.stat().st_size
        ok, msg = self.check_disk_space(dest_dir, file_size)
        if not ok:
            # Try alternative storage
            alt_dir = self.get_best_storage_path(category)
            if alt_dir and alt_dir != dest_dir:
                dest_dir = alt_dir
                dest_path = Path(dest_dir) / new_name
                ok, msg = self.check_disk_space(dest_dir, file_size)
                if not ok:
                    return MoveResult(False, source, str(dest_path), msg, category)
        
        # Check if destination exists
        if dest_path.exists():
            return MoveResult(False, source, str(dest_path), 
                           f"Destination exists: {dest_path}", category)
        
        if dry_run:
            return MoveResult(True, source, str(dest_path), 
                             f"Would move: {source} -> {dest_path}", category)
        
        # Move file
        try:
            shutil.move(str(source_path), str(dest_path))
            return MoveResult(True, str(source_path), str(dest_path),
                            f"Moved: {source_path.name} -> {dest_path}", category)
        except Exception as e:
            return MoveResult(False, str(source_path), str(dest_path), 
                            f"Error moving: {e}", category)
    
    def move_torrent(self, torrent_hash: str, qbit: qBittorrentClient,
                      category: str = None, dry_run: bool = False) -> List[MoveResult]:
        """Move all files from a completed torrent."""
        results = []
        
        # Get torrent info
        torrent = qbit.get_torrent(torrent_hash)
        if not torrent:
            return [MoveResult(False, torrent_hash, "", "Torrent not found", "Unknown")]
        
        # Get torrent files
        files = qbit.get_torrent_files(torrent_hash)
        
        # Get save path
        save_path = torrent.save_path
        
        # Get category
        if not category:
            category = torrent.category or "Movies"
        
        # Move each file
        for f in files:
            if f.get('progress', 0) < 1.0:  # Skip incomplete files
                continue
            
            filepath = os.path.join(save_path, f['name'])
            result = self.move_file(filepath, category, dry_run)
            results.append(result)
        
        return results
    
    def plex_scan(self, section: str = None) -> bool:
        """Trigger Plex library scan."""
        if not self.plex_config.get('host') or not self.plex_config.get('token'):
            return False
        
        try:
            import requests
            
            host = self.plex_config.get('host', 'localhost')
            port = self.plex_config.get('port', 32400)
            token = self.plex_config.get('token')
            
            base_url = f"http://{host}:{port}"
            
            # Get library sections
            response = requests.get(
                f"{base_url}/library/sections",
                headers={'X-Plex-Token': token}
            )
            
            if response.status_code != 200:
                return False
            
            sections = response.json().get('MediaContainer', {}).get('Directory', [])
            
            # Scan all sections or specific section
            for s in sections:
                if section and s.get('title') != section:
                    continue
                
                requests.get(
                    f"{base_url}/library/sections/{s['key']}/refresh",
                    headers={'X-Plex-Token': token}
                )
            
            return True
        except Exception as e:
            print(f"Plex scan error: {e}")
            return False


# Post-download processor
class DownloadProcessor:
    """Process completed downloads."""
    
    def __init__(self, config: Dict):
        """Initialize with configuration."""
        self.config = config
        self.mover = MediaMover(config)
        self.organizer = FileOrganizer()
        
        # Seed ratio required before moving
        self.seed_ratio = config.get('monitoring', {}).get('seed_ratio_required', 1.0)
        
        # Wait time after completion
        self.move_delay = config.get('monitoring', {}).get('move_delay_minutes', 5)
    
    def should_move_torrent(self, torrent) -> bool:
        """Check if a torrent is ready to be moved."""
        # Must be completed
        if torrent.progress < 1.0:
            return False
        
        # Check seed ratio
        if torrent.ratio < self.seed_ratio:
            return False
        
        # Check if stalled or completed
        if torrent.is_stalled and torrent.progress < 0.95:
            return False
        
        return True
    
    def process_completed(self, qbit: qBittorrentClient, 
                          dry_run: bool = False) -> List[Dict]:
        """Process all completed downloads."""
        results = []
        
        # Get all torrents
        torrents = qbit.get_torrents()
        
        for torrent in torrents:
            if not self.should_move_torrent(torrent):
                continue
            
            # Get category
            category = torrent.category or "Movies"
            
            # Move files
            move_results = self.mover.move_torrent(
                torrent.hash, qbit, category, dry_run
            )
            
            for result in move_results:
                results.append({
                    'torrent': torrent.name,
                    'hash': torrent.hash,
                    'category': category,
                    'success': result.success,
                    'source': result.source,
                    'destination': result.destination,
                    'message': result.message
                })
        
        return results
    
    def generate_report(self, results: List[Dict]) -> str:
        """Generate a report of processed downloads."""
        if not results:
            return "No completed downloads to process."
        
        lines = ["📁 **Download Processing Report**\n"]
        
        success_count = sum(1 for r in results if r['success'])
        fail_count = len(results) - success_count
        
        lines.append(f"✅ Successful: {success_count}")
        lines.append(f"❌ Failed: {fail_count}")
        lines.append("")
        
        for r in results:
            emoji = "✅" if r['success'] else "❌"
            lines.append(f"{emoji} **{r['torrent']}**")
            lines.append(f"   Category: {r['category']}")
            lines.append(f"   {r['message']}")
            lines.append("")
        
        return "\n".join(lines)


if __name__ == "__main__":
    import sys
    
    # Test with sample config
    config = {
        'storage': {
            'downloads': '/home/sh0ter/downloads',
            'media': [
                {'path': '/media/usb2/media', 'categories': ['Movies', 'TV Shows', 'Anime', 'Music', 'Adult'], 'priority': 1},
            ]
        },
        'categories': {
            'Movies': '/media/usb2/media/Movies',
            'TV Shows': '/media/usb2/media/TV Shows',
            'Anime': '/media/usb2/media/Anime',
            'Music': '/media/usb2/media/Music',
            'Adult': '/media/usb2/media/Adult',
        },
        'plex': {
            'host': 'localhost',
            'port': 32400,
            'token': 'Gh3XfRr6J3W9xJz3'
        }
    }
    
    mover = MediaMover(config)
    
    if len(sys.argv) > 1:
        # Move a specific file
        filepath = sys.argv[1]
        dry_run = '--dry-run' in sys.argv
        category = sys.argv[2] if len(sys.argv) > 2 and sys.argv[2] != '--dry-run' else None
        
        result = mover.move_file(filepath, category, dry_run)
        print(f"Success: {result.success}")
        print(f"Source: {result.source}")
        print(f"Destination: {result.destination}")
        print(f"Message: {result.message}")
        print(f"Category: {result.category}")
    else:
        print("Media Mover - Move and organize downloads")
        print()
        print("Usage: python media_mover.py <file> [category] [--dry-run]")
        print()
        print("Categories: Movies, TV Shows, Anime, Music, Adult")