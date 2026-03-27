#!/usr/bin/env python3
"""
One-Time Organization Script

Organizes existing files in the downloads folder:
1. Scans all video files
2. Renames files according to naming convention
3. Moves to appropriate category folders
4. Generates posters for Plex
5. Triggers Plex library scan

Usage:
    python organize_existing.py [--dry-run] [--no-posters]
"""

import os
import sys
import argparse
from pathlib import Path
from datetime import datetime

# Add parent directory to path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from lib.organizer import FileOrganizer
from lib.media_mover import MediaMover
from lib.poster_generator import PosterGenerator
from lib.plex import PlexClient

# Default configuration
DEFAULT_CONFIG = {
    'downloads': '/home/sh0ter/downloads',
    'media_dirs': [
        {
            'path': '/media/usb2/media',
            'categories': ['Movies', 'TV Shows', 'Anime', 'Music', 'Adult'],
            'priority': 1
        },
        {
            'path': '/media/usb1',
            'categories': ['Overflow'],
            'priority': 2
        }
    ],
    'categories': {
        'Movies': '/media/usb2/media/Movies',
        'TV': '/media/usb2/media/TV Shows',
        'TV Shows': '/media/usb2/media/TV Shows',
        'Anime': '/media/usb2/media/Anime',
        'Music': '/media/usb2/media/Music',
        'Adult': '/media/usb2/media/Adult',
    },
    'plex': {
        'host': 'localhost',
        'port': 32400,
        'token': 'Gh3XfRr6J3W9xJz3'
    },
    'tmdb_api_key': None  # Set via environment variable
}


