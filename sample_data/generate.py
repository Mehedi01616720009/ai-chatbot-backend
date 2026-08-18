"""
Script to generate the sample inventory Excel file for testing.
Run once: python -m sample_data.generate
"""

import openpyxl

wb = openpyxl.Workbook()
ws = wb.active
ws.title = "Inventory"

headers = ["Name", "Type", "Color", "SKU", "Price", "Stock_Count", "Delivery_Charge"]
ws.append(headers)

products = [
    ["Classic White T-Shirt",   "Clothing",    "White",  "TS-001", 19.99, 200, 3.00],
    ["Navy Blue T-Shirt",       "Clothing",    "Blue",   "TS-002", 21.99, 150, 3.00],
    ["Black Slim Jeans",        "Clothing",    "Black",  "JN-001", 49.99, 80,  5.00],
    ["Grey Hoodie",             "Clothing",    "Grey",   "HD-001", 39.99, 60,  5.00],
    ["Red Sneakers",            "Footwear",    "Red",    "SN-001", 69.99, 45,  6.00],
    ["White Running Shoes",     "Footwear",    "White",  "SN-002", 79.99, 30,  6.00],
    ["Leather Wallet",          "Accessories", "Brown",  "WL-001", 29.99, 120, 2.50],
    ["Sunglasses UV400",        "Accessories", "Black",  "SG-001", 24.99, 90,  2.00],
    ["Baseball Cap",            "Accessories", "Navy",   "CP-001", 14.99, 200, 2.00],
    ["Yoga Pants",              "Activewear",  "Black",  "YP-001", 34.99, 70,  4.00],
    ["Sports Water Bottle",     "Sports",      "Blue",   "WB-001", 12.99, 300, 3.50],
    ["Backpack 20L",            "Bags",        "Green",  "BP-001", 54.99, 40,  7.00],
    ["Canvas Tote Bag",         "Bags",        "Beige",  "TB-001", 17.99, 110, 3.00],
    ["Wireless Earbuds",        "Electronics", "White",  "EB-001", 49.99, 55,  4.00],
    ["Phone Stand",             "Electronics", "Silver", "PS-001", 9.99,  400, 1.50],
]

for row in products:
    ws.append(row)

wb.save("sample_data/inventory_sample.xlsx")
print(f"Created sample_data/inventory_sample.xlsx with {len(products)} products.")
