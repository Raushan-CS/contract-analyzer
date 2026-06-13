"""Gemini embeddings + ChromaDB persistence."""
from __future__ import annotations

from typing import List, Optional

import chromadb
from chromadb.config import Settings

from backend.config import (
    CHROMA_COLLECTION,
    CHROMA_DIR,
    EMBEDDING_MODEL,
    configure_gemini,
)

_client: Optional[chromadb.ClientAPI] = None


def _get_client() -> chromadb.ClientAPI:
    """Return a persistent ChromaDB client (singleton)."""
    global _client
    if _client is None:
        _client = chromadb.PersistentClient(
            path=CHROMA_DIR,
            settings=Settings(anonymized_telemetry=False, allow_reset=True),
        )
    return _client


def embed_texts(texts: List[str], task_type: str = "retrieval_document") -> List[List[float]]:
    """Embed a list of texts with the Gemini embedding model.

    task_type should be "retrieval_document" for stored chunks and
    "retrieval_query" for user questions.
    """
    genai = configure_gemini()
    vectors: List[List[float]] = []
    # embed_content handles one input at a time reliably across SDK versions.
    for text in texts:
        result = genai.embed_content(
            model=EMBEDDING_MODEL,
            content=text,
            task_type=task_type,
        )
        vectors.append(result["embedding"])
    return vectors


def reset_collection() -> chromadb.Collection:
    """Drop and recreate the contract collection for a fresh document."""
    client = _get_client()
    try:
        client.delete_collection(CHROMA_COLLECTION)
    except Exception:
        # Collection may not exist yet; that's fine.
        pass
    return client.create_collection(
        name=CHROMA_COLLECTION,
        metadata={"hnsw:space": "cosine"},
    )


def get_collection() -> chromadb.Collection:
    """Get the existing collection (creating it if needed)."""
    client = _get_client()
    return client.get_or_create_collection(
        name=CHROMA_COLLECTION,
        metadata={"hnsw:space": "cosine"},
    )


def index_chunks(chunks: List[str]) -> int:
    """Embed chunks and store them in a fresh ChromaDB collection.

    Returns the number of chunks indexed.
    """
    if not chunks:
        return 0

    collection = reset_collection()
    embeddings = embed_texts(chunks, task_type="retrieval_document")
    ids = [f"chunk_{i}" for i in range(len(chunks))]
    metadatas = [{"index": i} for i in range(len(chunks))]

    collection.add(
        ids=ids,
        documents=chunks,
        embeddings=embeddings,
        metadatas=metadatas,
    )
    return len(chunks)


def query_similar(question: str, n_results: int = 4) -> List[str]:
    """Return the most relevant chunks for a question."""
    collection = get_collection()
    if collection.count() == 0:
        return []

    query_embedding = embed_texts([question], task_type="retrieval_query")[0]
    results = collection.query(
        query_embeddings=[query_embedding],
        n_results=min(n_results, collection.count()),
    )
    documents = results.get("documents") or [[]]
    return documents[0]
