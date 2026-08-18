"""
RAG (Retrieval-Augmented Generation) service.

Index: rag_products_idx
Fields:
  - product_text (TEXT)   — human-readable product description
  - embedding    (VECTOR, HNSW, cosine, dim=384)
"""

import uuid

import redis.asyncio as aioredis
from redis.commands.search.field import TextField, VectorField
from redis.commands.search.indexDefinition import IndexDefinition, IndexType
from redis.commands.search.query import Query

from app.config import settings
from app.services.embedding import embedding_to_bytes, get_embedding

RAG_INDEX = "rag_products_idx"
RAG_PREFIX = "product:"
VECTOR_DIM = 384


def build_product_text(product: dict) -> str:
    """Convert a product dict row into a descriptive text string for embedding."""
    return (
        f"Name: {product.get('Name', '')} | "
        f"Type: {product.get('Type', '')} | "
        f"Color: {product.get('Color', '')} | "
        f"SKU: {product.get('SKU', '')} | "
        f"Price: {product.get('Price', '')} | "
        f"Stock: {product.get('Stock_Count', '')} | "
        f"Delivery Charge: {product.get('Delivery_Charge', '')}"
    )


async def ensure_rag_index(client: aioredis.Redis) -> None:
    """Create the RAG product index if it does not already exist."""
    try:
        await client.ft(RAG_INDEX).info()
    except Exception:
        schema = (
            TextField("product_text"),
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
        await client.ft(RAG_INDEX).create_index(
            schema,
            definition=IndexDefinition(
                prefix=[RAG_PREFIX], index_type=IndexType.HASH
            ),
        )


async def ingest_products(
    client: aioredis.Redis, products: list[dict]
) -> int:
    """
    Embed and store each product in the RAG Redis index.
    Returns the number of products successfully ingested.
    """
    count = 0
    pipe = client.pipeline()
    for product in products:
        text = build_product_text(product)
        embedding = get_embedding(text)
        key = f"{RAG_PREFIX}{uuid.uuid4()}"
        pipe.hset(
            key,
            mapping={
                "product_text": text,
                "embedding": embedding_to_bytes(embedding),
            },
        )
        count += 1
    await pipe.execute()
    return count


async def retrieve_context(
    client: aioredis.Redis, query_embedding: list[float]
) -> str:
    """
    Retrieve the top-K most relevant product descriptions for a query.
    Returns them as a single newline-joined context string.
    """
    vec_bytes = embedding_to_bytes(query_embedding)
    k = settings.top_k_rag
    q = (
        Query(f"*=>[KNN {k} @embedding $vec AS score]")
        .sort_by("score")
        .return_fields("product_text", "score")
        .paging(0, k)
        .dialect(2)
    )
    results = await client.ft(RAG_INDEX).search(q, query_params={"vec": vec_bytes})

    if not results.docs:
        return "No relevant product data found."

    return "\n".join(doc.product_text for doc in results.docs)
