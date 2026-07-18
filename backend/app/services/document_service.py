import os
import uuid
from fastapi import UploadFile, HTTPException, status
from sqlalchemy.orm import Session
from app.models.document import Document, DocumentStatus
from app.models.user import User
from app.core.config import settings
from app.core.logger import logger
from app.core.cache import cache, doc_list_key, doc_chunks_key

ALLOWED_TYPES = {
    "application/pdf": "pdf",
    "application/vnd.openxmlformats-officedocument.wordprocessingml.document": "docx",
    "text/plain": "txt",
}

MAX_FILE_SIZE = 50 * 1024 * 1024


async def upload_document(
    file: UploadFile,
    db: Session,
    current_user: User,
) -> Document:

    if file.content_type not in ALLOWED_TYPES:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="File type not allowed. Allowed: PDF, DOCX, TXT"
        )

    content = await file.read()

    if len(content) > MAX_FILE_SIZE:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="File too large. Maximum size is 50MB"
        )

    ext = ALLOWED_TYPES[file.content_type]
    unique_filename = f"{uuid.uuid4()}.{ext}"

    user_upload_dir = os.path.join(settings.UPLOAD_DIR, str(current_user.id))
    os.makedirs(user_upload_dir, exist_ok=True)

    file_path = os.path.join(user_upload_dir, unique_filename)
    with open(file_path, "wb") as f:
        f.write(content)

    document = Document(
        filename=unique_filename,
        original_filename=file.filename,
        file_type=ext,
        file_size=len(content) / 1024,
        file_path=file_path,
        status=DocumentStatus.uploaded,
        uploaded_by=current_user.id,
    )

    db.add(document)
    db.commit()
    db.refresh(document)

    # Invalidate document list cache for this user
    cache.delete(doc_list_key(current_user.id))

    logger.info(f"Document uploaded: {file.filename} by user {current_user.email}")
    return document


def get_user_documents(db: Session, current_user: User) -> dict:
    # Try cache first
    cached = cache.get(doc_list_key(current_user.id))
    if cached:
        return cached

    documents = (
        db.query(Document)
        .filter(Document.uploaded_by == current_user.id)
        .order_by(Document.created_at.desc())
        .all()
    )

    result = {"total": len(documents), "documents": [
        {
            "id": d.id,
            "filename": d.filename,
            "original_filename": d.original_filename,
            "file_type": d.file_type,
            "file_size": d.file_size,
            "status": d.status.value,
            "uploaded_by": d.uploaded_by,
            "created_at": str(d.created_at),
        }
        for d in documents
    ]}

    # Cache for 5 minutes
    cache.set(doc_list_key(current_user.id), result, ttl=300)

    return result


def delete_document(doc_id: int, db: Session, current_user: User) -> dict:
    document = db.query(Document).filter(Document.id == doc_id).first()

    if not document:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Document not found"
        )

    if document.uploaded_by != current_user.id and current_user.role.value != "admin":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Not authorized to delete this document"
        )

    if os.path.exists(document.file_path):
        os.remove(document.file_path)

    db.delete(document)
    db.commit()

    # Invalidate caches
    cache.delete(doc_list_key(current_user.id))
    cache.delete(doc_chunks_key(doc_id))

    logger.info(f"Document deleted: {document.original_filename}")
    return {"message": f"Document '{document.original_filename}' deleted successfully"}