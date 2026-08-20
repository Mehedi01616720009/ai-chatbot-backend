"""
Semantic cache backed by Redis vector search (HNSW / cosine similarity).

Index: semantic_cache_idx
Fields:
  - query_text  (TEXT)
  - answer_text (TEXT)
  - embedding   (VECTOR, HNSW, cosine, dim=384)
"""

import uuid

import redis.asyncio as aioredis
from redis.commands.search.field import TextField, VectorField
from redis.commands.search.indexDefinition import IndexDefinition, IndexType
from redis.commands.search.query import Query

from app.config import settings
from app.services.embedding import embedding_to_bytes

CACHE_INDEX = "semantic_cache_idx"
CACHE_PREFIX = "cache:"
VECTOR_DIM = 384  # all-MiniLM-L6-v2


async def ensure_cache_index(client: aioredis.Redis) -> None:
    """Create the semantic cache index if it does not already exist."""
    try:
        await client.ft(CACHE_INDEX).info()
    except Exception:
        schema = (
            TextField("query_text"),
            TextField("answer_text"),
            VectorField(
                "embedding",
                "HNSW",
                {
                    "TYPE": "FLOAT32",
                    "DIM": VECTOR_DIM,
                    "DISTANCE_METRIC": "COSINE",
                },
            ),
        )
        await client.ft(CACHE_INDEX).create_index(
            schema,
            definition=IndexDefinition(
                prefix=[CACHE_PREFIX], index_type=IndexType.HASH
            ),
        )


async def search_cache(
    client: aioredis.Redis, embedding: list[float]
) -> str | None:
    """
    Search for a semantically similar cached answer.
    Returns the cached answer string if similarity >= threshold, else None.
    Redis returns cosine *distance* (0 = identical, 1 = orthogonal), so we
    convert: similarity = 1 - distance.
    """
    vec_bytes = embedding_to_bytes(embedding)
    q = (
        Query("*=>[KNN 1 @embedding $vec AS score]")
        .sort_by("score")
        .return_fields("answer_text", "score")
        .paging(0, 1)
        .dialect(2)
    )
    results = await client.ft(CACHE_INDEX).search(q, query_params={"vec": vec_bytes})

    if not results.docs:
        return None

    doc = results.docs[0]
    distance = float(doc.score)
    similarity = 1.0 - distance

    if similarity >= settings.similarity_threshold:
        return doc.answer_text

    return None


async def store_in_cache(
    client: aioredis.Redis,
    query: str,
    answer: str,
    embedding: list[float],
) -> None:
    """Store a new query/answer pair with its embedding in the cache."""
    key = f"{CACHE_PREFIX}{uuid.uuid4()}"
    await client.hset(
        key,
        mapping={
            "query_text": query,
            "answer_text": answer,
            "embedding": embedding_to_bytes(embedding),
        },
    )


async def flush_cache(client: aioredis.Redis) -> int:
    """
    Delete ALL entries from the semantic cache.
    Called after inventory re-ingest so stale product Q&A pairs
    are not served from cache with outdated data.
    Returns the number of keys deleted.
    """
    keys = await client.keys(f"{CACHE_PREFIX}*")
    if keys:
        await client.delete(*keys)
    return len(keys)

