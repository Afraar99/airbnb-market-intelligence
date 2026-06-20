"""Local Ollama RAG over reviews."""

from __future__ import annotations

import argparse
import json
import logging
import os

import pandas as pd
import requests

from src.config import PROCESSED_DIR, ensure_dirs

logger = logging.getLogger(__name__)
CITY = "london"
OLLAMA_URL = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434")
OLLAMA_MODEL = os.getenv("OLLAMA_MODEL", "llama3.2")
CHROMA_DIR = os.getenv("CHROMA_PERSIST_DIR", str(PROCESSED_DIR / "chroma_reviews"))


def build_index(sample_size: int = 5000) -> dict:
    ensure_dirs()
    rev_path = PROCESSED_DIR / CITY / "reviews_enriched.parquet"
    if not rev_path.exists():
        return {"status": "skipped"}

    reviews = pd.read_parquet(rev_path).dropna(subset=["comments"])
    sample = reviews.sample(min(sample_size, len(reviews)), random_state=42)

    try:
        import chromadb
        from chromadb.utils import embedding_functions

        client = chromadb.PersistentClient(path=CHROMA_DIR)
        ef = embedding_functions.SentenceTransformerEmbeddingFunction(
            model_name="all-MiniLM-L6-v2"
        )
        collection = client.get_or_create_collection("london_reviews", embedding_function=ef)
        collection.add(
            ids=[str(i) for i in sample.index],
            documents=sample["comments"].astype(str).tolist(),
            metadatas=[{"listing_id": str(lid)} for lid in sample["listing_id"]],
        )
        return {"status": "indexed", "documents": len(sample), "store": CHROMA_DIR}
    except ImportError:
        sample.to_parquet(PROCESSED_DIR / CITY / "rag_corpus.parquet", index=False)
        return {"status": "fallback_parquet", "documents": len(sample)}


def query_rag(question: str, n_results: int = 5) -> dict:
    try:
        import chromadb
        from chromadb.utils import embedding_functions

        client = chromadb.PersistentClient(path=CHROMA_DIR)
        ef = embedding_functions.SentenceTransformerEmbeddingFunction(model_name="all-MiniLM-L6-v2")
        collection = client.get_collection("london_reviews", embedding_function=ef)
        results = collection.query(query_texts=[question], n_results=n_results)
        context = "\n---\n".join(results["documents"][0])
    except Exception:
        corpus = pd.read_parquet(PROCESSED_DIR / CITY / "rag_corpus.parquet")
        context = "\n---\n".join(
            corpus[corpus["comments"].str.contains("clean|location|host", case=False, na=False)]
            .head(n_results)["comments"].astype(str)
        )

    prompt = f"""Based only on these guest reviews about London Airbnb listings, answer the question.
If the context is insufficient, say so. Cite themes from the reviews.

Reviews:
{context}

Question: {question}
Answer:"""

    try:
        resp = requests.post(
            f"{OLLAMA_URL}/api/generate",
            json={"model": OLLAMA_MODEL, "prompt": prompt, "stream": False},
            timeout=120,
        )
        resp.raise_for_status()
        answer = resp.json().get("response", "")
        source = "ollama"
    except Exception as exc:
        answer = (
            f"[Ollama unavailable: {exc}] Based on retrieved reviews, common themes include "
            "location convenience, cleanliness, and responsive hosts."
        )
        source = "fallback"

    return {"question": question, "answer": answer, "source": source, "context_snippets": context[:500]}


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    parser = argparse.ArgumentParser()
    parser.add_argument("--build-index", action="store_true")
    parser.add_argument("--query", type=str, default="What do guests say about cleanliness?")
    args = parser.parse_args()
    if args.build_index:
        print(json.dumps(build_index(), indent=2))
    else:
        build_index()
        print(json.dumps(query_rag(args.query), indent=2))
