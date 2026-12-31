"""One-time KB ingestion: kb_chunks.json -> embeddings -> ChromaDB.
Run:  python -m app.ingest   (also auto-runs on server startup if the index is empty)"""
import asyncio
import json

from . import llm, rag
from .config import settings


async def ingest(force: bool = False) -> int:
    if rag.count() > 0 and not force:
        return rag.count()
    with open(settings.kb_path, encoding="utf-8") as f:
        doc = json.load(f)
    chunks = doc["chunks"]
    # gemini-embedding-001 accepts batches of up to 100 texts -> one call for the whole KB
    vectors = await llm.embed([c["text"] for c in chunks])
    rag.add_chunks(chunks, vectors)
    return rag.count()


if __name__ == "__main__":
    n = asyncio.run(ingest(force=True))
    print(f"Indexed {n} KB chunks into {settings.chroma_path}")
