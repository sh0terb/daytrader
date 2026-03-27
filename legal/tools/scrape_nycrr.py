#!/usr/bin/env python3
"""
NYS Regulations (NYCRR) Scraper
Crawls Cornell LII URLs from the legalrip dataset to backfill full text
for NYCRR regulations.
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
INDEX_FILE = "/home/sh0ter/.openclaw/workspace/legal/datasets/legalrip-export-2026-03-10.jsonl"

def get_single_embedding(text: str) -> list[float]:
    for attempt in range(3):
        try:
            resp = requests.post(
                f"{OLLAMA_HOST}/api/embed", 
                json={"model": EMBED_MODEL, "input": text}, 
                timeout=30
            )
            if "embeddings" in resp.json():
                return resp.json()["embeddings"][0]
        except Exception:
            time.sleep(1)
    return []

def scrape_cornell_lii(url: str, session: requests.Session) -> str:
    """Extract regulation text from a Cornell LII page."""
    try:
        r = session.get(url, timeout=10)
        r.raise_for_status()
        soup = BeautifulSoup(r.text, "html.parser")
        
        # Cornell LII text is usually inside <main> or nested divs
        content = soup.find("main") or soup.find("div", class_="content")
        if not content:
            return ""
            
        text_blocks = []
        for p in content.find_all(['p', 'div', 'li']):
            # Filter out navigation/header garbage
            class_list = p.get('class', [])
            if any('menu'in cls.lower() or 'nav' in cls.lower() for cls in class_list):
                continue
                
            text = p.get_text(" ", strip=True)
            if text and len(text) > 20: 
                text_blocks.append(text)
                
        return "\n\n".join(text_blocks)
    except Exception as e:
        print(f"  ✗ Failed to scrape {url}: {e}")
        return ""

def main(limit: int = 100):
    print("═══ Backfilling NYCRR Regulations from Cornell LII ═══")
    
    try:
        client = chromadb.HttpClient(host=CHROMA_HOST, port=CHROMA_PORT)
        col = client.get_or_create_collection("nys_regulations")
    except Exception as e:
        print(f"✗ ChromaDB failed: {e}")
        return

    # Find NYCRR stubs needing text
    stubs = []
    with open(INDEX_FILE, 'r') as f:
        for line in f:
            if '"ny-regulations-lii"' in line:
                d = json.loads(line)
                url = d.get("link_to_record", "")
                if url and "cornell.edu" in url and d.get("is_index") == 1:
                    stubs.append({
                        "id": d["id"],
                        "title": d.get("title", ""),
                        "citation": d.get("citation", ""),
                        "url": url
                    })
                    
    print(f"▸ Found {len(stubs)} NYCRR index stubs in dataset.")
    
    session = requests.Session()
    session.headers.update({"User-Agent": "NYS Legal Research Agent / Academic Tool"})
    
    count = 0
    for stub in stubs[:limit]:
        print(f"Scraping {stub['citation']}... ({stub['url']})")
        text = scrape_cornell_lii(stub["url"], session)
        
        if not text:
            time.sleep(1)
            continue
            
        emb = get_single_embedding(text)
        if emb:
            try:
                col.upsert(
                    ids=[f"nycrr-{stub['id']}"],
                    embeddings=[emb],
                    documents=[text],
                    metadatas=[{
                        "title": stub["title"], 
                        "citation": stub["citation"], 
                        "url": stub["url"],
                        "is_full_text": True
                    }]
                )
                count += 1
            except Exception as e:
                print(f"  ✗ Save failed: {e}")
                
        time.sleep(1) # Rate limit to avoid IP block
        
    print(f"✓ Backfilled {count} NYCRR regulations.")

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--limit", type=int, default=100)
    args = parser.parse_args()
    main(args.limit)
