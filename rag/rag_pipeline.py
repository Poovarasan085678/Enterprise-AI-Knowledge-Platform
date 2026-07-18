import os
from typing import List, Dict, Any
from loguru import logger


def retrieve_context(query: str, top_k: int, db) -> List[Dict[str, Any]]:
    """Step 1: Retrieve relevant chunks for the query."""
    from embeddings.embedding_model import generate_embedding
    from vector_db.faiss_store import FAISSStore
    from app.models.chunk import Chunk
    from app.core.config import settings

    query_vector = generate_embedding(query)
    store = FAISSStore(index_path=settings.FAISS_INDEX_PATH, dimension=384)
    results = store.search(query_vector, top_k=top_k)

    if not results:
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

    return context_chunks


def build_prompt(
    query: str,
    context_chunks: List[Dict[str, Any]],
    chat_history: List[Dict[str, str]] = None,
) -> str:
    """Step 2: Build the prompt from context + question + history."""
    context_text = ""
    for i, chunk in enumerate(context_chunks, 1):
        context_text += f"\n[Source {i} - Page {chunk.get('page_number', 'N/A')}]\n"
        context_text += chunk["content"] + "\n"

    history_text = ""
    if chat_history:
        for msg in chat_history[-10:]:
            role = "User" if msg["role"] == "user" else "Assistant"
            history_text += f"{role}: {msg['content']}\n"

    prompt = f"""You are an intelligent document assistant. Answer the user's question based ONLY on the provided context. If the answer is not in the context, say "I don't have enough information in the documents to answer this."

CONTEXT FROM DOCUMENTS:
{context_text}

CONVERSATION HISTORY:
{history_text}

USER QUESTION: {query}

ANSWER: """

    return prompt


def run_rag_pipeline(
    query: str,
    db,
    top_k: int = 5,
    chat_history: List[Dict[str, str]] = None,
) -> Dict[str, Any]:
    """
    Full RAG Pipeline:
    Question → Retrieve → Build Prompt → LLM → Answer
    """
    from app.core.config import settings
    from llm.local_llm import get_llm

    logger.info(f"RAG pipeline started for query: {query}")

    context_chunks = retrieve_context(query, top_k, db)

    if not context_chunks:
        return {
            "query": query,
            "answer": "No relevant documents found. Please upload and process documents first.",
            "context_chunks": [],
            "sources": [],
        }

    prompt = build_prompt(query, context_chunks, chat_history)

    llm = get_llm(settings.LLM_MODEL_PATH)
    answer = llm.generate(
        prompt=prompt,
        max_tokens=512,
        temperature=0.1,
    )

    sources = [
        {
            "document_id": chunk["document_id"],
            "page_number": chunk["page_number"],
            "score": chunk["score"],
        }
        for chunk in context_chunks
    ]

    logger.info(f"RAG pipeline completed for query: {query}")
    return {
        "query": query,
        "answer": answer,
        "context_chunks": context_chunks,
        "sources": sources,
    }