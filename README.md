# FDE Chatbot Backend

AI chatbot backend with **semantic caching**, **RAG-based inventory grounding**, and **strict audit logging**.

---

## Architecture

```
User Query
    │
    ▼
[Embedding Service]  ← sentence-transformers (all-MiniLM-L6-v2, local)
    │
    ▼
[Semantic Cache]  ← Redis / Valkey (HNSW vector search, cosine similarity)
    │
    ├─ HIT (similarity ≥ 0.90) ──► Return cached answer
    │                                      │
    │                               [Audit Log: served_from=cache]
    │
    └─ MISS ──────────────────────► [RAG: top-3 product context from Redis]
                                           │
                                    [LLM via OpenRouter]
                                           │
                                    [Store in cache]
                                           │
                                    [Audit Log: served_from=llm]
```

### Key Design Decisions

| Decision                                  | Rationale                                                                                        |
| ----------------------------------------- | ------------------------------------------------------------------------------------------------ |
| **Local embeddings** (`all-MiniLM-L6-v2`) | Runs inside the container — zero cost, no external API dependency                                |
| **Pluggable LLM providers**               | `llm.py` re-exports `call_llm` from the active provider. Switching LLMs = one import line change |
| **OpenRouter as active LLM**              | Routes to 200+ models under one API key; model switchable via `OPENROUTER_MODEL` env var         |
| **Anthropic kept as alternative**         | `llm_anthropic.py` is ready — activate by changing one line in `llm.py`                          |
| **Separate Redis indexes**                | `semantic_cache_idx` for Q&A cache; `rag_products_idx` for products — keeps concerns isolated    |
| **Cache-first even for product queries**  | Semantic cache is checked before RAG runs — repeated product questions skip the full pipeline    |
| **Synchronous audit log**                 | Written before the response is returned — guarantees 100% capture rate                           |
| **Similarity threshold = 0.90**           | Tunable via `SIMILARITY_THRESHOLD` env var. Uses cosine distance → `similarity = 1 - distance`   |

### LLM Provider System

The project uses a **Strategy Pattern** for LLM providers. To switch providers, edit one line in `app/services/llm.py`:

```python
# Currently active:
from app.services.llm_openrouter import call_llm

# To switch to Anthropic direct:
from app.services.llm_anthropic import call_llm
```

To switch models without any code change, just update `.env`:

```bash
# Free models (no credits required):
OPENROUTER_MODEL=qwen/qwen3.8-27b

# Paid models (requires OpenRouter credits):
OPENROUTER_MODEL=anthropic/claude-3.5-haiku
OPENROUTER_MODEL=microsoft/gpt-oss-120b
```

### Audit Log Schema

```sql
CREATE TABLE audit_logs (
    id          UUID PRIMARY KEY,
    query       TEXT NOT NULL,
    answer      TEXT NOT NULL,
    served_from VARCHAR(10) NOT NULL,  -- 'cache' | 'llm'
    latency_ms  INTEGER,
    created_at  TIMESTAMPTZ DEFAULT NOW()
);
```

---

## Quick Start

### Prerequisites

