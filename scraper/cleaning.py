"""Cleaning: RawProduct (strings) -> Product (typed), plus dedupe and anomaly flags.

Design rule: a value we can't parse becomes None (and shows up in the null-rate report);
it is never guessed.
"""

from __future__ import annotations

import logging
import re
import unicodedata
from dataclasses import dataclass, field
from datetime import date
from decimal import ROUND_HALF_UP, Decimal, InvalidOperation

from scraper.models import Product, RawProduct, StockStatus

log = logging.getLogger(__name__)

# Rows missing any of these can't be identified, so they are dropped (with a reason).
IDENTITY_FIELDS = ("product_id", "url", "title")
# Rows missing any of these are kept but flagged, so the client sees the gap.
REQUIRED_FIELDS = ("price", "currency")

RATING_WORDS = {"zero": 0, "one": 1, "two": 2, "three": 3, "four": 4, "five": 5}
_QTY_RE = re.compile(r"(\d+)\s*(?:available|left|in stock)", re.IGNORECASE)
_NUMBER_RE = re.compile(r"-?\d[\d,]*(?:\.\d+)?|-?\.\d+")


def clean_text(value: str | None) -> str | None:
    """Normalise unicode, collapse whitespace, trim. Empty -> None."""
    if value is None:
        return None
    value = unicodedata.normalize("NFKC", value)
    value = " ".join(value.split())
    return value or None


def parse_price(
    text: str | None, currency_map: dict[str, str]
) -> tuple[Decimal | None, str | None]:
    """'£51.77' -> (Decimal('51.77'), 'GBP'). Unparseable -> (None, None)."""
    text = clean_text(text)
    if not text:
        return None, None
    # Common real-world glitch: '£' decoded with the wrong charset shows up as 'Â£'.
    text = text.replace("Â", "")
    currency = None
    for symbol, code in currency_map.items():
        if symbol in text:
            currency = code
            break
    if currency is None:
        # Also accept an ISO code written out, e.g. "GBP 51.77".
        m = re.search(r"\b([A-Z]{3})\b", text)
        currency = m.group(1) if m else None
    m = _NUMBER_RE.search(text)
    if not m:
        return None, currency
    try:
        amount = Decimal(m.group(0).replace(",", "")).quantize(Decimal("0.01"))
    except InvalidOperation:
        return None, currency
    return amount, currency


def parse_stock(text: str | None, low_stock_threshold: int) -> tuple[StockStatus, int | None]:
    """'In stock (22 available)' -> (IN_STOCK, 22); 'Out of stock' -> (OUT_OF_STOCK, 0)."""
    text = clean_text(text)
    if not text:
        return StockStatus.UNKNOWN, None
    lower = text.lower()
    if any(p in lower for p in ("out of stock", "sold out", "unavailable")):
        return StockStatus.OUT_OF_STOCK, 0
    qty_match = _QTY_RE.search(text)
    qty = int(qty_match.group(1)) if qty_match else None
    if qty == 0:
        return StockStatus.OUT_OF_STOCK, 0
    if "in stock" in lower or "available" in lower or qty is not None:
        if qty is not None and qty <= low_stock_threshold:
            return StockStatus.LOW_STOCK, qty
        if "only" in lower and "left" in lower:
            return StockStatus.LOW_STOCK, qty
        return StockStatus.IN_STOCK, qty
    return StockStatus.UNKNOWN, qty


def parse_rating(text: str | None) -> int | None:
    """'Three' or '3' -> 3. Out of range/unknown -> None."""
    text = clean_text(text)
    if not text:
        return None
    value = RATING_WORDS.get(text.lower())
    if value is None and text.isdigit():
        value = int(text)
    return value if value is not None and 0 <= value <= 5 else None


def parse_int(text: str | None) -> int | None:
    text = clean_text(text)
    if not text:
        return None
    digits = text.replace(",", "")
    return int(digits) if digits.isdigit() else None


def discount_pct(price: Decimal | None, original: Decimal | None) -> Decimal | None:
    """Only computed when the site shows both prices; never assumed."""
    if price is None or original is None or original <= 0 or price > original:
        return None
    return ((original - price) / original * 100).quantize(Decimal("0.1"), ROUND_HALF_UP)


@dataclass
class CleanResult:
    products: list[Product]
    dropped: list[dict[str, str]] = field(default_factory=list)  # {"url", "reason"}
    duplicates_removed: int = 0


def clean_one(
    raw: RawProduct, run_date: date, currency_map: dict[str, str], low_stock_threshold: int
) -> Product | str:
    """Return a Product, or a drop reason string if the row can't be identified."""
    product_id = clean_text(raw.product_id)
    title = clean_text(raw.title)
    url = clean_text(raw.url)
    missing = [
        name
        for name, value in (("product_id", product_id), ("url", url), ("title", title))
        if not value
    ]
    if missing:
        return "missing_identity_field:" + ",".join(missing)

    price, currency = parse_price(raw.price, currency_map)
    original, _ = parse_price(raw.original_price, currency_map)
    status, qty = parse_stock(raw.stock, low_stock_threshold)
    return Product(
        product_id=product_id,
        url=url,
        title=title,
        brand=clean_text(raw.brand),
        category=clean_text(raw.category),
        price=price,
        currency=currency,
        original_price=original,
        discount_pct=discount_pct(price, original),
        stock_status=status,
        stock_qty=qty,
        rating=parse_rating(raw.rating),
        review_count=parse_int(raw.review_count),
        scraped_at=raw.scraped_at,
        run_date=run_date,
    )


def clean_records(
    raws: list[RawProduct],
    run_date: date,
    currency_map: dict[str, str],
    low_stock_threshold: int,
) -> CleanResult:
    """Clean every row, drop unidentifiable rows, dedupe on product_id (first one wins)."""
    result = CleanResult(products=[])
    seen: set[str] = set()
    for raw in raws:
        cleaned = clean_one(raw, run_date, currency_map, low_stock_threshold)
        if isinstance(cleaned, str):
            result.dropped.append({"url": raw.url, "reason": cleaned})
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
    products: list[Product],
    previous_prices: dict[str, Decimal],
    max_change_pct: float,
) -> list[dict[str, str]]:
    """Set Product.anomaly_flags in place and return a flat list for the report.

    Flags:
      price_non_positive   price is 0 or below
      price_jump           price moved more than max_change_pct since the previous run
      missing_required:X   a required field (price/currency) is missing
    """
    found: list[dict[str, str]] = []
    for p in products:
        flags: list[str] = []
        details: list[str] = []
        for name in REQUIRED_FIELDS:
            if getattr(p, name) is None:
                flags.append(f"missing_required:{name}")
        if p.price is not None and p.price <= 0:
            flags.append("price_non_positive")
            details.append(f"price={p.price}")
        old = previous_prices.get(p.product_id)
        if p.price is not None and p.price > 0 and old is not None and old > 0:
            change = (p.price - old) / old * 100
            if abs(change) > Decimal(str(max_change_pct)):
                flags.append("price_jump")
                details.append(f"{old} -> {p.price} ({change:+.1f}%)")
        p.anomaly_flags = ";".join(flags)
        for flag in flags:
            found.append(
                {
                    "product_id": p.product_id,
                    "flag": flag,
                    "detail": "; ".join(details) if flag.startswith("price") else "",
                }
            )
    return found
