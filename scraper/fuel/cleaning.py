"""Cleaning: RawFuelRow (strings) -> FuelPrice (typed), plus dedupe and anomaly flags.

Same rules as the books cleaner: unparseable -> None (visible in the null-rate report),
never guessed; rows we can't identify are dropped with a reason.
"""

from __future__ import annotations

import csv
import logging
from dataclasses import dataclass, field
from datetime import UTC, date, datetime
from decimal import Decimal, InvalidOperation
from functools import cache
from importlib import resources
from zoneinfo import ZoneInfo

from scraper.cleaning import clean_text
from scraper.config import FuelConfig
from scraper.fuel.models import FuelPrice
from scraper.fuel.parser import RawFuelRow
from scraper.models import StockStatus

log = logging.getLogger(__name__)

# The feed's timestamps are French local time with no offset. We convert them to UTC so every
# timestamp in our outputs means the same thing. (On Windows, zoneinfo needs the `tzdata`
# package, which pyproject.toml installs there.)
PARIS = ZoneInfo("Europe/Paris")
ROAD_TYPES = {"A": "motorway", "R": "road"}
# Kept even with no price (an out-of-stock fuel has none, legitimately).
REQUIRED_FIELDS = ("postcode", "city")


@cache
def departments() -> dict[str, dict[str, str]]:
    """department_code -> {department, region_code, region} (INSEE names, committed CSV)."""
    text = resources.files("scraper.fuel").joinpath("departments.csv").read_text("utf-8")
    return {row["department_code"]: row for row in csv.DictReader(text.splitlines())}


def department_code(postcode: str | None) -> str | None:
    """French postcodes start with the department number, with two exceptions:
    Corsica (20xxx -> 2A below 20200, else 2B) and overseas (97x -> 3 digits).
    A few communes near borders have a neighbour's postcode; we accept that small error."""
    if not postcode or len(postcode) != 5 or not postcode.isdigit():
        return None
    if postcode.startswith("20"):
        code = "2A" if int(postcode) < 20200 else "2B"
    elif postcode.startswith("97"):
        code = postcode[:3]
    else:
        code = postcode[:2]
    return code if code in departments() else None


def parse_local_time(text: str | None) -> datetime | None:
    """'2026-12-05T08:30:00' or '2026-12-05 08:30:00' (Paris time) -> aware UTC datetime."""
    text = clean_text(text)
    if not text:
        return None
    try:
        local = datetime.fromisoformat(text.replace(" ", "T"))
    except ValueError:
        return None
    if local.tzinfo is None:
        local = local.replace(tzinfo=PARIS)
    return local.astimezone(UTC)


def parse_price(text: str | None) -> Decimal | None:
    """'1.975' -> Decimal('1.975') (EUR per litre, 3 decimals as published)."""
    text = clean_text(text)
    if not text:
        return None
    try:
        return Decimal(text.replace(",", ".")).quantize(Decimal("0.001"))
    except InvalidOperation:
        return None


def parse_coordinate(text: str | None) -> float | None:
    """The feed stores degrees x 100000 (official FAQ). 0 / empty = not published."""
    text = clean_text(text)
    try:
        value = float(text) / 100000 if text else 0.0
    except ValueError:
        return None
    return round(value, 6) if value else None


def clean_city(text: str | None) -> str | None:
    """'SAINT-DENIS-LèS-BOURG' -> 'Saint-Denis-Lès-Bourg'. Mixed-case names are kept as-is."""
    text = clean_text(text)
    if not text:
        return None
    letters = [c for c in text if c.isalpha()]
    if letters and sum(c.isupper() for c in letters) / len(letters) > 0.7:
        text = text.title()
    return text


def display_label(fuel: str, postcode: str | None, city: str | None, station_id: str) -> str:
    """'Gazole · 13001 Marseille · #13001004'. Derived from published fields only: the open
    data has no station names, so this is a label, not a name."""
    place = " ".join(p for p in (postcode, city) if p) or "unknown place"
    return f"{fuel} · {place} · #{station_id}"


@dataclass
class FuelCleanResult:
    products: list[FuelPrice]
    dropped: list[dict[str, str]] = field(default_factory=list)  # {"url", "reason"}
    duplicates_removed: int = 0


