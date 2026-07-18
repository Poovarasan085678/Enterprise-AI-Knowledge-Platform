from pydantic import BaseModel
from datetime import datetime
from typing import Optional


class ChunkResponse(BaseModel):
    id: int
    document_id: int
    chunk_index: int
    content: str
    content_length: int
    page_number: Optional[int] = None
    created_at: datetime

    model_config = {"from_attributes": True}


class ChunkListResponse(BaseModel):
    total: int
    chunks: list[ChunkResponse]