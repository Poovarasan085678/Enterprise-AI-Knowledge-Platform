from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session
from app.database import get_db
from app.api.deps import get_current_user
from app.models.user import User
from app.services.vector_service import build_index, semantic_search

router = APIRouter(prefix="/search", tags=["Search"])


@router.post("/build-index")
def build_faiss_index(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return build_index(db)


@router.get("/")
def search(
    query: str = Query(..., description="Your search question"),
    top_k: int = Query(5, description="Number of results to return"),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return semantic_search(query, top_k, db)