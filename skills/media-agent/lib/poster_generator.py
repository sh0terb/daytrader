#!/usr/bin/env python3
"""
Poster Generator - Generate poster images for Plex

Generates poster artwork for media files by:
1. Querying TMDB/TVDB for official artwork
2. Extracting frames from video as fallback
3. Creating properly sized images for Plex
"""

import os
import sys
import subprocess
import json
import urllib.request
import urllib.error
from pathlib import Path
from typing import Optional, Dict, Tuple
from dataclasses import dataclass
import hashlib


@dataclass
class PosterInfo:
    """Poster information."""
    title: str
    year: Optional[int]
    media_type: str  # 'movie' or 'tv'
    tmdb_id: Optional[str]
    poster_url: Optional[str]
    backdrop_url: Optional[str]
    local_path: Optional[str]


class PosterGenerator:
    """Generate poster images for Plex media."""
    
    # TMDB API base URL
    TMDB_BASE_URL = "https://api.themoviedb.org/3"
    TMDB_IMAGE_URL = "https://image.tmdb.org/t/p"
    
    # Poster sizes
    POSTER_WIDTH = 300
    POSTER_HEIGHT = 450
    
    def __init__(self, tmdb_api_key: str = None, ffprobe_path: str = 'ffprobe', ffmpeg_path: str = 'ffmpeg'):
        """Initialize poster generator."""
        self.tmdb_api_key = tmdb_api_key
        self.ffprobe_path = ffprobe_path
        self.ffmpeg_path = ffmpeg_path
        
        # Cache directory for downloaded posters
        self.cache_dir = os.path.expanduser("~/.cache/media-agent/posters")
        os.makedirs(self.cache_dir, exist_ok=True)
    
    def search_movie(self, title: str, year: int = None) -> Optional[Dict]:
        """Search TMDB for a movie."""
        if not self.tmdb_api_key:
            return None
        
        try:
            url = f"{self.TMDB_BASE_URL}/search/movie"
            params = f"?api_key={self.tmdb_api_key}&query={urllib.parse.quote(title)}"
            if year:
                params += f"&year={year}"
            
            with urllib.request.urlopen(url + params) as response:
                data = json.loads(response.read().decode())
                
            results = data.get('results', [])
            if results:
                return results[0]
            return None
        except Exception as e:
            print(f"TMDB search error: {e}")
            return None
    
    def search_tv(self, title: str, year: int = None) -> Optional[Dict]:
        """Search TMDB for a TV show."""
        if not self.tmdb_api_key:
            return None
        
        try:
            url = f"{self.TMDB_BASE_URL}/search/tv"
            params = f"?api_key={self.tmdb_api_key}&query={urllib.parse.quote(title)}"
            if year:
                params += f"&first_air_date_year={year}"
            
            with urllib.request.urlopen(url + params) as response:
                data = json.loads(response.read().decode())
                
            results = data.get('results', [])
            if results:
                return results[0]
            return None
        except Exception as e:
            print(f"TMDB search error: {e}")
            return None
    
    def get_movie_poster(self, tmdb_id: str) -> Optional[str]:
        """Get poster URL for a movie by TMDB ID."""
        if not self.tmdb_api_key:
            return None
        
        try:
            url = f"{self.TMDB_BASE_URL}/movie/{tmdb_id}?api_key={self.tmdb_api_key}"
            with urllib.request.urlopen(url) as response:
                data = json.loads(response.read().decode())
            
            poster_path = data.get('poster_path')
            if poster_path:
                return f"{self.TMDB_IMAGE_URL}/w500{poster_path}"
            return None
        except Exception as e:
            print(f"TMDB movie details error: {e}")
            return None
    
    def get_tv_poster(self, tmdb_id: str) -> Optional[str]:
        """Get poster URL for a TV show by TMDB ID."""
        if not self.tmdb_api_key:
            return None
        
        try:
            url = f"{self.TMDB_BASE_URL}/tv/{tmdb_id}?api_key={self.tmdb_api_key}"
            with urllib.request.urlopen(url) as response:
                data = json.loads(response.read().decode())
            
            poster_path = data.get('poster_path')
            if poster_path:
                return f"{self.TMDB_IMAGE_URL}/w500{poster_path}"
            return None
        except Exception as e:
            print(f"TMDB TV details error: {e}")
            return None
    
    def download_poster(self, url: str, dest_path: str) -> bool:
        """Download a poster image."""
        try:
            # Create directory if needed
            os.makedirs(os.path.dirname(dest_path), exist_ok=True)
            
            # Download image
            urllib.request.urlretrieve(url, dest_path)
            return True
        except Exception as e:
            print(f"Download error: {e}")
            return False
    
    def extract_frame(self, video_path: str, output_path: str, 
                      time_percent: float = 0.1) -> bool:
        """
        Extract a frame from video as fallback poster.
        
        Args:
            video_path: Path to video file
            output_path: Path for output image
            time_percent: Percentage into video (0.0-1.0)
        
        Returns:
            True if successful
        """
        try:
            # Get video duration
            duration = self._get_video_duration(video_path)
            if not duration:
                time_seconds = 30  # Default to 30 seconds
            else:
                time_seconds = duration * time_percent
            
            # Extract frame
            cmd = [
                self.ffmpeg_path,
                '-ss', str(time_seconds),
                '-i', video_path,
                '-vframes', '1',
                '-vf', f'scale={self.POSTER_WIDTH}:{self.POSTER_HEIGHT}:force_original_aspect_ratio=decrease,pad={self.POSTER_WIDTH}:{self.POSTER_HEIGHT}:(ow-iw)/2:(oh-ih)/2',
                '-y',  # Overwrite
                output_path
            ]
            
            result = subprocess.run(cmd, capture_output=True)
            return result.returncode == 0
        except Exception as e:
            print(f"Frame extraction error: {e}")
            return False
    
    def _get_video_duration(self, video_path: str) -> Optional[float]:
        """Get video duration in seconds."""
        try:
            cmd = [
                self.ffprobe_path,
                '-v', 'error',
                '-show_entries', 'format=duration',
                '-of', 'default=noprint_wrappers=1:nokey=1',
                video_path
            ]
            result = subprocess.run(cmd, capture_output=True, text=True)
            return float(result.stdout.strip())
        except Exception:
            return None
    
    def generate_poster(self, title: str, media_type: str, year: int = None,
                        video_path: str = None, output_path: str = None) -> Tuple[bool, str]:
        """
        Generate a poster for media.
        
        Args:
            title: Media title
            media_type: 'movie' or 'tv'
            year: Release year
            video_path: Path to video file (for frame extraction)
            output_path: Path to save poster
        
        Returns:
            Tuple of (success, message)
        """
        if not output_path:
            return False, "No output path specified"
        
        # Try TMDB first
        if self.tmdb_api_key:
            if media_type == 'movie':
                result = self.search_movie(title, year)
            else:
                result = self.search_tv(title, year)
            
            if result:
                tmdb_id = result.get('id')
                poster_url = f"{self.TMDB_IMAGE_URL}/w500{result.get('poster_path', '')}"
                
                if poster_url:
                    if self.download_poster(poster_url, output_path):
                        return True, f"Downloaded poster from TMDB"
        
        # Fallback to frame extraction
        if video_path and os.path.exists(video_path):
            if self.extract_frame(video_path, output_path):
                return True, f"Extracted frame from video"
        
        return False, "Could not generate poster"
    
    def get_poster_for_media(self, media_info: Dict, video_path: str = None,
                             output_dir: str = None) -> Optional[str]:
        """
        Get or generate poster for media.
        
        Args:
            media_info: Dict with title, year, media_type
            video_path: Path to video file (optional)
            output_dir: Directory to save poster
        
        Returns:
            Path to poster or None
        """
        title = media_info.get('title', '')
        year = media_info.get('year')
        media_type = media_info.get('media_type', 'movie')
        
        # Generate output path
        safe_title = "".join(c if c.isalnum() or c in ' -_' else '' for c in title)
        filename = f"{safe_title}_{year or ''}.jpg"
        output_path = os.path.join(output_dir or self.cache_dir, filename)
        
        # Check if already exists
        if os.path.exists(output_path):
            return output_path
        
        # Generate poster
        success, msg = self.generate_poster(
            title=title,
            media_type=media_type,
            year=year,
            video_path=video_path,
            output_path=output_path
        )
        
        if success:
            return output_path
        return None


