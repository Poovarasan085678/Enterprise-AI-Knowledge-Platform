import json
import sys
import os
sys.path.append("/app")

from sqlalchemy.orm import Session
from fastapi import HTTPException, status
from app.models.embedding import Embedding
from app.models.chunk import Chunk
from app.core.config import settings
from app.core.logger import logger
from app.core.cache import cache, search_key


def get_faiss_store():
    from vector_db.faiss_store import FAISSStore
    return FAISSStore(index_path=settings.FAISS_INDEX_PATH, dimension=384)


def build_index(db: Session) -> dict:
    embeddings = db.query(Embedding).all()

    if not embeddings:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="No embeddings found. Embed documents first."
        )

    store = get_faiss_store()
    store.reset()

    vectors = []
    chunk_ids = []

    for emb in embeddings:
        vector = json.loads(emb.vector)
        vectors.append(vector)
        chunk_ids.append(emb.chunk_id)

    store.add_vectors(vectors, chunk_ids)

    # Clear search cache when index is rebuilt
    cache.delete_pattern("search:*")

    logger.info(f"FAISS index built with {len(vectors)} vectors")
    return {
        "status": "index built",
        "total_vectors": len(vectors),
        "index_path": settings.FAISS_INDEX_PATH,
    }


def semantic_search(query: str, top_k: int, db: Session) -> dict:
    # Check cache first
    cache_key = search_key(query, top_k)
    cached = cache.get(cache_key)
    if cached:
        logger.info(f"Search cache HIT for: {query}")
        return cached

    from embeddings.embedding_model import generate_embedding

    query_vector = generate_embedding(query)
    store = get_faiss_store()
    results = store.search(query_vector, top_k=top_k)

    if not results:
        return {"query": query, "results": [], "total": 0}

    chunk_ids = [r["chunk_id"] for r in results]
    chunks = db.query(Chunk).filter(Chunk.id.in_(chunk_ids)).all()
    chunks_map = {chunk.id: chunk for chunk in chunks}

    final_results = []
    for result in results:
        chunk = chunks_map.get(result["chunk_id"])
        if chunk:
            final_results.append({
                "chunk_id": chunk.id,
                "document_id": chunk.document_id,
                "content": chunk.content,
                "page_number": chunk.page_number,
                "score": result["score"],
                "rank": result["rank"],
            })

    response = {
        "query": query,
        "total": len(final_results),
        "results": final_results,
    }

    # Cache search results for 10 minutes
    cache.set(cache_key, response, ttl=600)

    return response