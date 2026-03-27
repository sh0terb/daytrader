#!/usr/bin/env python3
"""
Media Agent - Main Module

Handles Discord commands for torrent management, file organization,
and Plex integration.
"""

import os
import sys
import yaml
import time
from pathlib import Path
from typing import Optional, List, Dict, Any
from dataclasses import dataclass

# Add lib to path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from lib.qbittorrent import qBittorrentClient, Torrent, SearchResult, format_eta, parse_media_info


class MediaAgent:
    """Main Media Agent class for managing downloads and media files."""
    
    def __init__(self, config_path: str = None):
        """Initialize the Media Agent."""
        self.config = self._load_config(config_path)
        self.qbit = self._init_qbittorrent()
        self._search_results = {}  # Store search results for later reference
        self._last_status = None  # Cache last status check
    
    def _load_config(self, config_path: str = None) -> Dict:
        """Load configuration from YAML file."""
        if config_path is None:
            config_path = os.path.join(os.path.dirname(__file__), "config.yaml")
        
        if os.path.exists(config_path):
            with open(config_path, 'r') as f:
                return yaml.safe_load(f)
        else:
            # Default config
            return {
                'qbittorrent': {'host': 'localhost', 'port': 8090},
                'storage': {'downloads': '/home/sh0ter/downloads'},
                'categories': {},
                'discord': {'notification_channel': 'media'}
            }
    
    def _init_qbittorrent(self) -> qBittorrentClient:
        """Initialize qBittorrent client."""
        qbit_config = self.config.get('qbittorrent', {})
        return qBittorrentClient(
            host=qbit_config.get('host', 'localhost'),
            port=qbit_config.get('port', 8090),
            username=qbit_config.get('username', ''),
            password=qbit_config.get('password', '')
        )
    
    # ==================
    # Status Commands
    # ==================
    
    def get_status(self) -> str:
        """Get status of all active downloads."""
        try:
            torrents = self.qbit.get_torrents()
            
            # Filter to downloading and stalled
            active = [t for t in torrents if t.is_downloading or t.is_stalled]
            
            if not active:
                return "📊 **No Active Downloads**\n\nAll torrents are paused or completed."
            
            lines = [f"📊 **Download Status** ({len(active)} active):\n"]
            
            for i, t in enumerate(active[:10], 1):  # Limit to 10
                progress_bar = self._progress_bar(t.progress)
                status_emoji = "⏳" if t.is_downloading else "⚠️" if t.is_stalled else "⏸️"
                
                lines.append(f"{i}. **{t.name[:50]}{'...' if len(t.name) > 50 else ''}**")
                lines.append(f"   {status_emoji} {progress_bar} {t.progress*100:.1f}%")
                lines.append(f"   📶 {t.download_speed_human} | ⏱️ ETA: {t.eta_human}")
                lines.append(f"   📁 {t.size_human} | 📂 {t.category or 'Uncategorized'}")
                lines.append("")
            
            if len(active) > 10:
                lines.append(f"_...and {len(active) - 10} more_")
            
            # Add disk space info
            space_info = self._get_disk_space()
            lines.append(f"\n💾 **Disk Space:** {space_info}")
            
            return "\n".join(lines)
            
        except Exception as e:
            return f"❌ Error getting status: {e}"
    
    def get_all_torrents(self) -> str:
        """Get list of all torrents."""
        try:
            torrents = self.qbit.get_torrents()
            
            downloading = [t for t in torrents if t.is_downloading]
            completed = [t for t in torrents if t.is_completed]
            paused = [t for t in torrents if t.is_paused]
            stalled = [t for t in torrents if t.is_stalled]
            
            lines = ["📊 **Torrent Summary:**\n"]
            lines.append(f"⬇️ Downloading: {len(downloading)}")
            lines.append(f"✅ Completed: {len(completed)}")
            lines.append(f"⏸️ Paused: {len(paused)}")
            lines.append(f"⚠️ Stalled: {len(stalled)}")
            lines.append(f"\n**Total:** {len(torrents)}")
            
            return "\n".join(lines)
            
        except Exception as e:
            return f"❌ Error: {e}"
    
    # ==================
    # Search Commands
    # ==================
    
    def search(self, query: str, category: str = None) -> str:
        """Search for torrents."""
        try:
            results = self.qbit.search(query, timeout=30)
            
            if not results:
                return f"🔍 No results found for **{query}**"
            
            # Store results for later reference
            self._search_results = {i+1: r for i, r in enumerate(results[:20])}
            
            lines = [f"🔍 **Search Results for \"{query}\":**\n"]
            
            for i, r in enumerate(results[:10], 1):  # Show top 10
                lines.append(f"**{i}.** {r.name[:60]}{'...' if len(r.name) > 60 else ''}")
                lines.append(f"   📁 {r.size_human} | 🌱 {r.seeds} seeds | 📊 {r.site}")
                lines.append("")
            
            if len(results) > 10:
                lines.append(f"_...and {len(results) - 10} more results_")
            
            lines.append("\nReply with `!download <number>` to start downloading")
            
            return "\n".join(lines)
            
        except Exception as e:
            return f"❌ Search error: {e}"
    
    def download(self, selection: int, category: str = None) -> str:
        """Start downloading a torrent from search results."""
        try:
            if not self._search_results:
                return "❌ No search results. Run `!search <query>` first."
            
            if selection not in self._search_results:
                return f"❌ Invalid selection. Choose 1-{len(self._search_results)}"
            
            result = self._search_results[selection]
            
            # Determine category
            if category is None:
                category = self._guess_category(result.name)
            
            # Determine save path
            save_path = self._get_save_path(category)
            
            # Add torrent
            success = self.qbit.add_torrent(
                url=result.torrent_url,
                category=category,
                save_path=save_path
            )
            
            if success:
                return (f"✅ **Download Started**\n"
                       f"📁 {result.name}\n"
                       f"📂 Category: {category or 'Uncategorized'}\n"
                       f"💾 Size: {result.size_human}\n"
                       f"📍 Path: {save_path or 'Default'}\n\n"
                       f"Use `!status` to check progress")
            else:
                return "❌ Failed to add torrent"
                
        except Exception as e:
            return f"❌ Download error: {e}"
    
    def download_url(self, url: str, category: str = None) -> str:
        """Download from a direct URL or magnet link."""
        try:
            # Determine category
            if category is None:
                category = self._guess_category(url)
            
            # Determine save path
            save_path = self._get_save_path(category)
            
            # Add torrent
            success = self.qbit.add_torrent(
                url=url,
                category=category,
                save_path=save_path
            )
            
            if success:
                return (f"✅ **Download Started**\n"
                       f"🔗 URL added to qBittorrent\n"
                       f"📂 Category: {category or 'Uncategorized'}\n\n"
                       f"Use `!status` to check progress")
            else:
                return "❌ Failed to add torrent"
                
        except Exception as e:
            return f"❌ Download error: {e}"
    
    # ==================
    # Management Commands
    # ==================
    
    def cancel(self, torrent_id: int, delete_files: bool = False) -> str:
        """Cancel a download."""
        try:
            torrents = self.qbit.get_torrents()
            
            if torrent_id < 1 or torrent_id > len(torrents):
                return f"❌ Invalid ID. Choose 1-{len(torrents)}"
            
            torrent = torrents[torrent_id - 1]
            
            success = self.qbit.remove_torrent(torrent.hash, delete_files)
            
            if success:
                action = "and files deleted" if delete_files else "removed"
                return f"✅ **{torrent.name[:50]}** {action}"
            else:
                return "❌ Failed to remove torrent"
                
        except Exception as e:
            return f"❌ Error: {e}"
    
    def pause(self, torrent_id: int) -> str:
        """Pause a download."""
        try:
            torrents = self.qbit.get_torrents()
            
            if torrent_id < 1 or torrent_id > len(torrents):
                return f"❌ Invalid ID. Choose 1-{len(torrents)}"
            
            torrent = torrents[torrent_id - 1]
            success = self.qbit.pause_torrent(torrent.hash)
            
            if success:
                return f"⏸️ **{torrent.name[:50]}** paused"
            else:
                return "❌ Failed to pause torrent"
                
        except Exception as e:
            return f"❌ Error: {e}"
    
    def resume(self, torrent_id: int) -> str:
        """Resume a download."""
        try:
            torrents = self.qbit.get_torrents()
            
            if torrent_id < 1 or torrent_id > len(torrents):
                return f"❌ Invalid ID. Choose 1-{len(torrents)}"
            
            torrent = torrents[torrent_id - 1]
            success = self.qbit.resume_torrent(torrent.hash)
            
            if success:
                return f"▶️ **{torrent.name[:50]}** resumed"
            else:
                return "❌ Failed to resume torrent"
                
        except Exception as e:
            return f"❌ Error: {e}"
    
    # ==================
    # Disk Space
    # ==================
    
    def get_disk_space(self) -> str:
        """Get disk space on media drives."""
        return self._get_disk_space()
    
    def _get_disk_space(self) -> str:
        """Internal method to get disk space."""
        try:
            import shutil
            
            lines = ["💾 **Disk Space:**\n"]
            
            for media_config in self.config.get('storage', {}).get('media', []):
                path = media_config.get('path', '')
                if os.path.exists(path):
                    usage = shutil.disk_usage(path)
                    free_gb = usage.free / (1024**3)
                    total_gb = usage.total / (1024**3)
                    used_pct = (usage.used / usage.total) * 100
                    
                    emoji = "✅" if free_gb > 100 else "⚠️" if free_gb > 50 else "🔴"
                    lines.append(f"{emoji} `{path}`: {free_gb:.1f}GB free / {total_gb:.0f}GB ({used_pct:.0f}% used)")
            
            return "\n".join(lines)
            
        except Exception as e:
            return f"❌ Error checking disk space: {e}"
    
    # ==================
    # Helper Methods
    # ==================
    
    def _progress_bar(self, progress: float, width: int = 20) -> str:
        """Create a text progress bar."""
        filled = int(progress * width)
        empty = width - filled
        return "█" * filled + "░" * empty
    
    def _guess_category(self, name: str) -> Optional[str]:
        """Guess category from filename."""
        name_lower = name.lower()
        
        if any(x in name_lower for x in ['s01', 's02', 's03', 'e01', 'e02', 'season', 'episode']):
            return 'TV'
        if any(x in name_lower for x in ['anime', 'horriblesubs', 'subsplease']):
            return 'Anime'
        if any(x in name_lower for x in ['music', 'album', 'flac', 'mp3', '320kbps']):
            return 'Music'
        if any(x in name_lower for x in ['xxx', 'adult', 'porn']):
            return 'Adult'
        if any(x in name_lower for x in ['movie', 'film', 'bluray', 'web-dl', '2160p', '1080p']):
            return 'Movies'
        
        return 'Movies'  # Default
    
    def _get_save_path(self, category: str) -> Optional[str]:
        """Get save path for a category."""
        categories = self.config.get('categories', {})
        return categories.get(category)
    
    def _get_best_storage_path(self) -> str:
        """Get the best storage path based on available space."""
        import shutil
        
        media_paths = self.config.get('storage', {}).get('media', [])
        
        best_path = None
        max_free = 0
        
        for media_config in media_paths:
            path = media_config.get('path', '')
            priority = media_config.get('priority', 99)
            
            if os.path.exists(path):
                usage = shutil.disk_usage(path)
                if usage.free > max_free:
                    max_free = usage.free
                    best_path = path
        
        return best_path or self.config.get('storage', {}).get('downloads', '/tmp')


