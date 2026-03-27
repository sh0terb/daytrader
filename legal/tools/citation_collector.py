#!/usr/bin/env python3
"""
NYS Citation Collector
Slow-crawl script to extract additional citations from slip opinions,
cross-referencing against ChromaDB and prepping missing ones for external
lookup (e.g. Westlaw NY Official Index).
"""

import json
import time
import argparse
import sqlite3
import chromadb
from pathlib import Path
from citation_formatter import extract_citations_from_text, CitationFormatter

# ── Configuration ──────────────────────────────────────────────
CHROMA_HOST = "localhost"
CHROMA_PORT = 8200
DB_PATH = "/home/sh0ter/.openclaw/workspace/legal/datasets/citation_index.sqlite"

# ── Setup SQLite Tracking DB ──────────────────────────────────
def setup_db():
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute('''
        CREATE TABLE IF NOT EXISTS citations (
            citation TEXT PRIMARY KEY,
            source_doc_count INTEGER DEFAULT 1,
            last_seen TEXT,
            is_resolved BOOLEAN DEFAULT 0,
            resolution_data TEXT
        )
    ''')
    conn.commit()
    return conn

# ── Harvest Process ───────────────────────────────────────────
def harvest_citations(limit: int = 100):
    """Scan NY Courts collection for citations in text."""
    print("═══ Harvesting Citations from Court Decisions ═══")
    
    try:
        chroma_client = chromadb.HttpClient(host=CHROMA_HOST, port=CHROMA_PORT)
        col = chroma_client.get_collection("nys_courts")
    except Exception as e:
        print(f"✗ Failed to connect to ChromaDB: {e}")
        return

    conn = setup_db()
    c = conn.cursor()
    
    # We just get documents up to the limit to parse
    # In a real run, this would stream through all records with an offset
    res = col.get(limit=limit, include=["documents", "metadatas"])
    
    if not res["ids"]:
        print("No documents found in nys_courts.")
        return
        
    total_docs = len(res["documents"])
    total_cites = 0
    unique_cites = set()
    
    print(f"▸ Scanning {total_docs} chunks for citations...")
    
    for i, doc in enumerate(res["documents"]):
        meta = res["metadatas"][i]
        cites = extract_citations_from_text(doc)
        
        for cite in cites:
            # Clean it up slightly
            clean_cite = cite.strip().replace("  ", " ")
            unique_cites.add(clean_cite)
            
            c.execute('''
                INSERT INTO citations (citation, last_seen)
                VALUES (?, datetime('now'))
                ON CONFLICT(citation) DO UPDATE SET 
                source_doc_count = source_doc_count + 1,
                last_seen = datetime('now')
            ''', (clean_cite,))
            
            total_cites += 1
            
        if (i+1) % 50 == 0:
            print(f"  Processed {i+1} chunks...")
            
    conn.commit()
    print(f"✓ Harvested {total_cites} total citations ({len(unique_cites)} unique) from {total_docs} doc chunks.")
    
# ── Verification Process ──────────────────────────────────────
def verify_against_chroma():
    """Check which harvested citations already exist in our DB."""
    print("\n═══ Verifying Citations against Local DB ═══")
    
    try:
        chroma_client = chromadb.HttpClient(host=CHROMA_HOST, port=CHROMA_PORT)
        courts_col = chroma_client.get_collection("nys_courts")
        stats_col = chroma_client.get_collection("nys_statutes")
    except Exception as e:
        print(f"✗ Failed to connect to ChromaDB: {e}")
        return
        
    conn = setup_db()
    c = conn.cursor()
    
    c.execute("SELECT citation FROM citations WHERE is_resolved = 0")
    unresolved = [r[0] for r in c.fetchall()]
    
    print(f"▸ Checking {len(unresolved)} unresolved citations...")
    
    resolved = 0
    cplr_finds = 0
    case_finds = 0
    
    for cite in unresolved:
        is_found = False
        
        if "CPLR" in cite or "CPL" in cite or "PEN" in cite:
            # Check statutes
            res = stats_col.get(where={"citation": cite}, limit=1)
            if res and res["ids"]:
                is_found = True
                cplr_finds += 1
        elif "Slip Op" in cite:
            # Check cases
            res = courts_col.get(where={"citation": cite}, limit=1)
            if res and res["ids"]:
                is_found = True
                case_finds += 1
                
        if is_found:
            c.execute("UPDATE citations SET is_resolved = 1, resolution_data = 'local_db' WHERE citation = ?", (cite,))
            resolved += 1
            
    conn.commit()
    print(f"✓ Resolved {resolved} citations locally ({cplr_finds} statutes, {case_finds} cases).")
    print(f"  {len(unresolved) - resolved} citations remain unresolved (need Westlaw/external scrape).")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--harvest", action="store_true", help="Harvest from ChromaDB")
    parser.add_argument("--limit", type=int, default=1000, help="Chunks to harvest")
    parser.add_argument("--verify", action="store_true", help="Verify unresolved against local DB")
    args = parser.parse_args()
    
    if args.harvest:
        harvest_citations(args.limit)
        
    if args.verify:
        verify_against_chroma()
        
    if not args.harvest and not args.verify:
        print("Specify --harvest or --verify")
