import sys
import os

sys.path.append(os.path.join(os.path.dirname(__file__), "../../../../"))

from sqlalchemy.orm import Session
from fastapi import HTTPException, status
from app.models.document import Document, DocumentStatus
from app.models.chunk import Chunk
from app.core.logger import logger


def process_document_pipeline(doc_id: int, db: Session) -> dict:
    """
    Full NLP pipeline for a document:
    1. Load document from DB
    2. Extract text
    3. Clean text
    4. Chunk text
    5. Save chunks to DB
    6. Update document status
    """
    # Load document
    document = db.query(Document).filter(Document.id == doc_id).first()
    if not document:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Document not found"
        )

    # Update status to processing
    document.status = DocumentStatus.processing
    db.commit()

    try:
        # Import here to avoid circular imports
        from rag.text_processor import process_document

        # Run the full pipeline
        chunks_data = process_document(document.file_path, document.file_type)

        # Delete old chunks if reprocessing
        db.query(Chunk).filter(Chunk.document_id == doc_id).delete()

        # Save all chunks to database
        chunk_objects = []
        for idx, chunk_data in enumerate(chunks_data):
            chunk = Chunk(
                document_id=doc_id,
                chunk_index=idx,
                content=chunk_data["content"],
                content_length=chunk_data["content_length"],
                page_number=chunk_data.get("page_number"),
                start_char=chunk_data.get("start_char"),
                end_char=chunk_data.get("end_char"),
            )
            chunk_objects.append(chunk)

        db.bulk_save_objects(chunk_objects)

        # Update document status to processed
        document.status = DocumentStatus.processed
        db.commit()

        logger.info(f"Document {doc_id} processed: {len(chunk_objects)} chunks created")
        return {
            "document_id": doc_id,
            "status": "processed",
            "total_chunks": len(chunk_objects),
        }

    except Exception as e:
        document.status = DocumentStatus.failed
        db.commit()
        logger.error(f"Document processing failed: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Processing failed: {str(e)}"
        )