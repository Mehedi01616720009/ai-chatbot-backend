from datetime import datetime
from typing import Literal
from uuid import UUID

from pydantic import BaseModel


class ChatRequest(BaseModel):
    query: str

    model_config = {
        "json_schema_extra": {
            "examples": [
                {"query": "How do I order a pant?"}
            ]
        }
    }


class ChatResponse(BaseModel):
    answer: str
    served_from: Literal["cache", "llm"]
    latency_ms: int

    model_config = {
        "json_schema_extra": {
            "examples": [
                {
                    "answer": "The provided product information doesn't include an ordering or checkout process.\n\nThe only pants listed are:\n\n- **Black Slim Jeans**\n- **SKU:** JN-001\n- **Price:** 49.99\n- **Stock:** 80\n- **Delivery Charge:** 5\n\nIf you want to order this item, please confirm the quantity you need.",
                    "served_from": "cache",
                    "latency_ms": 262
                }
            ]
        }
    }


class AuditLogEntry(BaseModel):
    id: UUID
    query: str
    answer: str
    served_from: str
    latency_ms: int | None
    created_at: datetime

    model_config = {
        "from_attributes": True,
        "json_schema_extra": {
            "examples": [
                {
                    "id": "e47835b6-295e-42cb-946a-3aa34ce5ab4d",
                    "query": "How do I order a pant?",
                    "answer": "The provided product information doesn't include an ordering or checkout process.\n\nThe only pants listed are:\n\n- **Black Slim Jeans**\n- **SKU:** JN-001\n- **Price:** 49.99\n- **Stock:** 80\n- **Delivery Charge:** 5\n\nIf you want to order this item, please confirm the quantity you need.",
                    "served_from": "cache",
                    "latency_ms": 262,
                    "created_at": "2026-08-20T06:22:13.351425Z"
                }
            ]
        }
    }


class AuditLogListResponse(BaseModel):
    total: int
    page: int
    page_size: int
    items: list[AuditLogEntry]

    model_config = {
        "json_schema_extra": {
            "examples": [
                {
                    "total": 1,
                    "page": 1,
                    "page_size": 20,
                    "items": [
                        {
                            "id": "e47835b6-295e-42cb-946a-3aa34ce5ab4d",
                            "query": "How do I order a pant?",
                            "answer": "The provided product information doesn't include an ordering or checkout process.\n\nThe only pants listed are:\n\n- **Black Slim Jeans**\n- **SKU:** JN-001\n- **Price:** 49.99\n- **Stock:** 80\n- **Delivery Charge:** 5\n\nIf you want to order this item, please confirm the quantity you need.",
                            "served_from": "cache",
                            "latency_ms": 262,
                            "created_at": "2026-08-20T06:22:13.351425Z"
                        }
                    ]
                }
            ]
        }
    }
