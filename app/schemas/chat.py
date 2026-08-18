from datetime import datetime
from typing import Literal
from uuid import UUID

from pydantic import BaseModel


class ChatRequest(BaseModel):
    query: str


class ChatResponse(BaseModel):
    answer: str
    served_from: Literal["cache", "llm"]
    latency_ms: int


class AuditLogEntry(BaseModel):
    id: UUID
    query: str
    answer: str
    served_from: str
    latency_ms: int | None
    created_at: datetime

    model_config = {"from_attributes": True}


class AuditLogListResponse(BaseModel):
    total: int
    page: int
    page_size: int
    items: list[AuditLogEntry]
