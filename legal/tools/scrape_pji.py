#!/usr/bin/env python3
"""
NYS Pattern Jury Instructions (PJI) Civil Scraper
Basic extraction tool. Since complete PJI is proprietary, this targets
the official NY Courts PJI updates site or a provided Archive.org URL.
"""

import json
import time
import argparse
import requests
from bs4 import BeautifulSoup
import chromadb

# ── Configuration ──────────────────────────────────────────────
CHROMA_HOST = "localhost"
CHROMA_PORT = 8200
OLLAMA_HOST = "http://localhost:11434"
EMBED_MODEL = "nomic-embed-text"

def get_single_embedding(text: str) -> list[float]:
    for attempt in range(3):
        try:
            resp = requests.post(f"{OLLAMA_HOST}/api/embed", json={"model": EMBED_MODEL, "input": text}, timeout=30)
            if "embeddings" in resp.json():
                return resp.json()["embeddings"][0]
        except Exception:
            time.sleep(1)
    return []

def scrape_pji(url: str, is_archive: bool = False):
    """Fallback scraper for PJI updates."""
    print(f"═══ Scraping PJI content from {url} ═══")
    
    try:
        client = chromadb.HttpClient(host=CHROMA_HOST, port=CHROMA_PORT)
        col = client.get_or_create_collection("nys_jury_instructions")
    except Exception as e:
        print(f"✗ ChromaDB failed: {e}")
        return
        
    session = requests.Session()
    session.headers.update({"User-Agent": "NYS Legal Research Agent / Academic Tool"})
    
    try:
        r = session.get(url, timeout=10)
        r.raise_for_status()
        soup = BeautifulSoup(r.text, "html.parser")
        
        # PJI updates are often provided as PDF links or raw HTML text blocks.
        # This basic block handles HTML paragraphs:
        content_blocks = []
        for p in soup.find_all(['p', 'div', 'td']):
            text = p.get_text(" ", strip=True)
            if "PJI" in text and len(text) > 40:
                content_blocks.append(text)
                
        print(f"▸ Found {len(content_blocks)} potential PJI text blocks.")
        
        count = 0
        for i, block in enumerate(content_blocks):
            emb = get_single_embedding(block)
            if emb:
                doc_id = f"pji-extract-{i}-{int(time.time())}"
                col.upsert(
                    ids=[doc_id],
                    embeddings=[emb],
                    documents=[block],
                    metadatas=[{"title": f"PJI Extract {i}", "url": url, "type": "pji"}]
                )
                count += 1
                
        print(f"✓ Indexed {count} PJI chunks.")
        
    except Exception as e:
        print(f"✗ Scraping failed: {e}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--url", type=str, default="https://ww2.nycourts.gov/reporter/pji.shtml", help="Source URL")
    args = parser.parse_args()
    
    is_archive = "archive.org" in args.url.lower()
    scrape_pji(args.url, is_archive)