def clean_one(raw: RawFuelRow, run_date: date, scraped_at: datetime) -> FuelPrice | str:
    station_id = clean_text(raw.station_id)
    fuel = clean_text(raw.fuel)
    missing = [n for n, v in (("station_id", station_id), ("fuel", fuel)) if not v]
    if missing:
        return "missing_identity_field:" + ",".join(missing)
    postcode = clean_text(raw.postcode)
    city = clean_city(raw.city)
    code = department_code(postcode)
    dept = departments().get(code or "", {})
    in_shortage = raw.price is None and raw.shortage_start is not None
    return FuelPrice(
        product_id=f"{station_id}-{fuel}",
        station_id=station_id,
        title=display_label(fuel, postcode, city, station_id),
        category=fuel,
        price=parse_price(raw.price),
        stock_status=StockStatus.OUT_OF_STOCK if in_shortage else StockStatus.IN_STOCK,
        shortage_since=parse_local_time(raw.shortage_start) if in_shortage else None,
        price_updated_at=parse_local_time(raw.price_updated),
        address=clean_text(raw.address),
        postcode=postcode,
        city=city,
        department_code=code,
        department=dept.get("department"),
        region_code=dept.get("region_code"),
        region=dept.get("region"),
        latitude=parse_coordinate(raw.latitude),
        longitude=parse_coordinate(raw.longitude),
        road_type=ROAD_TYPES.get(clean_text(raw.road_type) or ""),
        station_closed=raw.station_closed,
        scraped_at=scraped_at,
        run_date=run_date,
    )


def clean_rows(raws: list[RawFuelRow], run_date: date, scraped_at: datetime) -> FuelCleanResult:
    """Clean every row, drop unidentifiable ones, dedupe on product_id (first one wins)."""
    result = FuelCleanResult(products=[])
    seen: set[str] = set()
    for raw in raws:
        cleaned = clean_one(raw, run_date, scraped_at)
        if isinstance(cleaned, str):
            result.dropped.append({"url": f"station {raw.station_id}", "reason": cleaned})
            continue
        if cleaned.product_id in seen:
            result.duplicates_removed += 1
            continue
        seen.add(cleaned.product_id)
        result.products.append(cleaned)
    if result.dropped:
        log.warning("Dropped %d rows during cleaning", len(result.dropped))
    return result


def flag_anomalies(
    products: list[FuelPrice], previous_prices: dict[str, Decimal], cfg: FuelConfig
) -> list[dict[str, str]]:
    """Set FuelPrice.anomaly_flags in place and return a flat list for the report.

    Flags:
      missing_required:X   postcode/city missing, or price missing on an IN_STOCK row
                           (OUT_OF_STOCK rows legitimately have no price: not flagged)
      price_non_positive   price is 0 or below
      price_out_of_range   price outside [price_min_eur, price_max_eur] per litre
      price_jump           moved more than price_change_anomaly_pct since the previous run
                           (only rows with history, i.e. the committed departments)
    """
    low, high = Decimal(str(cfg.price_min_eur)), Decimal(str(cfg.price_max_eur))
    max_jump = Decimal(str(cfg.price_change_anomaly_pct))
    found: list[dict[str, str]] = []
    for p in products:
        flags: list[tuple[str, str]] = []
        for name in REQUIRED_FIELDS:
            if getattr(p, name) is None:
                flags.append((f"missing_required:{name}", ""))
        if p.price is None and p.stock_status != StockStatus.OUT_OF_STOCK:
            flags.append(("missing_required:price", ""))
        if p.price is not None:
            if p.price <= 0:
                flags.append(("price_non_positive", f"price={p.price}"))
            elif not low <= p.price <= high:
                flags.append(("price_out_of_range", f"price={p.price}"))
            old = previous_prices.get(p.product_id)
            if p.price > 0 and old is not None and old > 0:
                change = (p.price - old) / old * 100
                if abs(change) > max_jump:
                    flags.append(("price_jump", f"{old} -> {p.price} ({change:+.1f}%)"))
        p.anomaly_flags = ";".join(f for f, _ in flags)
        found += [{"product_id": p.product_id, "flag": f, "detail": d} for f, d in flags]
    return found
