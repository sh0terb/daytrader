#!/usr/bin/env python3
"""
NYS Criminal Jury Instructions (CJI) Scraper
Parses CJI links from the legalrip export, deeply crawls nycourts.gov/judges/cji,
extracts the jury charge text, and indexes it into ChromaDB.
"""

import json
import time
import argparse
import requests
from bs4 import BeautifulSoup
from urllib.parse import urljoin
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
            resp = requests.post(f"{OLLAMA_HOST}/api/embed", json={"model": EMBED_MODEL, "input": text}, timeout=30)
            if "embeddings" in resp.json():
                return resp.json()["embeddings"][0]
        except Exception:
            time.sleep(1)
    return []

def scrape_cji_page(url: str, session: requests.Session) -> str:
    """Download and extract main text from a CJI page."""
    try:
        r = session.get(url, timeout=10)
        r.raise_for_status()
        soup = BeautifulSoup(r.text, "html.parser")
        
        # Text is usually in paragraphs or blockquotes inside main div
        content = soup.find("div", id="content") or soup.find("body")
        if not content:
            return ""
            
        text_blocks = []
        for p in content.find_all(['p', 'blockquote', 'li']):
            text = p.get_text(" ", strip=True)
            if text and len(text) > 20: 
                text_blocks.append(text)
                
        return "\n\n".join(text_blocks)
    except Exception as e:
        print(f"  ✗ Failed to scrape {url}: {e}")
        return ""

def discover_subpages(hub_url: str, session: requests.Session) -> list[str]:
    """Find links to actual jury instructions from an article hub page."""
    subpages = []
    try:
        r = session.get(hub_url, timeout=10)
        r.raise_for_status()
        soup = BeautifulSoup(r.text, "html.parser")
        
        for a in soup.find_all('a', href=True):
            href = a['href']
            # Only follow PDF or links within the same directory level (usually instructions)
            if href.endswith(".shtml") and not href.startswith("http") and "/" not in href:
                subpages.append(urljoin(hub_url, href))
    except Exception:
        pass
    return list(set(subpages))

def main(limit: int = 10):
    print("═══ Scraping Criminal Jury Instructions (CJI) ═══")
    
    try:
        client = chromadb.HttpClient(host=CHROMA_HOST, port=CHROMA_PORT)
        col = client.get_or_create_collection("nys_jury_instructions")
    except Exception as e:
        print(f"✗ ChromaDB failed: {e}")
        return

    # 1. Load CJI hubs from legalrip export
    hubs = []
    with open(INDEX_FILE, 'r') as f:
        for line in f:
            if '"ny-cji"' in line:
                d = json.loads(line)
                hubs.append({
                    "title": d.get("title", "Unknown Article"),
                    "url": d.get("link_to_record", "")
                })

    print(f"▸ Found {len(hubs)} CJI article hubs in local dataset.")
    
    session = requests.Session()
    session.headers.update({"User-Agent": "NYS Legal Research Agent / Academic Tool"})
    
    count = 0
    for hub in hubs:
        if not hub["url"]: continue
        
        print(f"Scanning Article: {hub['title']}")
        subpages = discover_subpages(hub["url"], session)
        
        for sp in subpages:
            if count >= limit:
                print("Hit limit. Stopping.")
                return
                
            print(f"  Scraping: {sp}")
            text = scrape_cji_page(sp, session)
            if not text:
                continue
                
            # Embed and save
            emb = get_single_embedding(text)
            if emb:
                doc_id = f"cji-{sp.split('/')[-1].replace('.shtml','')}"
                try:
                    col.upsert(
                        ids=[doc_id],
                        embeddings=[emb],
                        documents=[text],
                        metadatas=[{"title": hub["title"], "url": sp, "type": "cji"}]
                    )
                    count += 1
                except Exception as e:
                    print(f"  ✗ Save failed: {e}")
            
            time.sleep(1) # Polite scraping

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--limit", type=int, default=10)
    args = parser.parse_args()
    main(args.limit)
