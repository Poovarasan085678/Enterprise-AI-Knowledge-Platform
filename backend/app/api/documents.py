from fastapi import APIRouter, Depends, UploadFile, File
from sqlalchemy.orm import Session
from app.database import get_db
from app.api.deps import get_current_user
from app.models.user import User
from app.schemas.document import DocumentResponse, DocumentListResponse
from app.services.document_service import upload_document, get_user_documents, delete_document
from app.services.nlp_service import process_document_pipeline
from app.services.embedding_service import embed_document, get_document_embeddings

router = APIRouter(prefix="/documents", tags=["Documents"])


@router.post("/upload", response_model=DocumentResponse, status_code=201)
async def upload(
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return await upload_document(file, db, current_user)


@router.post("/{doc_id}/process")
def process(
    doc_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return process_document_pipeline(doc_id, db)


@router.post("/{doc_id}/embed")
def embed(
    doc_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return embed_document(doc_id, db)


@router.get("/{doc_id}/embeddings")
def embeddings_info(
    doc_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return get_document_embeddings(doc_id, db)


@router.get("/", response_model=DocumentListResponse)
def list_documents(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return get_user_documents(db, current_user)


@router.get("/{doc_id}/chunks")
def get_chunks(
    doc_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    from app.models.chunk import Chunk
    chunks = db.query(Chunk).filter(Chunk.document_id == doc_id).all()
    return {"total": len(chunks), "chunks": chunks}


@router.delete("/{doc_id}")
def delete(
    doc_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return delete_document(doc_id, db, current_user)