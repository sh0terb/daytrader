#!/usr/bin/env python3
"""
NYS Legal Document Ingestion Pipeline
Ingests statutes, court decisions, and regulations into ChromaDB for vector search.
Uses Ollama embeddings (embeddinggemma) for embedding generation.
"""

import json
import re
import sys
import time
import hashlib
import argparse
import requests
import chromadb

# ── Configuration ──────────────────────────────────────────────
CHROMA_HOST = "localhost"
CHROMA_PORT = 8200
OLLAMA_HOST = "http://localhost:11434"
EMBED_MODEL = "nomic-embed-text"
DATA_DIR = "/home/sh0ter/.openclaw/workspace/legal/datasets"

# Litigation-priority law codes
PRIORITY_CODES = {"CVP", "CPL", "PEN", "JUD", "RPP", "EPT", "LAB", "GOL", "GBS", "EXC", "VTL"}

MAX_CHUNK_CHARS = 1800  # Max chars per chunk for embedding
CHROMA_BATCH = 50  # ChromaDB upsert batch (larger is fine, it's fast)


# ── Helpers ────────────────────────────────────────────────────

def get_single_embedding(text: str, retries: int = 3) -> list[float]:
    """Get embedding for a single text via Ollama with retry."""
    for attempt in range(retries):
        try:
            resp = requests.post(
                f"{OLLAMA_HOST}/api/embed",
                json={"model": EMBED_MODEL, "input": text},
                timeout=120
            )
            resp.raise_for_status()
            data = resp.json()
            if "embeddings" in data:
                return data["embeddings"][0]
            raise ValueError(f"Unexpected response: {list(data.keys())}")
        except (requests.Timeout, requests.ConnectionError) as e:
            if attempt < retries - 1:
                time.sleep(1)
            else:
                raise
    return []  # unreachable



def chunk_text(text: str, max_chars: int = MAX_CHUNK_CHARS) -> list[str]:
    """Split text into chunks, preferring paragraph/section boundaries."""
    if not text or len(text) <= max_chars:
        return [text] if text else []

    chunks = []
    # Try splitting on section markers
    sections = re.split(r'\n(?=§|\d+\.)', text)
    current = ""

    for section in sections:
        if len(current) + len(section) <= max_chars:
            current += section
        else:
            if current:
                chunks.append(current.strip())
            if len(section) > max_chars:
                # Split on paragraphs
                paragraphs = section.split('\n\n')
                para_buf = ""
                for para in paragraphs:
                    if len(para_buf) + len(para) <= max_chars:
                        para_buf += "\n\n" + para if para_buf else para
                    else:
                        if para_buf:
                            chunks.append(para_buf.strip())
                        if len(para) > max_chars:
                            for i in range(0, len(para), max_chars):
                                chunks.append(para[i:i + max_chars].strip())
                            para_buf = ""
                        else:
                            para_buf = para
                current = para_buf if para_buf else ""
            else:
                current = section

    if current:
        chunks.append(current.strip())

    return [c for c in chunks if c]


def make_id(text: str) -> str:
    return hashlib.sha256(text.encode()).hexdigest()[:16]


def extract_law_code(url: str) -> str:
    m = re.search(r'/laws/([A-Z]+)/', url)
    return m.group(1) if m else "UNK"


def extract_section(url: str) -> str:
    m = re.search(r'/laws/[A-Z]+/([\w\-\.]+)', url)
    return m.group(1) if m else ""


# ── Ingestors ──────────────────────────────────────────────────

def ingest_statutes(collection, priority_only: bool = False,
                    limit: int = None, start_code: str = None):
    """Ingest NY statutes into ChromaDB."""
    print("\n═══ Ingesting NY Statutes ═══")
    filepath = f"{DATA_DIR}/ny_statutes_dataset.jsonl"

    records = []
    skipped = 0
    started = start_code is None

    with open(filepath) as f:
        for line in f:
            d = json.loads(line)
            text = d.get("text", "")
            if not text or len(text) < 20:
                skipped += 1
                continue

            law_code = extract_law_code(d.get("url", ""))

            if not started:
                if law_code == start_code:
                    started = True
                else:
                    continue

            if priority_only and law_code not in PRIORITY_CODES:
                continue

            section = extract_section(d.get("url", ""))
            records.append({
                "text": text,
                "title": d.get("title", ""),
                "url": d.get("url", ""),
                "law_code": law_code,
                "section": section,
            })

            if limit and len(records) >= limit:
                break

    print(f"  Records to ingest: {len(records)}")
    _batch_ingest(collection, records, "statute")


def ingest_courts(collection, limit: int = None):
    """Ingest NY court decisions into ChromaDB."""
    print("\n═══ Ingesting NY Court Decisions ═══")
    filepath = f"{DATA_DIR}/ny_courts_dataset.jsonl"

    records = []
    with open(filepath) as f:
        for line in f:
            d = json.loads(line)
            text = d.get("text", "")
            if not text or len(text) < 50:
                continue

            records.append({
                "text": text,
                "title": d.get("title", ""),
                "citation": d.get("citation", ""),
                "summary": d.get("summary", ""),
                "url": d.get("url", ""),
            })

            if limit and len(records) >= limit:
                break

    print(f"  Records to ingest: {len(records)}")
    _batch_ingest(collection, records, "court")