class Organizer:
    """One-time organizer for existing files."""
    
    def __init__(self, config: dict, dry_run: bool = False, 
                 generate_posters: bool = True):
        """Initialize organizer."""
        self.config = config
        self.dry_run = dry_run
        self.generate_posters = generate_posters
        
        self.organizer = FileOrganizer()
        self.mover = MediaMover(config)
        
        if generate_posters:
            tmdb_key = config.get('tmdb_api_key') or os.environ.get('TMDB_API_KEY')
            self.poster_gen = PosterGenerator(tmdb_api_key=tmdb_key)
        else:
            self.poster_gen = None
        
        # Plex client
        plex_config = config.get('plex', {})
        if plex_config.get('token'):
            self.plex = PlexClient(
                host=plex_config.get('host', 'localhost'),
                port=plex_config.get('port', 32400),
                token=plex_config.get('token')
            )
        else:
            self.plex = None
        
        # Statistics
        self.stats = {
            'files_scanned': 0,
            'files_renamed': 0,
            'files_moved': 0,
            'posters_generated': 0,
            'errors': 0
        }
    
    def organize_downloads(self) -> dict:
        """Organize all files in downloads directory."""
        downloads_dir = self.config.get('downloads', '/home/sh0ter/downloads')
        
        print(f"📁 Scanning: {downloads_dir}")
        print(f"{'[DRY RUN] ' if self.dry_run else ''}")
        print()
        
        if not os.path.exists(downloads_dir):
            print(f"❌ Downloads directory not found: {downloads_dir}")
            return self.stats
        
        # Find all video files
        video_extensions = ['mkv', 'mp4', 'avi', 'mov', 'wmv', 'm4v', 'ts']
        
        for ext in video_extensions:
            for filepath in Path(downloads_dir).glob(f'**/*.{ext}'):
                self.stats['files_scanned'] += 1
                self._process_file(str(filepath))
        
        # Print summary
        self._print_summary()
        
        # Trigger Plex scan
        if not self.dry_run and self.plex:
            print("\n🎬 Triggering Plex library scan...")
            if self.plex.scan_all():
                print("✅ Plex scan initiated")
            else:
                print("⚠️  Plex scan failed")
        
        return self.stats
    
    def organize_directory(self, directory: str, category: str = None) -> dict:
        """Organize files in a specific directory."""
        print(f"📁 Organizing: {directory}")
        print(f"{'[DRY RUN] ' if self.dry_run else ''}")
        print()
        
        if not os.path.exists(directory):
            print(f"❌ Directory not found: {directory}")
            return self.stats
        
        # Find all video files
        video_extensions = ['mkv', 'mp4', 'avi', 'mov', 'wmv', 'm4v', 'ts']
        
        for ext in video_extensions:
            for filepath in Path(directory).glob(f'**/*.{ext}'):
                self.stats['files_scanned'] += 1
                self._process_file(str(filepath), category)
        
        self._print_summary()
        return self.stats
    
    def _process_file(self, filepath: str, category: str = None):
        """Process a single file."""
        try:
            # Parse file info
            info = self.organizer.parse_filename(os.path.basename(filepath))
            
            # Determine category
            if not category:
                category = self.organizer._guess_category(filepath, info)
            
            # Get destination directory
            dest_dir = self.mover.get_destination_dir(category, info)
            
            if not dest_dir:
                print(f"⚠️  No destination for: {os.path.basename(filepath)}")
                self.stats['errors'] += 1
                return
            
            # Generate new filename
            new_name = info.get_new_name()
            dest_path = os.path.join(dest_dir, new_name)
            
            # Check if already in place
            if os.path.abspath(filepath) == os.path.abspath(dest_path):
                print(f"✓ Already in place: {new_name}")
                return
            
            # Print action
            action = "Would move" if self.dry_run else "Moving"
            print(f"📦 {action}:")
            print(f"   From: {filepath}")
            print(f"   To:   {dest_path}")
            print(f"   Category: {category}")
            print(f"   Type: {info.media_type}")
            print()
            
            if self.dry_run:
                self.stats['files_moved'] += 1
                return
            
            # Create directory
            os.makedirs(dest_dir, exist_ok=True)
            
            # Move file
            import shutil
            shutil.move(filepath, dest_path)
            self.stats['files_moved'] += 1
            
            # Generate poster
            if self.generate_posters and self.poster_gen:
                poster_path = os.path.join(dest_dir, f"{os.path.splitext(new_name)[0]}.jpg")
                if not os.path.exists(poster_path):
                    success, msg = self.poster_gen.generate_poster(
                        title=info.title,
                        media_type=info.media_type,
                        year=info.year,
                        video_path=dest_path,
                        output_path=poster_path
                    )
                    if success:
                        self.stats['posters_generated'] += 1
                        print(f"   🖼️ Generated poster")
            
        except Exception as e:
            print(f"❌ Error processing {filepath}: {e}")
            self.stats['errors'] += 1
    
    def _print_summary(self):
        """Print organization summary."""
        print()
        print("=" * 60)
        print("📊 Organization Summary")
        print("=" * 60)
        print(f"Files Scanned:    {self.stats['files_scanned']}")
        print(f"Files Moved:      {self.stats['files_moved']}")
        print(f"Posters Generated: {self.stats['posters_generated']}")
        print(f"Errors:           {self.stats['errors']}")
        if self.dry_run:
            print()
            print("This was a DRY RUN. No files were actually moved.")
        print("=" * 60)


def main():
    """Main entry point."""
    parser = argparse.ArgumentParser(
        description='Organize existing media files'
    )
    parser.add_argument('--dry-run', action='store_true',
                       help='Show what would be done without actually moving files')
    parser.add_argument('--no-posters', action='store_true',
                       help='Skip poster generation')
    parser.add_argument('--directory', '-d', type=str,
                       help='Organize a specific directory instead of downloads')
    parser.add_argument('--category', '-c', type=str,
                       help='Force category for all files')
    parser.add_argument('--config', type=str,
                       help='Path to config file')
    
    args = parser.parse_args()
    
    # Load config (would normally load from file)
    config = DEFAULT_CONFIG.copy()
    
    # Create organizer
    organizer = Organizer(
        config=config,
        dry_run=args.dry_run,
        generate_posters=not args.no_posters
    )
    
    # Run organization
    if args.directory:
        organizer.organize_directory(args.directory, args.category)
    else:
        organizer.organize_downowns()


if __name__ == "__main__":
    main()