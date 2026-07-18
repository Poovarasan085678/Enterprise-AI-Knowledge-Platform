import time
from typing import List, Dict, Any, Optional
from loguru import logger

from agents.router_agent import route_query
from agents.retriever_agent import retrieve
from agents.reasoner_agent import reason, reason_conversational
from agents.critic_agent import critique


def run_agent_pipeline(
    query: str,
    db,
    top_k: int = 5,
    chat_history: Optional[List[Dict[str, str]]] = None,
) -> Dict[str, Any]:
    """
    Multi-agent pipeline:
    Router → Retriever → Reasoner → Critic → Verified Answer
    Now tracks latency per stage for the evaluation framework.
    """
    pipeline_start = time.time()
    logger.info(f"Orchestrator: pipeline started for query: {query}")

    strategy = route_query(query)

    if strategy == "conversational":
        answer = reason_conversational(query)
        total_ms = round((time.time() - pipeline_start) * 1000, 2)
        return {
            "query": query,
            "answer": answer,
            "context_chunks": [],
            "sources": [],
            "critique": {"is_grounded": True, "confidence": 1.0, "note": "Conversational response, no grounding needed."},
            "latencies": {"retrieval_ms": 0, "reasoning_ms": total_ms, "total_ms": total_ms},
        }

    retrieval_start = time.time()
    context_chunks = retrieve(query, top_k, db)
    retrieval_ms = round((time.time() - retrieval_start) * 1000, 2)

    if not context_chunks:
        total_ms = round((time.time() - pipeline_start) * 1000, 2)
        return {
            "query": query,
            "answer": "No relevant documents found. Please upload and process documents first.",
            "context_chunks": [],
            "sources": [],
            "critique": {"is_grounded": False, "confidence": 0.0, "note": "No context retrieved."},
            "latencies": {"retrieval_ms": retrieval_ms, "reasoning_ms": 0, "total_ms": total_ms},
        }

    reasoning_start = time.time()
    answer = reason(query, context_chunks, chat_history)
    reasoning_ms = round((time.time() - reasoning_start) * 1000, 2)

    critique_result = critique(answer, context_chunks)

    sources = [
        {
            "document_id": chunk["document_id"],
            "page_number": chunk["page_number"],
            "score": chunk["score"],
        }
        for chunk in context_chunks
    ]

    total_ms = round((time.time() - pipeline_start) * 1000, 2)

    logger.info(f"Orchestrator: pipeline completed, is_grounded={critique_result['is_grounded']}, total={total_ms}ms")

    return {
        "query": query,
        "answer": answer,
        "context_chunks": context_chunks,
        "sources": sources,
        "critique": critique_result,
        "latencies": {"retrieval_ms": retrieval_ms, "reasoning_ms": reasoning_ms, "total_ms": total_ms},
    }