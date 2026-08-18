"""
Tests for the inventory ingestion endpoint.
"""

from io import BytesIO
from unittest.mock import AsyncMock, patch

import openpyxl
import pytest
from fastapi.testclient import TestClient

from app.main import app


@pytest.fixture
def client():
    with TestClient(app) as c:
        yield c


def make_xlsx(rows: list[list]) -> bytes:
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.append(["Name", "Type", "Color", "SKU", "Price", "Stock_Count", "Delivery_Charge"])
    for row in rows:
        ws.append(row)
    buf = BytesIO()
    wb.save(buf)
    return buf.getvalue()


@patch("app.routers.inventory.rag.ingest_products", new_callable=AsyncMock)
def test_ingest_success(mock_ingest, client):
    mock_ingest.return_value = 2
    xlsx_bytes = make_xlsx([
        ["Blue T-Shirt", "Clothing", "Blue", "TS-001", 19.99, 100, 3.0],
        ["Red Sneakers", "Footwear", "Red",  "SN-001", 59.99, 50,  5.0],
    ])
    resp = client.post(
        "/api/v1/inventory/ingest",
        files={"file": ("inventory.xlsx", xlsx_bytes, "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")},
    )
    assert resp.status_code == 200
    assert resp.json()["products_ingested"] == 2


def test_ingest_wrong_file_type(client):
    resp = client.post(
        "/api/v1/inventory/ingest",
        files={"file": ("data.csv", b"a,b,c", "text/csv")},
    )
    assert resp.status_code == 400
    assert "xlsx" in resp.json()["detail"].lower()


def test_ingest_missing_columns(client):
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.append(["Name", "Price"])  # missing required columns
    ws.append(["Widget", 9.99])
    buf = BytesIO()
    wb.save(buf)

    resp = client.post(
        "/api/v1/inventory/ingest",
        files={"file": ("bad.xlsx", buf.getvalue(), "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")},
    )
    assert resp.status_code == 422
