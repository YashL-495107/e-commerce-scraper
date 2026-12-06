"""Fuel output contract: one row per station + fuel ("product").

Rules (same as books): a value the source doesn't publish is None, never invented.
- brand is always None: the open data deliberately excludes station names and brands.
- title is a DERIVED display label built only from published fields
  ("Gazole · 13001 Marseille · #13001004"). It is not a real station name.
- stock_status is IN_STOCK (a price is published) or OUT_OF_STOCK (an ongoing temporary
  shortage, "rupture temporaire"; the source then publishes no price, so price is None).
"""

from __future__ import annotations

from datetime import date, datetime
from decimal import Decimal

from pydantic import BaseModel

from scraper.models import StockStatus


class FuelPrice(BaseModel):
    product_id: str  # "<station_id>-<fuel>"
    station_id: str
    title: str  # derived label, see module docstring
    brand: str | None = None
    category: str  # fuel type as published: Gazole, SP95, SP98, E10, E85, GPLc
    price: Decimal | None = None  # EUR per litre
    currency: str = "EUR"
    unit: str = "litre"
    stock_status: StockStatus
    shortage_since: datetime | None = None  # UTC; start of the ongoing temporary shortage
    price_updated_at: datetime | None = None  # UTC; when the station last updated this price
    address: str | None = None
    postcode: str | None = None
    city: str | None = None
    department_code: str | None = None  # derived from the postcode
    department: str | None = None
    region_code: str | None = None
    region: str | None = None
    latitude: float | None = None
    longitude: float | None = None
    road_type: str | None = None  # "motorway" or "road" (published as A / R)
    station_closed: bool = False  # the station reports a temporary closure
    scraped_at: datetime  # UTC, when we downloaded the file
    run_date: date  # the day the official daily file covers
    anomaly_flags: str = ""


FUEL_COLUMNS: list[str] = list(FuelPrice.model_fields.keys())
