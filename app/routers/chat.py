"""
Chat router — POST /api/v1/chat
Full flow: embed → semantic cache → RAG → LLM → cache write → audit log

GET /api/v1/chat/audit-logs — paginated audit log viewer
"""

import logging
import time

import redis.asyncio as aioredis
from fastapi import APIRouter, Depends, Request
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.models.audit_log import AuditLog
from app.schemas.chat import AuditLogEntry, AuditLogListResponse, ChatRequest, ChatResponse
from app.services import audit, llm, rag, semantic_cache
from app.services.embedding import get_embedding

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/v1/chat", tags=["Chat"])


def get_redis(request: Request) -> aioredis.Redis:
    return request.app.state.redis


@router.post("", response_model=ChatResponse)
async def chat(
    body: ChatRequest,
    db: AsyncSession = Depends(get_db),
    redis_client: aioredis.Redis = Depends(get_redis),
) -> ChatResponse:
    start = time.monotonic()

    # 1. Generate query embedding
    embedding = get_embedding(body.query)

    # 2. Check semantic cache first (applies even for product questions)
    cached_answer = await semantic_cache.search_cache(redis_client, embedding)
    if cached_answer:
        latency = int((time.monotonic() - start) * 1000)
        await audit.log_interaction(db, body.query, cached_answer, "cache", latency)
        logger.info("CACHE_HIT | latency=%dms | query=%r", latency, body.query[:80])
        return ChatResponse(answer=cached_answer, served_from="cache", latency_ms=latency)

    # 3. Cache miss — retrieve RAG context and call LLM
    logger.info("CACHE_MISS | routing to LLM | query=%r", body.query[:80])
    context = await rag.retrieve_context(redis_client, embedding)
    answer = llm.call_llm(body.query, context)

    # 4. Store result in semantic cache for future queries
    await semantic_cache.store_in_cache(redis_client, body.query, answer, embedding)

    # 5. Write audit log (synchronous — before returning)
    latency = int((time.monotonic() - start) * 1000)
    await audit.log_interaction(db, body.query, answer, "llm", latency)

    return ChatResponse(answer=answer, served_from="llm", latency_ms=latency)


@router.get("/audit-logs", response_model=AuditLogListResponse)
async def get_audit_logs(
    page: int = 1,
    page_size: int = 20,
    db: AsyncSession = Depends(get_db),
) -> AuditLogListResponse:
    offset = (page - 1) * page_size

    total_result = await db.execute(select(func.count(AuditLog.id)))
    total = total_result.scalar_one()

    result = await db.execute(
        select(AuditLog)
        .order_by(AuditLog.created_at.desc())
        .offset(offset)
        .limit(page_size)
    )
    items = result.scalars().all()

    return AuditLogListResponse(
        total=total,
        page=page,
        page_size=page_size,
        items=[AuditLogEntry.model_validate(item) for item in items],
    )
