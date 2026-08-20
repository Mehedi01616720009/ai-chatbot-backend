"""
Inventory router — POST /api/v1/inventory/ingest
Accepts an .xlsx file upload, parses it, embeds each product, and stores
in the RAG Redis vector index.

After ingestion the semantic cache is fully flushed — old Q&A pairs may
reference stale product data and must not be served from cache.
"""

import logging

import redis.asyncio as aioredis
from fastapi import APIRouter, Depends, File, HTTPException, Request, UploadFile

from app.schemas.inventory import IngestionResponse
from app.services import rag, semantic_cache
from app.utils.excel_parser import parse_excel

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/v1/inventory", tags=["Inventory"])


def get_redis(request: Request) -> aioredis.Redis:
    return request.app.state.redis


@router.post("/ingest", response_model=IngestionResponse)
async def ingest_inventory(
    file: UploadFile = File(...),
    redis_client: aioredis.Redis = Depends(get_redis),
) -> IngestionResponse:
    # Validate file type
    if not file.filename or not file.filename.endswith(".xlsx"):
        raise HTTPException(
            status_code=400,
            detail="Only .xlsx files are supported.",
        )

    raw = await file.read()

    try:
        products = parse_excel(raw)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc

    if not products:
        raise HTTPException(status_code=422, detail="Excel file contains no product rows.")

    count = await rag.ingest_products(redis_client, products)

    # Flush semantic cache — answers about old products are now stale
    flushed = await semantic_cache.flush_cache(redis_client)
    logger.info(
        "CACHE_INVALIDATED | inventory re-ingested | %d products loaded | %d cache entries cleared",
        count,
        flushed,
    )

    return IngestionResponse(
        message=f"Ingested {count} products successfully.",
        products_ingested=count,
    )
