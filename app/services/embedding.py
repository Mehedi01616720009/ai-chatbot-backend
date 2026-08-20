"""
Embedding service using sentence-transformers (all-MiniLM-L6-v2).
Runs fully locally — no external API required.
"""

from functools import lru_cache

import numpy as np
from sentence_transformers import SentenceTransformer

from app.config import settings


@lru_cache(maxsize=1)
def _load_model() -> SentenceTransformer:
    """Load the model once and cache it for the lifetime of the process."""
    return SentenceTransformer(settings.embedding_model)


def get_embedding(text: str) -> list[float]:
    """Return a normalized float32 embedding vector for the given text."""
    model = _load_model()
    embedding: np.ndarray = model.encode(
        text,
        normalize_embeddings=True,
        show_progress_bar=False,  # suppress tqdm noise in Docker logs
    )
    return embedding.astype(np.float32).tolist()


def embedding_to_bytes(embedding: list[float]) -> bytes:
    """Convert a float list to raw bytes for Redis storage."""
    return np.array(embedding, dtype=np.float32).tobytes()
