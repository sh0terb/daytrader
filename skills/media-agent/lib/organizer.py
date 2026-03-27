#!/usr/bin/env python3
"""
File Organizer - Rename and organize media files

Parses filenames, detects media info, and renames according to naming conventions.
"""

import os
import re
import shutil
from pathlib import Path
from typing import Dict, Optional, Tuple, List
from dataclasses import dataclass
import subprocess
import json


@dataclass
class MediaInfo:
    """Parsed media information."""
    title: str
    year: Optional[int]
    resolution: Optional[str]
    audio: Optional[str]
    media_type: str  # 'movie' or 'tv'
    season: Optional[int]
    episode: Optional[int]
    episode_name: Optional[str]
    original_name: str
    extension: str
    
    def get_movie_name(self) -> str:
        """Generate movie filename."""
        parts = [self.title]
        if self.resolution:
            parts.append(f"({self.resolution})")
        if self.audio:
            parts.append(f".{self.audio}")
        if self.year:
            parts.append(f".{self.year}")
        parts.append(f".{self.extension}")
        return "".join(parts)
    
    def get_tv_name(self) -> str:
        """Generate TV episode filename."""
        parts = [self.title]
        if self.season is not None and self.episode is not None:
            parts.append(f"- S{self.season:02d}E{self.episode:02d}")
        if self.episode_name:
            parts.append(f"- {self.episode_name}")
        if self.resolution:
            parts.append(f"({self.resolution})")
        if self.audio:
            parts.append(f".{self.audio}")
        if self.year:
            parts.append(f".{self.year}")
        parts.append(f".{self.extension}")
        return "".join(parts)
    
    def get_new_name(self) -> str:
        """Get the new filename based on media type."""
        if self.media_type == 'tv':
            return self.get_tv_name()
        return self.get_movie_name()


