#!/usr/bin/env python3
"""
Media Agent - Daily Report Module

Generates and sends daily status reports at 9:00 AM EST.
"""

import os
import sys
import yaml
import json
import time
from datetime import datetime, timedelta
from pathlib import Path
from typing import Dict, List, Any

# Add skill to path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from lib.qbittorrent import qBittorrentClient
from commands import get_agent

class DailyReport:
    """Generates daily status reports for the Media Agent."""
    
    def __init__(self, config_path: str = None):
        """Initialize the daily report generator."""
        if config_path is None:
            config_path = os.path.join(os.path.dirname(__file__), "config.yaml")
        
        with open(config_path, 'r') as f:
            self.config = yaml.safe_load(f)
        
        self.agent = get_agent()
        self.qbit = self.agent.qbit
        self.report_time = self.config.get('monitoring', {}).get('daily_report_time', '09:00')
        self.discord_channel = self.config.get('discord', {}).get('notification_channel', 'media')
    
    def generate_report(self) -> Dict[str, Any]:
        """Generate a comprehensive daily report."""
        report = {
            'timestamp': datetime.now().isoformat(),
            'downloads': self._get_download_status(),
            'disk_space': self._get_disk_space(),
            'summary': {}
        }
        
        # Generate summary statistics
        report['summary'] = self._generate_summary(report)
        
        return report
    
    def _get_download_status(self) -> Dict[str, List[Dict]]:
        """Get download status from qBittorrent."""
        try:
            torrents = self.qbit.get_torrents()
            
            # Categorize torrents
            completed = []
            active = []
            stalled = []
            
            stalled_threshold = self.config.get('qbittorrent', {}).get('stalled_threshold', 3600)
            
            for torrent in torrents:
                torrent_info = {
                    'name': torrent.name,
                    'size': torrent.size,
                    'progress': torrent.progress,
                    'eta': torrent.eta,
                    'category': torrent.category,
                    'added_on': torrent.added_on
                }
                
                if torrent.state == 'uploading':
                    completed.append(torrent_info)
                elif torrent.state in ['downloading', 'stalledDL']:
                    if torrent.eta and torrent.eta > stalled_threshold:
                        stalled.append(torrent_info)
                    else:
                        active.append(torrent_info)
            
            return {
                'completed': completed,
                'active': active,
                'stalled': stalled,
                'total': len(torrents)
            }
        except Exception as e:
            print(f"Error getting download status: {e}")
            return {'completed': [], 'active': [], 'stalled': [], 'total': 0}
    
    def _get_disk_space(self) -> List[Dict[str, Any]]:
        """Check disk space on all storage paths."""
        disk_status = []
        
        # Check downloads directory
        downloads_path = self.config.get('storage', {}).get('downloads', '')
        if downloads_path and os.path.exists(downloads_path):
            disk_status.append(self._check_path(downloads_path, 'downloads'))
        
        # Check media storage paths
        media_paths = self.config.get('storage', {}).get('media', [])
        for storage in media_paths:
            path = storage.get('path', '')
            if path and os.path.exists(path):
                status = self._check_path(path, storage.get('categories', ['media']))
                status['priority'] = storage.get('priority', 1)
                status['min_free_gb'] = storage.get('min_free_gb', 50)
                disk_status.append(status)
        
        return disk_status
    
    def _check_path(self, path: str, categories: List[str]) -> Dict[str, Any]:
        """Check disk space for a specific path."""
        try:
            stat = os.statvfs(path)
            total_gb = (stat.f_blocks * stat.f_frsize) / (1024**3)
            free_gb = (stat.f_bavail * stat.f_frsize) / (1024**3)
            used_percent = ((total_gb - free_gb) / total_gb) * 100
            
            return {
                'path': path,
                'categories': categories,
                'total_gb': round(total_gb, 2),
                'free_gb': round(free_gb, 2),
                'used_percent': round(used_percent, 2),
                'alert': used_percent > self.config.get('monitoring', {}).get('disk_alert_threshold', 85)
            }
        except Exception as e:
            print(f"Error checking path {path}: {e}")
            return {
                'path': path,
                'categories': categories,
                'error': str(e)
            }
    
    def _generate_summary(self, report: Dict[str, Any]) -> Dict[str, Any]:
        """Generate summary statistics from the report."""
        downloads = report['downloads']
        disk_space = report['disk_space']
        
        summary = {
            'downloads_completed_24h': len(downloads['completed']),
            'downloads_active': len(downloads['active']),
            'downloads_stalled': len(downloads['stalled']),
            'disk_alerts': len([d for d in disk_space if d.get('alert', False)]),
            'total_disk_gb': sum(d.get('total_gb', 0) for d in disk_space),
            'total_free_gb': sum(d.get('free_gb', 0) for d in disk_space)
        }
        
        return summary
    
    def format_discord_report(self, report: Dict[str, Any]) -> str:
        """Format the report for Discord."""
        summary = report['summary']
        downloads = report['downloads']
        disk_space = report['disk_space']
        
        # Build the report message
        lines = []
        lines.append("📊 **Media Agent Daily Report**")
        lines.append(f"📅 {datetime.now().strftime('%A, %B %d, %Y')}")
        lines.append("")
        
        # Downloads section
        lines.append("🔄 **Downloads Status**")
        lines.append(f"✅ Completed (24h): {summary['downloads_completed_24h']}")
        lines.append(f"⏳ Active: {summary['downloads_active']}")
        lines.append(f"🐌 Stalled: {summary['downloads_stalled']}")
        lines.append("")
        
        # Show stalled downloads if any
        if downloads['stalled']:
            lines.append("⚠️ **Stalled Downloads (need attention):**")
            for torrent in downloads['stalled'][:3]:  # Show top 3
                lines.append(f"   • {torrent['name'][:50]}...")
            if len(downloads['stalled']) > 3:
                lines.append(f"   ... and {len(downloads['stalled']) - 3} more")
            lines.append("")
        
        # Disk space section
        lines.append("💾 **Disk Space**")
        for disk in disk_space:
            if 'error' in disk:
                lines.append(f"❌ {disk['path']}: Error - {disk['error']}")
            else:
                status = "🚨" if disk.get('alert', False) else "✅"
                lines.append(f"{status} {disk['path']}: {disk['free_gb']}GB free ({disk['used_percent']}% used)")
        lines.append("")
        
        # Summary
        lines.append("📈 **Summary**")
        lines.append(f"   Total Storage: {summary['total_disk_gb']:.1f} GB")
        lines.append(f"   Free Space: {summary['total_free_gb']:.1f} GB")
        if summary['disk_alerts'] > 0:
            lines.append(f"   🚨 {summary['disk_alerts']} disk alerts")
        lines.append("")
        
        lines.append("Use `!status` for detailed download info or `!space` for disk details")
        
        return "\n".join(lines)
    
    def send_discord_report(self, report: Dict[str, Any]) -> bool:
        """Send the report to Discord."""
        try:
            # Import Discord webhook or notification system
            # This would integrate with the existing Discord notification system
            message = self.format_discord_report(report)
            
            # For now, just print to console
            # In production, this would send to Discord webhook
            print(f"[Daily Report] {datetime.now().isoformat()}")
            print(message)
            print("-" * 50)
            
            return True
        except Exception as e:
            print(f"Error sending Discord report: {e}")
            return False
    
    def run(self) -> bool:
        """Generate and send the daily report."""
        try:
            print(f"[Daily Report] Generating report for {datetime.now().date()}")
            
            report = self.generate_report()
            success = self.send_discord_report(report)
            
            if success:
                print("[Daily Report] Report sent successfully")
            else:
                print("[Daily Report] Failed to send report")
            
            return success
        except Exception as e:
            print(f"[Daily Report] Error generating report: {e}")
            return False


def main():
    """Main entry point for the daily report."""
    config_path = os.path.join(os.path.dirname(__file__), "config.yaml")
    reporter = DailyReport(config_path)
    return reporter.run()


if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)