# CLI interface
if __name__ == "__main__":
    import sys
    
    if len(sys.argv) < 2:
        print("Poster Generator - Generate poster images for Plex")
        print()
        print("Usage:")
        print("  poster_generator.py search movie <title> [year]")
        print("  poster_generator.py search tv <title> [year]")
        print("  poster_generator.py extract <video> <output>")
        print()
        print("Requires TMDB_API_KEY environment variable for TMDB lookup")
        sys.exit(1)
    
    # Get API key from environment
    tmdb_key = os.environ.get('TMDB_API_KEY')
    
    generator = PosterGenerator(tmdb_api_key=tmdb_key)
    
    command = sys.argv[1]
    
    if command == 'search':
        if len(sys.argv) < 4:
            print("Usage: poster_generator.py search <movie|tv> <title> [year]")
            sys.exit(1)
        
        media_type = sys.argv[2]
        title = sys.argv[3]
        year = int(sys.argv[4]) if len(sys.argv) > 4 else None
        
        if media_type == 'movie':
            result = generator.search_movie(title, year)
        else:
            result = generator.search_tv(title, year)
        
        if result:
            print(f"Title: {result.get('title') or result.get('name')}")
            print(f"Year: {result.get('release_date', result.get('first_air_date', ''))[:4]}")
            print(f"Overview: {result.get('overview', '')[:100]}...")
            if result.get('poster_path'):
                print(f"Poster: https://image.tmdb.org/t/p/w500{result.get('poster_path')}")
        else:
            print("No results found")
    
    elif command == 'extract':
        if len(sys.argv) < 4:
            print("Usage: poster_generator.py extract <video> <output>")
            sys.exit(1)
        
        video_path = sys.argv[2]
        output_path = sys.argv[3]
        
        if generator.extract_frame(video_path, output_path):
            print(f"Frame extracted to {output_path}")
        else:
            print("Failed to extract frame")