class FileOrganizer:
    """Organize and rename media files."""
    
    # Resolution patterns
    RESOLUTION_PATTERNS = [
        (r'4k|uhd|2160p', '4K'),
        (r'1080p|fhd|full.?hd', '1080p'),
        (r'720p|hd', '720p'),
        (r'480p|sd', '480p'),
        (r'360p', '360p'),
    ]
    
    # Audio patterns
    AUDIO_PATTERNS = [
        (r'dts-hd.?ma|dts.?hd', 'DTS-HD MA'),
        (r'dts:?x|dts-x|atmos', 'DTS:X'),
        (r'dts(?!-)', 'DTS'),
        (r'truehd|true.?hd', 'TrueHD'),
        (r'dd5\.1|ddp5\.1|dolby.?digital', 'DD5.1'),
        (r'dd7\.1|ddp7\.1', 'DD7.1'),
        (r'aac', 'AAC'),
        (r'ac3', 'AC3'),
        (r'mp3', 'MP3'),
        (r'flac', 'FLAC'),
    ]
    
    # TV show patterns
    TV_PATTERNS = [
        r'[sS](\d{1,2})[eE](\d{1,2})',  # S01E01
        r'[sS](\d{1,2})\s*[eE](\d{1,2})',  # S01 E01
        r'(\d{1,2})x(\d{1,2})',  # 1x01
        r'season\s*(\d{1,2})\s*episode\s*(\d{1,2})',  # Season 1 Episode 1
        r's(\d{1,2})[.\-]?ep?(\d{1,2})',  # s01ep01, s01-ep01
    ]
    
    # Year pattern
    YEAR_PATTERN = r'[\(\[\.]?(19\d{2}|20\d{2})[\)\]\.]?'
    
    # Release group pattern (at end of filename)
    RELEASE_GROUP_PATTERN = r'[\.\-]([\w]+)$'
    
    def __init__(self, ffprobe_path: str = 'ffprobe'):
        self.ffprobe_path = ffprobe_path
    
    def parse_filename(self, filename: str) -> MediaInfo:
        """Parse a filename and extract media information."""
        # Remove extension
        name, ext = os.path.splitext(filename)
        ext = ext.lstrip('.')
        
        # Initialize
        info = MediaInfo(
            title='',
            year=None,
            resolution=None,
            audio=None,
            media_type='movie',
            season=None,
            episode=None,
            episode_name=None,
            original_name=name,
            extension=ext
        )
        
        # Detect resolution
        info.resolution = self._detect_resolution(name)
        
        # Detect audio
        info.audio = self._detect_audio(name)
        
        # Detect year
        info.year = self._detect_year(name)
        
        # Detect TV show
        tv_match = self._detect_tv(name)
        if tv_match:
            info.media_type = 'tv'
            info.season = tv_match.get('season')
            info.episode = tv_match.get('episode')
        
        # Extract title
        info.title = self._extract_title(name, info)
        
        # Extract episode name for TV shows
        if info.media_type == 'tv':
            info.episode_name = self._extract_episode_name(name, info)
        
        return info
    
    def _detect_resolution(self, name: str) -> Optional[str]:
        """Detect video resolution from filename."""
        name_lower = name.lower()
        for pattern, resolution in self.RESOLUTION_PATTERNS:
            if re.search(pattern, name_lower):
                return resolution
        return None
    
    def _detect_audio(self, name: str) -> Optional[str]:
        """Detect audio codec from filename."""
        name_lower = name.lower()
        for pattern, audio in self.AUDIO_PATTERNS:
            if re.search(pattern, name_lower):
                return audio
        return None
    
    def _detect_year(self, name: str) -> Optional[int]:
        """Detect year from filename."""
        match = re.search(self.YEAR_PATTERN, name)
        if match:
            return int(match.group(1))
        return None
    
    def _detect_tv(self, name: str) -> Optional[Dict]:
        """Detect if this is a TV show and extract season/episode."""
        for pattern in self.TV_PATTERNS:
            match = re.search(pattern, name, re.IGNORECASE)
            if match:
                groups = match.groups()
                return {
                    'season': int(groups[0]),
                    'episode': int(groups[1])
                }
        return None
    
    def _extract_title(self, name: str, info: MediaInfo) -> str:
        """Extract the clean title from filename."""
        title = name
        
        # Remove quality indicators
        patterns_to_remove = [
            r'[\.\-]?(4k|2160p|1080p|720p|480p|uhd|fhd|hd|sd)([\.\-]?)',
            r'[\.\-]?(bluray|web-?dl|webrip|hdtv|dvdrip|brrip|remux)([\.\-]?)',
            r'[\.\-]?(x264|x265|h264|h265|hevc|avc|av1)([\.\-]?)',
            r'[\.\-]?(dts-hd.?ma|dts:?x|dts|truehd|atmos|dd5\.1|ddp5\.1|aac|ac3)([\.\-]?)',
            r'[\.\-]?\d{4}([\.\-]?)',
            r'[\.\-]?s\d{1,2}e\d{1,2}([\.\-]?)',
            r'[\.\-]?\d{1,2}x\d{1,2}([\.\-]?)',
            r'[\.\-]?\[.*?\]([\.\-]?)',
            r'[\.\-]?\(.*?\)([\.\-]?)',
        ]
        
        for pattern in patterns_to_remove:
            title = re.sub(pattern, ' ', title, flags=re.IGNORECASE)
        
        # Remove release group at end
        title = re.sub(self.RELEASE_GROUP_PATTERN, '', title)
        
        # Clean up
        title = re.sub(r'[\.\-]', ' ', title)
        title = re.sub(r'\s+', ' ', title)
        title = title.strip()
        
        # Capitalize properly
        title = ' '.join(word.capitalize() if len(word) > 3 else word.lower() 
                        for word in title.split())
        title = title[0].upper() + title[1:] if title else ''
        
        return title
    
    def _extract_episode_name(self, name: str, info: MediaInfo) -> Optional[str]:
        """Extract episode name from TV show filename."""
        # Remove show name, season/episode, quality indicators
        episode_name = name
        
        # Remove season/episode identifiers
        for pattern in self.TV_PATTERNS:
            episode_name = re.sub(pattern, '', episode_name, flags=re.IGNORECASE)
        
        # Remove quality and codec indicators
        episode_name = re.sub(r'[\.\-]?(4k|1080p|720p|bluray|web-?dl|hdtv|x264|x265|dts|aac)', '', episode_name, flags=re.IGNORECASE)
        
        # Remove year
        episode_name = re.sub(self.YEAR_PATTERN, '', episode_name)
        
        # Clean up
        episode_name = re.sub(r'[\.\-]', ' ', episode_name)
        episode_name = re.sub(r'\s+', ' ', episode_name).strip()
        
        # Capitalize
        if episode_name and len(episode_name) > 2:
            episode_name = ' '.join(word.capitalize() for word in episode_name.split())
            return episode_name[:50]  # Limit length
        
        return None
    
    def get_media_info_ffprobe(self, filepath: str) -> Dict:
        """Get detailed media info using ffprobe."""
        try:
            cmd = [
                self.ffprobe_path,
                '-v', 'quiet',
                '-print_format', 'json',
                '-show_format',
                '-show_streams',
                filepath
            ]
            result = subprocess.run(cmd, capture_output=True, text=True)
            return json.loads(result.stdout)
        except Exception as e:
            return {}
    
    def rename_file(self, filepath: str, dest_dir: str = None, 
                    dry_run: bool = False) -> Tuple[bool, str]:
        """
        Rename a file according to naming convention.
        
        Args:
            filepath: Path to the file
            dest_dir: Destination directory (None = same directory)
            dry_run: If True, don't actually rename
        
        Returns:
            Tuple of (success, message)
        """
        filepath = Path(filepath)
        if not filepath.exists():
            return False, f"File not found: {filepath}"
        
        # Parse filename
        info = self.parse_filename(filepath.name)
        new_name = info.get_new_name()
        
        # Determine destination
        if dest_dir:
            dest_path = Path(dest_dir) / new_name
        else:
            dest_path = filepath.parent / new_name
        
        # Check if already named correctly
        if filepath.name == new_name:
            return True, f"Already correctly named: {new_name}"
        
        # Check if destination exists
        if dest_path.exists():
            return False, f"Destination exists: {dest_path}"
        
        if dry_run:
            return True, f"Would rename: {filepath.name} -> {new_name}"
        
        try:
            shutil.move(str(filepath), str(dest_path))
            return True, f"Renamed: {filepath.name} -> {new_name}"
        except Exception as e:
            return False, f"Error renaming: {e}"
    
    def organize_downloads(self, downloads_dir: str, media_dirs: Dict[str, str],
                          dry_run: bool = False) -> List[Tuple[bool, str]]:
        """
        Organize all files in downloads directory.
        
        Args:
            downloads_dir: Directory containing downloaded files
            media_dirs: Dict mapping category to destination directory
            dry_run: If True, don't actually move files
        
        Returns:
            List of (success, message) tuples
        """
        results = []
        downloads_path = Path(downloads_dir)
        
        if not downloads_path.exists():
            return [(False, f"Downloads directory not found: {downloads_dir}")]
        
        # Find all video files
        video_extensions = ['mkv', 'mp4', 'avi', 'mov', 'wmv', 'm4v']
        
        for ext in video_extensions:
            for filepath in downloads_path.glob(f'**/*.{ext}'):
                # Parse file info
                info = self.parse_filename(filepath.name)
                
                # Determine category
                category = self._guess_category(filepath.name, info)
                
                # Get destination directory
                dest_dir = media_dirs.get(category, media_dirs.get('Movies'))
                
                if dest_dir:
                    # Create show/movie subdirectory
                    if info.media_type == 'tv':
                        show_dir = Path(dest_dir) / info.title
                        dest_dir = str(show_dir)
                    else:
                        # Movies go directly in the movies directory
                        dest_dir = str(Path(dest_dir))
                    
                    # Rename and move
                    success, msg = self.rename_file(str(filepath), dest_dir, dry_run)
                    results.append((success, msg))
        
        return results
    
    def _guess_category(self, filename: str, info: MediaInfo) -> str:
        """Guess the category from filename and media info."""
        name_lower = filename.lower()
        
        if info.media_type == 'tv':
            # Check for anime
            if any(x in name_lower for x in ['anime', 'horriblesubs', 'subsplease', 'erai-raws']):
                return 'Anime'
            return 'TV Shows'
        
        # Check for adult content
        if any(x in name_lower for x in ['xxx', 'adult', 'porn']):
            return 'Adult'
        
        # Check for music
        if any(x in name_lower for x in ['album', 'flac', 'mp3', '320kbps']):
            return 'Music'
        
        # Default to movies
        return 'Movies'


