"""Retrieval over the Alumnx Knowledge Base (ChromaDB, cosine top-k).
The KB is small (54 chunks) - an embedded, zero-ops vector store is the
scale-fit choice; the collection persists to disk under data/chroma."""
import chromadb

from .config import settings

_client = None
_collection = None


def get_collection():
    global _client, _collection
    if _collection is None:
        _client = chromadb.PersistentClient(path=settings.chroma_path)
        _collection = _client.get_or_create_collection(
            "alumnx_kb", metadata={"hnsw:space": "cosine"})
    return _collection


def count() -> int:
    return get_collection().count()


def add_chunks(chunks: list[dict], vectors: list[list[float]]) -> None:
    col = get_collection()
    col.delete(ids=[c["chunk_id"] for c in chunks]) if col.count() else None
    # chromadb add() is idempotent on conflict? No - upsert to be safe.
    col.upsert(
        ids=[c["chunk_id"] for c in chunks],
        embeddings=vectors,
        documents=[c["text"] for c in chunks],
        metadatas=[{
            "section_id": c["section_id"],
            "section_title": c["section_title"],
            "category": c["category"],
            "chunk_index": c["chunk_index"],
        } for c in chunks],
    )


def query(question_vector: list[float], k: int | None = None) -> list[dict]:
    """Return top-k chunks as [{text, meta, sim}] sorted best-first.
    sim = 1 - cosine distance."""
    k = k or settings.top_k
    res = get_collection().query(
        query_embeddings=[question_vector],
        n_results=min(k, max(count(), 1)),
        include=["documents", "metadatas", "distances"],
    )
    out = []
    if not res["ids"] or not res["ids"][0]:
        return out
    for doc, meta, dist in zip(res["documents"][0], res["metadatas"][0],
                               res["distances"][0]):
        out.append({"text": doc, "meta": meta, "sim": 1.0 - dist})
    return out