# ==================
# Command Handler
# ==================

def handle_command(command: str, args: str, agent: MediaAgent = None) -> str:
    """
    Handle a media agent command.
    
    Commands:
        !status - Show download status
        !search <query> - Search for torrents
        !download <id> - Download from search results
        !add <url> - Download from URL/magnet
        !cancel <id> - Cancel download
        !pause <id> - Pause download
        !resume <id> - Resume download
        !space - Show disk space
    """
    if agent is None:
        agent = MediaAgent()
    
    command = command.lower().strip()
    args = args.strip()
    
    if command in ['status', 'downloads', 'torrents']:
        return agent.get_status()
    
    elif command == 'search':
        if not args:
            return "Usage: !search <query> [category]\nExample: !search inception 4k movies"
        parts = args.split(maxsplit=1)
        query = parts[0]
        category = parts[1] if len(parts) > 1 else None
        return agent.search(query, category)
    
    elif command == 'download':
        if not args:
            return "Usage: !download <number> [category]\nExample: !download 1 movies"
        parts = args.split(maxsplit=1)
        try:
            selection = int(parts[0])
            category = parts[1] if len(parts) > 1 else None
            return agent.download(selection, category)
        except ValueError:
            return "❌ Invalid selection. Use a number from search results."
    
    elif command in ['add', 'magnet']:
        if not args:
            return "Usage: !add <url or magnet link> [category]\nExample: !add magnet:?xt=... movies"
        parts = args.split(maxsplit=1)
        url = parts[0]
        category = parts[1] if len(parts) > 1 else None
        return agent.download_url(url, category)
    
    elif command == 'cancel':
        if not args:
            return "Usage: !cancel <id> [delete]\nExample: !cancel 1 delete"
        parts = args.split()
        try:
            torrent_id = int(parts[0])
            delete_files = len(parts) > 1 and parts[1].lower() == 'delete'
            return agent.cancel(torrent_id, delete_files)
        except ValueError:
            return "❌ Invalid ID. Use a number from !status."
    
    elif command == 'pause':
        if not args:
            return "Usage: !pause <id>"
        try:
            return agent.pause(int(args))
        except ValueError:
            return "❌ Invalid ID. Use a number from !status."
    
    elif command == 'resume':
        if not args:
            return "Usage: !resume <id>"
        try:
            return agent.resume(int(args))
        except ValueError:
            return "❌ Invalid ID. Use a number from !status."
    
    elif command == 'space':
        return agent.get_disk_space()
    
    elif command == 'help':
        return """📚 **Media Agent Commands:**

**Download Management:**
• `!status` - Show active downloads
• `!search <query>` - Search for torrents
• `!download <id>` - Download from search results
• `!add <url>` - Download from URL/magnet
• `!cancel <id>` - Cancel download
• `!pause <id>` - Pause download
• `!resume <id>` - Resume download

**Storage:**
• `!space` - Show disk space

**Examples:**
• `!search inception 4k`
• `!download 1 movies`
• `!add magnet:?xt=urn:btih:... movies`
"""
    
    else:
        return f"❓ Unknown command: {command}\nUse `!help` for available commands."


# ==================
# Main Entry Point
# ==================

if __name__ == "__main__":
    # Test the agent
    agent = MediaAgent()
    
    print("Testing Media Agent...")
    print()
    print(handle_command("status", "", agent))
    print()
    print(handle_command("space", "", agent))