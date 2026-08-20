"""
FastAPI application entry point.
Handles startup/shutdown of Redis connection and DB table creation.
"""

import logging
import sys

import redis.asyncio as aioredis
from fastapi import FastAPI

# Configure root logger with a real StreamHandler.
# logging.getLogger().setLevel(INFO) alone is not enough — without a handler,
# Python's lastResort handler silently drops INFO messages.
# basicConfig adds a StreamHandler to root if none exist, which persists
# through uvicorn's logging setup (uvicorn only touches its own loggers).
logging.basicConfig(
    level=logging.INFO,
    format="%(levelname)s:%(name)s: %(message)s",
    stream=sys.stdout,
    force=True,  # override any pre-existing root config
)

from app.config import settings
from app.database import Base, engine
from app.routers import chat, inventory
from app.services.rag import ensure_rag_index
from app.services.semantic_cache import ensure_cache_index

app = FastAPI(
    title="FDE Chatbot API",
    description="Semantic caching + RAG-grounded AI chatbot backend",
    version="1.0.0",
    redoc_url=None,
)


@app.on_event("startup")
async def startup() -> None:
    # Create PostgreSQL tables (idempotent)
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    # Connect to Redis and ensure vector indexes exist
    redis_client = aioredis.from_url(settings.redis_url, decode_responses=False)
    app.state.redis = redis_client

    await ensure_cache_index(redis_client)
    await ensure_rag_index(redis_client)


@app.on_event("shutdown")
async def shutdown() -> None:
    await app.state.redis.aclose()
    await engine.dispose()


# Register routers
app.include_router(chat.router)
app.include_router(inventory.router)


@app.get("/health", tags=["Health"])
async def health() -> dict:
    return {"status": "ok"}
