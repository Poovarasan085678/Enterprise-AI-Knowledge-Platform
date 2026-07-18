from typing import List, Dict, Any
from loguru import logger


def retrieve(query: str, top_k: int, db) -> List[Dict[str, Any]]:
    """Retriever Agent: fetch relevant chunks for the query."""
    from embeddings.embedding_model import generate_embedding
    from vector_db.faiss_store import FAISSStore
    from app.models.chunk import Chunk
    from app.core.config import settings

    query_vector = generate_embedding(query)
    store = FAISSStore(index_path=settings.FAISS_INDEX_PATH, dimension=384)
    results = store.search(query_vector, top_k=top_k)

    if not results:
        logger.info("Retriever: no results found")
        return []

    chunk_ids = [r["chunk_id"] for r in results]
    chunks = db.query(Chunk).filter(Chunk.id.in_(chunk_ids)).all()
    chunks_map = {chunk.id: chunk for chunk in chunks}

    context_chunks = []
    for result in results:
        chunk = chunks_map.get(result["chunk_id"])
        if chunk:
            context_chunks.append({
                "content": chunk.content,
                "document_id": chunk.document_id,
                "page_number": chunk.page_number,
                "score": result["score"],
            })

    logger.info(f"Retriever: found {len(context_chunks)} chunks")
    return context_chunks