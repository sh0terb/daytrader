#!/usr/bin/env python3
"""
Media Agent Command Handler

This module provides command handling for the Media Agent.
It can be imported and called from OpenClaw's main message handler.
"""

import os
import sys

# Add skill to path
SKILL_PATH = os.path.dirname(os.path.abspath(__file__))
if SKILL_PATH not in sys.path:
    sys.path.insert(0, SKILL_PATH)

from media_agent import MediaAgent, handle_command

# Global agent instance (lazy loaded)
_agent = None

def get_agent():
    """Get or create the Media Agent instance."""
    global _agent
    if _agent is None:
        config_path = os.path.join(SKILL_PATH, "config.yaml")
        _agent = MediaAgent(config_path)
    return _agent


# Command definitions for OpenClaw
COMMANDS = {
    "status": {
        "usage": "!status",
        "description": "Show all active downloads with ETAs",
        "handler": lambda args: get_agent().get_status()
    },
    "search": {
        "usage": "!search <query> [category]",
        "description": "Search for torrents",
        "handler": lambda args: get_agent().search(args) if args else "Usage: !search <query>"
    },
    "download": {
        "usage": "!download <id> [category]",
        "description": "Download from search results",
        "handler": lambda args: handle_download(args)
    },
    "add": {
        "usage": "!add <url> [category]",
        "description": "Download from magnet link or URL",
        "handler": lambda args: handle_add(args)
    },
    "cancel": {
        "usage": "!cancel <id> [delete]",
        "description": "Cancel a download",
        "handler": lambda args: handle_cancel(args)
    },
    "pause": {
        "usage": "!pause <id>",
        "description": "Pause a download",
        "handler": lambda args: get_agent().pause(int(args.split()[0])) if args else "Usage: !pause <id>"
    },
    "resume": {
        "usage": "!resume <id>",
        "description": "Resume a download",
        "handler": lambda args: get_agent().resume(int(args.split()[0])) if args else "Usage: !resume <id>"
    },
    "space": {
        "usage": "!space",
        "description": "Show disk space on media drives",
        "handler": lambda args: get_agent().get_disk_space()
    },
    "torrents": {
        "usage": "!torrents",
        "description": "Show all torrents summary",
        "handler": lambda args: get_agent().get_all_torrents()
    },
    "mhelp": {
        "usage": "!mhelp",
        "description": "Show Media Agent help",
        "handler": lambda args: get_help()
    }
}


def handle_download(args):
    """Handle download command."""
    if not args:
        return "Usage: !download <id> [category]\nExample: !download 1 movies"
    parts = args.split(maxsplit=1)
    try:
        selection = int(parts[0])
        category = parts[1] if len(parts) > 1 else None
        return get_agent().download(selection, category)
    except ValueError:
        return "❌ Invalid selection. Use a number from search results."


def handle_add(args):
    """Handle add command."""
    if not args:
        return "Usage: !add <url> [category]\nExample: !add magnet:?xt=... movies"
    parts = args.split(maxsplit=1)
    url = parts[0]
    category = parts[1] if len(parts) > 1 else None
    return get_agent().download_url(url, category)


def handle_cancel(args):
    """Handle cancel command."""
    if not args:
        return "Usage: !cancel <id> [delete]\nExample: !cancel 1 delete"
    parts = args.split()
    try:
        torrent_id = int(parts[0])
        delete_files = len(parts) > 1 and parts[1].lower() == "delete"
        return get_agent().cancel(torrent_id, delete_files)
    except ValueError:
        return "❌ Invalid ID. Use a number from !status."


def get_help():
    """Get help text."""
    return """📚 **Media Agent Commands:**

**Download Management:**
• `!status` - Show active downloads with ETAs
• `!search <query>` - Search for torrents
• `!download <id>` - Download from search results
• `!add <url>` - Download from magnet/URL
• `!cancel <id>` - Cancel download
• `!pause <id>` - Pause download
• `!resume <id>` - Resume download

**Storage:**
• `!space` - Show disk space
• `!torrents` - Show all torrents

**Examples:**
• `!search inception 4k`
• `!download 1 movies`
• `!add magnet:?xt=urn:btih:... movies`
"""


def process_command(message: str) -> str:
    """
    Process a command message and return the response.
    
    Args:
        message: The command message (e.g., "!status" or "!search matrix")
    
    Returns:
        Response string to send back to the user
    """
    message = message.strip()
    
    # Check if it's a command
    if not message.startswith("!"):
        return None
    
    # Parse command and args
    parts = message.split(maxsplit=1)
    command = parts[0].lower().lstrip("!")
    args = parts[1] if len(parts) > 1 else ""
    
    # Look up command
    if command in COMMANDS:
        try:
            return COMMANDS[command]["handler"](args)
        except Exception as e:
            return f"❌ Error processing command: {e}"
    else:
        return None  # Not a media command


# For direct invocation
if __name__ == "__main__":
    import sys
    if len(sys.argv) > 1:
        cmd = " ".join(sys.argv[1:])
        result = process_command(cmd)
        if result:
            print(result)
        else:
            print(f"Unknown command: {cmd}")
    else:
        # Interactive mode
        print("Media Agent Command Handler")
        print("Type commands (e.g., !status) or 'quit' to exit")
        print()
        while True:
            try:
                cmd = input("> ").strip()
                if cmd.lower() == "quit":
                    break
                result = process_command(cmd)
                if result:
                    print(result)
                    print()
                else:
                    print(f"Unknown command: {cmd}")
                    print()
            except EOFError:
                break