def ingest_regulations(collection, limit: int = None):
    """Ingest NYCRR regulations into ChromaDB."""
    print("\n═══ Ingesting NYCRR Regulations ═══")
    filepath = f"{DATA_DIR}/legalrip-export-2026-03-10.jsonl"

    records = []
    with open(filepath) as f:
        for line in f:
            d = json.loads(line)
            text = d.get("full_text") or ""
            title = d.get("title", "")
            citation = d.get("citation") or ""
            summary = d.get("summary") or ""

            if not text:
                text = f"{title}. {citation}. {summary}".strip()
            if len(text) < 10:
                continue

            records.append({
                "text": text,
                "title": title,
                "citation": citation,
                "link": d.get("link_to_record", ""),
                "has_full_text": str(bool(d.get("full_text"))),
                "source_id": d.get("source_id", ""),
            })

            if limit and len(records) >= limit:
                break

    print(f"  Records to ingest: {len(records)}")
    _batch_ingest(collection, records, "regulation")


def _batch_ingest(collection, records: list, doc_type: str):
    """Ingest records: embed individually, upsert to ChromaDB in batches."""
    total_chunks = 0
    failed = 0
    start_time = time.time()

    # Buffer for ChromaDB batch upserts
    buf_ids = []
    buf_embs = []
    buf_docs = []
    buf_metas = []

    def flush_buffer():
        nonlocal failed
        if not buf_ids:
            return
        try:
            collection.upsert(
                ids=list(buf_ids),
                embeddings=list(buf_embs),
                documents=list(buf_docs),
                metadatas=list(buf_metas)
            )
        except Exception as e:
            print(f"    ✗ Upsert failed: {e}")
            failed += len(buf_ids)
        buf_ids.clear()
        buf_embs.clear()
        buf_docs.clear()
        buf_metas.clear()

    for i, rec in enumerate(records):
        text = rec.pop("text")
        chunks = chunk_text(text)

        for ci, chunk in enumerate(chunks):
            chunk_id = make_id(f"{doc_type}:{rec.get('title', '')}:{ci}")
            meta = {k: str(v) for k, v in rec.items() if v}
            meta["chunk_index"] = str(ci)
            meta["total_chunks"] = str(len(chunks))
            meta["doc_type"] = doc_type

            try:
                emb = get_single_embedding(chunk)
                buf_ids.append(chunk_id)
                buf_embs.append(emb)
                buf_docs.append(chunk)
                buf_metas.append(meta)
                total_chunks += 1
            except Exception as e:
                print(f"    ✗ Embed failed for chunk {ci} of {rec.get('title','')}: {e}")
                failed += 1

        # Flush to ChromaDB periodically
        if len(buf_ids) >= CHROMA_BATCH:
            flush_buffer()

        # Progress reporting
        if (i + 1) % 25 == 0:
            elapsed = time.time() - start_time
            rate = total_chunks / elapsed if elapsed > 0 else 0
            remaining = (len(records) - i - 1) / max(rate / max(total_chunks / max(i+1, 1), 1), 0.01)
            eta_min = remaining / 60
            print(f"    ▸ {i + 1}/{len(records)} records "
                  f"({total_chunks} chunks, {rate:.1f} chunks/s, "
                  f"ETA ~{eta_min:.0f}min)")

    # Flush remaining
    flush_buffer()

    elapsed = time.time() - start_time
    print(f"  ✓ Done: {total_chunks} chunks in {elapsed:.1f}s "
          f"({total_chunks / max(elapsed, 1):.1f} chunks/s)")
    if failed:
        print(f"  ⚠ Failed: {failed} chunks")


# ── Main ───────────────────────────────────────────────────────

def main():
    parser = argparse.ArgumentParser(description="NYS Legal Document Ingestion")
    parser.add_argument("--test", action="store_true",
                        help="Test mode: ingest first 20 records per dataset")
    parser.add_argument("--limit", type=int, default=None)
    parser.add_argument("--priority-only", action="store_true",
                        help="Only ingest priority litigation codes for statutes")
    parser.add_argument("--dataset", choices=["statutes", "courts", "regulations", "all"],
                        default="all")
    parser.add_argument("--start-code", type=str, default=None,
                        help="Resume statute ingestion from this law code")
    args = parser.parse_args()

    if args.test:
        args.limit = 20

    # Connect to ChromaDB
    try:
        client = chromadb.HttpClient(host=CHROMA_HOST, port=CHROMA_PORT)
        client.heartbeat()
        print("✓ ChromaDB connected")
    except Exception as e:
        print(f"✗ ChromaDB connection failed: {e}")
        sys.exit(1)

    # Verify Ollama embeddings
    try:
        test_emb = get_single_embedding("test")
        dim = len(test_emb)
        print(f"✓ Ollama embeddings working (dim={dim})")
    except Exception as e:
        print(f"✗ Ollama embedding failed: {e}")
        sys.exit(1)

    # Get or create collections
    statutes_col = client.get_or_create_collection("nys_statutes")
    courts_col = client.get_or_create_collection("nys_courts")
    regs_col = client.get_or_create_collection("nys_regulations")

    if args.dataset in ("statutes", "all"):
        ingest_statutes(statutes_col, priority_only=args.priority_only,
                        limit=args.limit, start_code=args.start_code)

    if args.dataset in ("courts", "all"):
        ingest_courts(courts_col, limit=args.limit)

    if args.dataset in ("regulations", "all"):
        ingest_regulations(regs_col, limit=args.limit)

    # Summary
    print("\n═══ Collection Summary ═══")
    for name in ["nys_statutes", "nys_courts", "nys_regulations"]:
        col = client.get_collection(name)
        print(f"  {name}: {col.count()} chunks")


if __name__ == "__main__":
    main()
