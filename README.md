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
[Semantic Cache]  ← Redis Stack (HNSW vector search, cosine similarity)
    │
    ├─ HIT (similarity ≥ 0.90) ──► Return cached answer
    │                                      │
    │                               [Audit Log: served_from=cache]
    │
    └─ MISS ──────────────────────► [RAG: top-3 product context from Redis]
                                           │
                                    [Anthropic Claude (LLM)]
                                           │
                                    [Store in cache]
                                           │
                                    [Audit Log: served_from=llm]
```

### Key Design Decisions

| Decision                                  | Rationale                                                                                              |
| ----------------------------------------- | ------------------------------------------------------------------------------------------------------ |
| **Local embeddings** (`all-MiniLM-L6-v2`) | Anthropic has no embeddings API; this runs inside the container — zero cost, no cold start after build |
| **Separate Redis indexes**                | `semantic_cache_idx` for Q&A cache; `rag_products_idx` for products — keeps concerns isolated          |
| **Cache-first even for product queries**  | Semantic cache is checked before RAG runs — repeated product questions skip the full pipeline          |
| **Synchronous audit log**                 | Written before the response is returned — guarantees 100% capture rate                                 |
| **Similarity threshold = 0.90**           | Tunable via `SIMILARITY_THRESHOLD` env var. Uses cosine distance → `similarity = 1 - distance`         |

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
- An [Anthropic API key](https://console.anthropic.com/)

### 1. Configure environment

```bash
cp .env.example .env
# Edit .env and set your ANTHROPIC_API_KEY
```

### 2. Build and run

```bash
docker-compose up --build
```

The API will be available at **http://localhost:8000**.  
RedisInsight UI (optional) at **http://localhost:8001**.

### 3. Generate the sample Excel file (optional)

```bash
pip install openpyxl
python -m sample_data.generate
```

---

## API Endpoints

All endpoints are prefixed with `/api/v1`.

### `POST /chat`

Send a user query. Returns an answer, the source (`cache` or `llm`), and latency.

```bash
curl -X POST http://localhost:8000/api/v1/chat \
  -H "Content-Type: application/json" \
  -d '{"query": "Do you have blue t-shirts in stock?"}'
```

**Response:**

```json
{
    "answer": "Yes, we carry the Navy Blue T-Shirt (SKU: TS-002) priced at $21.99 with 150 units in stock.",
    "served_from": "llm",
    "latency_ms": 843
}
```

Send the same (or similar) question again → `served_from: "cache"`.

---

### `POST /inventory/ingest`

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

---

### `GET /chat/audit-logs`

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

FastAPI auto-generates docs at:

- **Swagger UI:** http://localhost:8000/docs
- **ReDoc:** http://localhost:8000/redoc

---

## Running Tests

```bash
pip install -r requirements.txt pytest httpx
pytest tests/ -v
```
