from sqlalchemy import Column, Integer, ForeignKey, DateTime, Text
from sqlalchemy.sql import func
from sqlalchemy.orm import relationship
from app.database import Base


class Embedding(Base):
    __tablename__ = "embeddings"

    id = Column(Integer, primary_key=True, index=True)
    chunk_id = Column(Integer, ForeignKey("chunks.id"), nullable=False, unique=True)
    document_id = Column(Integer, ForeignKey("documents.id"), nullable=False)
    vector = Column(Text, nullable=False)
    model_name = Column(Text, nullable=False, default="all-MiniLM-L6-v2")
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    chunk = relationship("Chunk", backref="embedding")