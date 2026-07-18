from typing import List, Dict, Any, Optional
from sqlalchemy.orm import Session
from app.models.evaluation import Evaluation
from app.core.logger import logger
from app.core.cache import cache, eval_summary_key


def compute_retrieval_metrics(context_chunks: List[Dict[str, Any]]) -> Dict[str, Any]:
    if not context_chunks:
        return {"num_chunks_retrieved": 0, "avg_retrieval_score": None}

    scores = [chunk["score"] for chunk in context_chunks if "score" in chunk]
    avg_score = sum(scores) / len(scores) if scores else None

    return {
        "num_chunks_retrieved": len(context_chunks),
        "avg_retrieval_score": round(avg_score, 4) if avg_score is not None else None,
    }


def save_evaluation(
    db: Session,
    session_id: Optional[int],
    query: str,
    answer: str,
    context_chunks: List[Dict[str, Any]],
    critique: Optional[Dict[str, Any]],
    latencies: Dict[str, float],
) -> Evaluation:
    retrieval_metrics = compute_retrieval_metrics(context_chunks)

    is_grounded_bool = critique.get("is_grounded") if critique else False
    faithfulness = critique.get("confidence") if critique else None

    context_text = "\n".join(chunk.get("content", "") for chunk in context_chunks) if context_chunks else None

    evaluation = Evaluation(
        session_id=session_id,
        query=query,
        answer=answer,
        context=context_text,
        retrieval_score=retrieval_metrics["avg_retrieval_score"],
        faithfulness_score=faithfulness,
        relevance_score=faithfulness,  # placeholder — same as faithfulness until a dedicated relevance check is built
        is_grounded=1 if is_grounded_bool else 0,
        hallucination_flag=0 if is_grounded_bool else 1,
        latency_ms=latencies.get("total_ms"),
        model_used="mistral-7b-instruct-v0.2.Q4_K_M",
    )

    db.add(evaluation)
    db.commit()
    db.refresh(evaluation)

    cache.delete(eval_summary_key())

    logger.info(
        f"Evaluation saved: session={session_id}, "
        f"faithfulness={evaluation.faithfulness_score}, "
        f"latency={evaluation.latency_ms}ms"
    )
    return evaluation


def get_evaluation_summary(db: Session) -> Dict[str, Any]:
    cached = cache.get(eval_summary_key())
    if cached:
        return cached

    evals = db.query(Evaluation).all()

    if not evals:
        result = {
            "total_evaluations": 0,
            "avg_faithfulness": 0,
            "avg_relevance": 0,
            "avg_retrieval_score": 0,
            "hallucination_rate": 0,
            "grounded_rate": 0,
            "avg_latency_ms": 0,
        }
    else:
        total = len(evals)
        result = {
            "total_evaluations": total,
            "avg_faithfulness": round(sum(e.faithfulness_score or 0 for e in evals) / total, 3),
            "avg_relevance": round(sum(e.relevance_score or 0 for e in evals) / total, 3),
            "avg_retrieval_score": round(sum(e.retrieval_score or 0 for e in evals) / total, 3),
            "hallucination_rate": round(sum(e.hallucination_flag or 0 for e in evals) / total, 3),
            "grounded_rate": round(sum(e.is_grounded or 0 for e in evals) / total, 3),
            "avg_latency_ms": round(sum(e.latency_ms or 0 for e in evals) / total, 2),
        }

    cache.set(eval_summary_key(), result, ttl=120)
    return result


def get_recent_evaluations(limit: int, db: Session) -> List[Evaluation]:
    return (
        db.query(Evaluation)
        .order_by(Evaluation.created_at.desc())
        .limit(limit)
        .all()
    )