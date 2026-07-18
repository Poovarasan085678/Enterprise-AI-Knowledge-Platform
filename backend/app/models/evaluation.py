from sqlalchemy import Column, Integer, Float, String, Text, DateTime, ForeignKey
from sqlalchemy.sql import func
from app.database import Base


class Evaluation(Base):
    __tablename__ = "evaluations"

    id = Column(Integer, primary_key=True, index=True)
    session_id = Column(Integer, ForeignKey("chat_sessions.id"), nullable=True)
    query = Column(Text, nullable=False)
    answer = Column(Text, nullable=False)
    context = Column(Text, nullable=True)

    retrieval_score = Column(Float, nullable=True)
    faithfulness_score = Column(Float, nullable=True)
    relevance_score = Column(Float, nullable=True)

    is_grounded = Column(Integer, default=1)
    hallucination_flag = Column(Integer, default=0)

    latency_ms = Column(Float, nullable=True)
    model_used = Column(String, default="all-MiniLM-L6-v2")
    created_at = Column(DateTime(timezone=True), server_default=func.now())