import json
import sys
import os

sys.path.append(os.path.join(os.path.dirname(__file__), "../../../../"))

from sqlalchemy.orm import Session
from fastapi import HTTPException, status
from app.models.document import Document
from app.models.chunk import Chunk
from app.models.embedding import Embedding
from app.core.logger import logger


def embed_document(doc_id: int, db: Session) -> dict:
    """
    Generate embeddings for all chunks of a document.
    Pipeline: Load chunks → Generate vectors → Save to DB
    """
    # Check document exists
    document = db.query(Document).filter(Document.id == doc_id).first()
    if not document:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Document not found"
        )

    # Load all chunks for this document
    chunks = db.query(Chunk).filter(Chunk.document_id == doc_id).all()
    if not chunks:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="No chunks found. Process the document first."
        )

    logger.info(f"Generating embeddings for {len(chunks)} chunks")

    # Import embedding model
    from embeddings.embedding_model import generate_embeddings_batch

    # Generate all embeddings in one batch (faster)
    texts = [chunk.content for chunk in chunks]
    vectors = generate_embeddings_batch(texts)

    # Delete old embeddings if re-embedding
    db.query(Embedding).filter(Embedding.document_id == doc_id).delete()

    # Save embeddings to database
    embedding_objects = []
    for chunk, vector in zip(chunks, vectors):
        embedding = Embedding(
            chunk_id=chunk.id,
            document_id=doc_id,
            vector=json.dumps(vector),  # store as JSON string
            model_name="all-MiniLM-L6-v2",
        )
        embedding_objects.append(embedding)

    db.bulk_save_objects(embedding_objects)
    db.commit()

    logger.info(f"Saved {len(embedding_objects)} embeddings for document {doc_id}")
    return {
        "document_id": doc_id,
        "total_embeddings": len(embedding_objects),
        "model": "all-MiniLM-L6-v2",
        "vector_dimensions": len(vectors[0]) if vectors else 0,
        "status": "embedded",
    }


def get_document_embeddings(doc_id: int, db: Session) -> dict:
    """Get embedding info for a document."""
    embeddings = db.query(Embedding).filter(
        Embedding.document_id == doc_id
    ).all()

    return {
        "document_id": doc_id,
        "total_embeddings": len(embeddings),
        "model": embeddings[0].model_name if embeddings else None,
    }