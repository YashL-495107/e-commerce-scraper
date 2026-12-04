"""Data models.

Two stages:
- RawProduct: strings exactly as found in the HTML (or None). No interpretation yet.
- Product:    clean, typed values ready for CSV/Parquet. This is the output contract.

Rule: if the site doesn't show a value, it is None. We never invent values.
"""

from __future__ import annotations

from datetime import date, datetime
from decimal import Decimal
from enum import StrEnum

from pydantic import BaseModel, Field


class StockStatus(StrEnum):
    IN_STOCK = "IN_STOCK"
    LOW_STOCK = "LOW_STOCK"
    OUT_OF_STOCK = "OUT_OF_STOCK"
    UNKNOWN = "UNKNOWN"


class RawProduct(BaseModel):
    url: str
    product_id: str | None = None
    title: str | None = None
    brand: str | None = None
    category: str | None = None
    price: str | None = None
    original_price: str | None = None
    stock: str | None = None
    rating: str | None = None
    review_count: str | None = None
    scraped_at: datetime


class Product(BaseModel):
    product_id: str
    url: str
    title: str
    brand: str | None = None
    category: str | None = None
    price: Decimal | None = None
    currency: str | None = Field(None, description="ISO 4217 code, e.g. GBP")
    original_price: Decimal | None = None
    discount_pct: Decimal | None = None
    stock_status: StockStatus = StockStatus.UNKNOWN
    stock_qty: int | None = None
    rating: int | None = Field(None, ge=0, le=5)
    review_count: int | None = Field(None, ge=0)
    scraped_at: datetime  # always UTC
    run_date: date  # UTC date of the run
    is_simulated: bool = False  # True only for demo-replay rows
    anomaly_flags: str = ""  # semicolon-separated, e.g. "price_non_positive;price_jump"


# Column order for every CSV/Parquet we write (keep stable: the dashboard depends on it).
PRODUCT_COLUMNS: list[str] = list(Product.model_fields.keys())
