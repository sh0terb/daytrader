#!/usr/bin/env python3
"""
NYS Legal Search API (FastAPI)
Provides search endpoints for statutes, cases, regulations, and jury instructions.
Queries ChromaDB using Ollama embeddings.
"""

import json
import requests
import chromadb
from fastapi import FastAPI, HTTPException, Query
from pydantic import BaseModel
import uvicorn

# ── Configuration ──────────────────────────────────────────────
CHROMA_HOST = "localhost"
CHROMA_PORT = 8200
OLLAMA_HOST = "http://localhost:11434"
EMBED_MODEL = "nomic-embed-text"

app = FastAPI(title="NYS Legal Search API")

# Connect ChromaDB globally
try:
    chroma_client = chromadb.HttpClient(host=CHROMA_HOST, port=CHROMA_PORT)
except Exception as e:
    print(f"Warning: ChromaDB connection failed on startup: {e}")
    chroma_client = None


# ── Types & Helpers ────────────────────────────────────────────
class SearchRequest(BaseModel):
    query: str
    datasets: list[str] = ["statutes", "courts", "regulations"]
    limit: int = 5


def get_embedding(text: str) -> list[float]:
    resp = requests.post(
        f"{OLLAMA_HOST}/api/embed",
        json={"model": EMBED_MODEL, "input": text},
        timeout=30
    )
    resp.raise_for_status()
    data = resp.json()
    if "embeddings" in data:
        return data["embeddings"][0]
    return []


# ── Search Endpoints ───────────────────────────────────────────

@app.post("/legal/search")
def search_legal_materials(req: SearchRequest):
    """Semantic search across legal datasets."""
    if not chroma_client:
        raise HTTPException(status_code=503, detail="Vector DB unavailable")
        
    try:
        query_emb = get_embedding(req.query)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Embedding failed: {e}")

    results = []

    for dataset in req.datasets:
        col_name = f"nys_{dataset}"
        try:
            col = chroma_client.get_collection(col_name)
        except Exception:
            continue  # Collection doesn't exist yet
            
        try:
            res = col.query(
                query_embeddings=[query_emb],
                n_results=req.limit,
            )
            
            if not res["ids"][0]:
                continue
                
            for i in range(len(res["ids"][0])):
                meta = res["metadatas"][0][i] or {}
                doc = res["documents"][0][i]
                dist = res["distances"][0][i]
                
                # Assemble search result record
                record = {
                    "dataset": dataset,
                    "title": meta.get("title", "Untitled"),
                    "text": doc,
                    "distance": round(dist, 4)
                }
                
                # Add dataset-specific metadata
                if dataset == "statutes":
                    record["citation"] = f"{meta.get('law_code', '')} {meta.get('section', '')}"
                elif dataset == "courts":
                    record["citation"] = meta.get("citation", "")
                elif dataset == "regulations":
                    record["citation"] = meta.get("citation", "")
                    
                results.append(record)
        except Exception as e:
            print(f"Search failed for {dataset}: {e}")

    # Sort results globally by semantic distance (lower is better in Chroma L2)
    results.sort(key=lambda x: x["distance"])
    
    return {
        "query": req.query,
        "results": results[:req.limit]
    }


@app.get("/legal/statute/{code}/{section:path}")
def get_exact_statute(code: str, section: str):
    """Retrieve exact statute text (all chunks for the section)."""
    if not chroma_client:
        raise HTTPException(status_code=503, detail="Vector DB unavailable")
        
    try:
        col = chroma_client.get_collection("nys_statutes")
        # Where filter on exact match for code and section
        res = col.get(
            where={"$and": [{"law_code": code.upper()}, {"section": section}]},
            include=["documents", "metadatas"]
        )
        
        if not res["ids"]:
            raise HTTPException(status_code=404, detail=f"Statute {code.upper()} {section} not found")
            
        # Reconstruct text from chunks via sorting by chunk_index
        metas_and_docs = list(zip(res["metadatas"], res["documents"]))
        try:
            metas_and_docs.sort(key=lambda x: int(x[0].get("chunk_index", 0)))
        except ValueError:
            pass # fallback if chunk_index malformed
            
        full_text = "\n\n".join(doc for m, doc in metas_and_docs)
        meta = res["metadatas"][0]
        
        return {
            "title": meta.get("title", f"{code.upper()} {section}"),
            "law_code": code.upper(),
            "section": section,
            "url": meta.get("url", ""),
            "text": full_text
        }
    except Exception as e:
        if isinstance(e, HTTPException):
            raise e
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/legal/case/{citation:path}")
def get_exact_case(citation: str):
    """Retrieve exact court case text by citation (e.g. 2026 NY Slip Op 00961)."""
    if not chroma_client:
        raise HTTPException(status_code=503, detail="Vector DB unavailable")
        
    try:
        col = chroma_client.get_collection("nys_courts")
        # Ensure we decode the URL-encoded citation
        clean_citation = requests.utils.unquote(citation).strip()
        
        # We might need to do a text search if the exact format varies, 
        # but try exact metadata match first
        res = col.get(
            where={"citation": clean_citation},
            include=["documents", "metadatas"]
        )
        
        if not res["ids"]:
            # Fallback to semantic search with high limit just to find it
            raise HTTPException(status_code=404, detail=f"Case citation '{clean_citation}' not found exactly.")
            
        metas_and_docs = list(zip(res["metadatas"], res["documents"]))
        try:
            metas_and_docs.sort(key=lambda x: int(x[0].get("chunk_index", 0)))
        except ValueError:
            pass
            
        full_text = "\n\n".join(doc for m, doc in metas_and_docs)
        meta = res["metadatas"][0]
        
        return {
            "title": meta.get("title", ""),
            "citation": meta.get("citation", ""),
            "url": meta.get("url", ""),
            "summary": meta.get("summary", ""),
            "text": full_text
        }
    except Exception as e:
        if isinstance(e, HTTPException):
            raise e
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/health")
def health_check():
    db_status = "ok" if chroma_client and chroma_client.heartbeat() else "offline"
    return {"status": "ok", "vector_db": db_status}


if __name__ == "__main__":
    uvicorn.run("legal_search:app", host="0.0.0.0", port=8095, reload=True)