# CLI interface
if __name__ == "__main__":
    import sys
    
    if len(sys.argv) < 2:
        print("Usage: organizer.py <filename> [--rename] [--dry-run]")
        print()
        print("Examples:")
        print("  organizer.py 'Movie.Name.2023.1080p.mkv'")
        print("  organizer.py 'Movie.Name.2023.1080p.mkv' --rename")
        print("  organizer.py 'Show.Name.S01E01.1080p.mkv' --dry-run")
        sys.exit(1)
    
    filename = sys.argv[1]
    do_rename = '--rename' in sys.argv
    dry_run = '--dry-run' in sys.argv
    
    organizer = FileOrganizer()
    info = organizer.parse_filename(filename)
    
    print(f"Original: {info.original_name}.{info.extension}")
    print(f"Type: {info.media_type}")
    print(f"Title: {info.title}")
    if info.year:
        print(f"Year: {info.year}")
    if info.resolution:
        print(f"Resolution: {info.resolution}")
    if info.audio:
        print(f"Audio: {info.audio}")
    if info.season:
        print(f"Season: {info.season}")
    if info.episode:
        print(f"Episode: {info.episode}")
    print()
    print(f"New name: {info.get_new_name()}")
    
    if do_rename and os.path.exists(filename):
        success, msg = organizer.rename_file(filename, dry_run=dry_run)
        print(f"\n{msg}")