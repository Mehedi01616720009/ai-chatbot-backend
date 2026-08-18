"""
Excel parser utility.
Parses an .xlsx file and returns a list of product dicts.
Expected columns: Name, Type, Color, SKU, Price, Stock_Count, Delivery_Charge
"""

from io import BytesIO

import openpyxl

REQUIRED_COLUMNS = {"Name", "Type", "Color", "SKU", "Price", "Stock_Count", "Delivery_Charge"}


def parse_excel(file_bytes: bytes) -> list[dict]:
    """
    Parse an Excel (.xlsx) file from raw bytes.
    Returns a list of dicts, one per non-empty row.
    Raises ValueError if required columns are missing.
    """
    wb = openpyxl.load_workbook(BytesIO(file_bytes), data_only=True)
    ws = wb.active

    # Read header row
    headers = [cell.value for cell in next(ws.iter_rows(min_row=1, max_row=1))]
    headers = [str(h).strip() if h is not None else "" for h in headers]

    missing = REQUIRED_COLUMNS - set(headers)
    if missing:
        raise ValueError(f"Excel file is missing required columns: {missing}")

    products: list[dict] = []
    for row in ws.iter_rows(min_row=2, values_only=True):
        # Skip entirely empty rows
        if all(cell is None for cell in row):
            continue
        product = {headers[i]: row[i] for i in range(len(headers))}
        products.append(product)

    return products
