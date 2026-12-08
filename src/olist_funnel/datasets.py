"""The eight Olist CSV files this project uses and the raw tables they load into.

The SHA-256 values pin the exact files the analysis was built on, so a changed
mirror is caught at download time instead of silently shifting the results.
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class RawFile:
    """One source CSV and the raw.<table> it is copied into."""

    filename: str
    table: str
    sha256: str


RAW_FILES: tuple[RawFile, ...] = (
    RawFile(
        "olist_customers_dataset.csv",
        "customers",
        "983a422239e1712ded753b3bf9ecf47dc73f144d306029dcfa99e70a226883d2",
    ),
    RawFile(
        "olist_orders_dataset.csv",
        "orders",
        "8df58ef3d2d7e9944010f7beecd9b75367f5588ec6e3c91cec19ae3345ef9ecf",
    ),
    RawFile(
        "olist_order_items_dataset.csv",
        "order_items",
        "0bc4d068c4fe38cbb01bd90e8746e3c613fe7b4baef75fab7b0e329701c3e279",
    ),
    RawFile(
        "olist_order_payments_dataset.csv",
        "order_payments",
        "4f713964f2815dbbaa40b9488268c55aac3627bfce5aa96cf58d1f3616de3cc0",
    ),
    RawFile(
        "olist_order_reviews_dataset.csv",
        "order_reviews",
        "0dff69f6fed33a13648020198ea94d7ae12afbdd4904186c6cd904e27a3e1ccd",
    ),
    RawFile(
        "olist_products_dataset.csv",
        "products",
        "3e6569628a17fbc75fd206ee357b59e20364b9afa90f5b6cd5b4d624c58aa9cc",
    ),
    RawFile(
        "olist_sellers_dataset.csv",
        "sellers",
        "1f643d2b950373b85735e7794b20986f528d7a000432e7c6f9bcbb44d0846a0e",
    ),
    RawFile(
        "product_category_name_translation.csv",
        "category_translation",
        "9da093e114e517534d7a6903b253b0d24a582830b99ea9e8ef48a90b79d60967",
    ),
)