- Docker & Docker Compose
- An [OpenRouter API key](https://openrouter.ai/keys)
- A PostgreSQL database (Render, NeonDB, or local)
- A Redis-compatible instance with **vector search support** (see Redis/Valkey section below)

### 1. Configure environment

```bash
cp .env.example .env
# Edit .env — set OPENROUTER_API_KEY, DATABASE_URL, REDIS_URL
```

### 2. Build and run

```bash
docker compose up --build
```

The API will be available at **http://localhost:8000**.

### 3. Generate the sample Excel file (optional)

```bash
python3 -m sample_data.generate
```

---

## API Endpoints

All endpoints are prefixed with `/api/v1`.

### `POST /api/v1/chat`

Send a user query. Returns an answer, the source (`cache` or `llm`), and latency.

```bash
curl -X POST http://localhost:8000/api/v1/chat \
  -H "Content-Type: application/json" \
  -d '{"query": "Do you have blue t-shirts in stock?"}'
```

**Response (LLM path — first time):**

```json
{
    "answer": "The provided product information doesn't include an ordering or checkout process.\n\nThe only pants listed are:\n\n- **Black Slim Jeans**\n- **SKU:** JN-001\n- **Price:** 49.99\n- **Stock:** 80\n- **Delivery Charge:** 5\n\nIf you want to order this item, please confirm the quantity you need.",
    "served_from": "llm",
    "latency_ms": 1843
}
```

Send the same (or similar) question again → `served_from: "cache"` and much lower latency:

```json
{
    "answer": "The provided product information doesn't include an ordering or checkout process.\n\nThe only pants listed are:\n\n- **Black Slim Jeans**\n- **SKU:** JN-001\n- **Price:** 49.99\n- **Stock:** 80\n- **Delivery Charge:** 5\n\nIf you want to order this item, please confirm the quantity you need.",
    "served_from": "cache",
    "latency_ms": 262
}
```

---

### `POST /api/v1/inventory/ingest`

Upload an `.xlsx` inventory file. Required columns: `Name`, `Type`, `Color`, `SKU`, `Price`, `Stock_Count`, `Delivery_Charge`.

```bash
curl -X POST http://localhost:8000/api/v1/inventory/ingest \
  -F "file=@sample_data/inventory_sample.xlsx"
```

**Response:**

```json
{
    "message": "Ingested 15 products successfully.",
    "products_ingested": 15
}
```

## Cache Event Logging

Every chat request emits one of the following log lines:

```
# Served from semantic cache
INFO CACHE_HIT  | latency=262ms | query='How do I order a pant?'

# Not in cache — routed to LLM
INFO CACHE_MISS | routing to LLM | query='What blue t-shirts do you have?'

# After inventory re-ingest — stale cache cleared automatically
INFO CACHE_INVALIDATED | inventory re-ingested | 15 products loaded | 8 cache entries cleared
```

> `CACHE_INVALIDATED` is triggered automatically every time `/api/v1/inventory/ingest` is called.
> Old Q&A cache entries are flushed so users never get answers about stale product data.

---

Paginated audit log viewer.

```bash
curl "http://localhost:8000/api/v1/chat/audit-logs?page=1&page_size=10"
```

**Response:**

```json
{
    "total": 42,
    "page": 1,
    "page_size": 10,
    "items": [
        {
            "id": "...",
            "query": "Do you have blue t-shirts?",
            "answer": "Yes, we carry...",
            "served_from": "cache",
            "latency_ms": 12,
            "created_at": "2026-08-18T08:00:00Z"
        }
    ]
}
```

---

### `GET /health`

```bash
curl http://localhost:8000/health
# {"status": "ok"}
```

---

## Interactive Docs

FastAPI auto-generates Swagger UI at:

- **Swagger UI:** http://localhost:8000/docs

---

## ⚠️ Known Issue — Redis Vector Search

This project relies on **Redis Search** (the `FT.CREATE` / `FT.SEARCH` commands) for HNSW vector indexing. Not all Redis deployments include this module.

### The problem with Redis Cloud (free tier)

Redis Cloud's free tier and standard plans **do not enable the RedisSearch module by default**. If your Redis instance does not have the module, the app will fail at startup when trying to create the vector indexes.

**Symptoms:**

```
redis.exceptions.ResponseError: ERR unknown command 'FT.CREATE'
```

**Workarounds:**

- Use a Redis Cloud plan that explicitly includes the **Redis Stack** add-on (paid)
- Run Redis Stack locally: `docker run -p 6379:6379 redis/redis-stack-server`
- **Switch to Valkey** (recommended — see below)

---

## Valkey — Recommended Alternative to Redis

[Valkey](https://valkey.io) is an open-source, community-driven fork of Redis, maintained by the **Linux Foundation**. It was created in 2024 after Redis changed its license from BSD to a proprietary model.

### Why Valkey over Redis?

|                        | Redis                          | Valkey                           |
| ---------------------- | ------------------------------ | -------------------------------- |
| **License**            | SSPL / RSALv2 (proprietary)    | BSD 3-Clause (fully open source) |
| **Maintained by**      | Redis Ltd.                     | Linux Foundation                 |
| **API compatibility**  | —                              | 100% Redis-compatible            |
| **Vector search**      | Requires Redis Stack module    | Supported via compatible modules |
| **Cloud availability** | Redis Cloud (paid for modules) | Multiple open-source providers   |

### Using Valkey locally

Replace the Redis container in your setup:

```bash
# Run Valkey with vector search support
docker run -p 6379:6379 valkey/valkey:latest
```

Or update `docker-compose.yml`:

```yaml
services:
    valkey:
        image: valkey/valkey:latest
        ports:
            - "6379:6379"
```

Then update `.env`:

```bash
REDIS_URL=redis://localhost:6379
```

No code changes are needed — `redis-py` is fully compatible with Valkey.

---

## Running Tests

```bash
pip install -r requirements.txt pytest httpx
pytest tests/ -v
```
