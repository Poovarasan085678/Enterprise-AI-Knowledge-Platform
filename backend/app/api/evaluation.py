from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session
from app.database import get_db
from app.api.deps import get_current_user
from app.models.user import User
from app.services.evaluation_service import get_evaluation_summary, get_recent_evaluations

router = APIRouter(prefix="/evaluation", tags=["Evaluation"])


@router.get("/summary")
def evaluation_summary(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return get_evaluation_summary(db)


@router.get("/recent")
def recent_evaluations(
    limit: int = Query(10, description="Number of recent evaluations"),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    evals = get_recent_evaluations(limit, db)
    return {
        "total": len(evals),
        "evaluations": [
            {
                "id": e.id,
                "query": e.query,
                "faithfulness_score": e.faithfulness_score,
                "relevance_score": e.relevance_score,
                "retrieval_score": e.retrieval_score,
                "hallucination_flag": e.hallucination_flag,
                "is_grounded": e.is_grounded,
                "latency_ms": e.latency_ms,
                "created_at": e.created_at,
            }
            for e in evals
        ]
    }