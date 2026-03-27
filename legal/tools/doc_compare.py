#!/usr/bin/env python3
"""
Legal Document Comparison Tool
Takes two text inputs (files or strings) and generates a redline-style
diff to highlight material changes. Useful for comparing contract versions,
drafts, or amended statutes.
"""

import sys
import argparse
import difflib
from pathlib import Path

def generate_diff(text1: str, text2: str, output_format: str = 'text') -> str:
    """Generate a diff between two texts."""
    lines1 = text1.splitlines(keepends=True)
    lines2 = text2.splitlines(keepends=True)
    
    if output_format == 'html':
        # Generate an HTML table diff
        html_diff = difflib.HtmlDiff(wrapcolumn=80)
        return html_diff.make_file(lines1, lines2, context=True, numlines=5)
        
    elif output_format == 'unified':
        # Standard unified diff format
        diff = difflib.unified_diff(
            lines1, lines2, 
            fromfile='Original', tofile='Modified', 
            n=3
        )
        return "".join(diff)
        
    else:
        # Ndiff produces a human-readable text block with inline +/-
        diff = difflib.ndiff(lines1, lines2)
        return "".join(diff)

def main():
    parser = argparse.ArgumentParser(description="Legal Document Comparison Tool")
    parser.add_argument("file1", help="Path to original file")
    parser.add_argument("file2", help="Path to modified file")
    parser.add_argument("--format", choices=['text', 'unified', 'html'], default='unified')
    parser.add_argument("--out", help="Output file path (optional)")
    args = parser.parse_args()

    try:
        text1 = Path(args.file1).read_text(encoding='utf-8')
        text2 = Path(args.file2).read_text(encoding='utf-8')
    except Exception as e:
        print(f"Error reading files: {e}", file=sys.stderr)
        sys.exit(1)

    result = generate_diff(text1, text2, output_format=args.format)
    
    if args.out:
        Path(args.out).write_text(result, encoding='utf-8')
        print(f"Diff saved to {args.out}")
    else:
        print(result)

if __name__ == "__main__":
    main()
