"""Quality checks that fit fuel data. Any failed check flips the run to FAIL, and then
data/fuel/ is left untouched (bad data never replaces good data).

- robots_txt         the host's robots.txt allows the file (a block is a real FAIL)
- source_published   the official file for that date exists and is the right file
- source_fresh       enough prices were actually updated on that date (else the feed is stale)
- price_validity     almost all prices are inside a plausible EUR/litre range; many outliers at
                     once usually mean the publisher changed the format (like a broken selector)
- required_fields    postcode/city (and price on IN_STOCK rows) are filled for almost all rows
- row_count          the books gate, re-used: all-France rows vs the trailing average
Informational only (never fails): stale_price_share.

If the only failures are source_published / source_fresh, the run is SKIPPED, not FAIL (see
pipeline.mark_skipped): the file is late, and the next runs retry that day.
"""

from __future__ import annotations

from datetime import date, timedelta

from scraper.config import FuelConfig
from scraper.fuel.cleaning import PARIS
from scraper.fuel.models import FuelPrice
from scraper.models import StockStatus
from scraper.quality_gate import check_row_count
from scraper.validation import CheckResult


def source_published(ok: bool, message: str) -> CheckResult:
    return CheckResult(name="source_published", passed=ok, message=message)


def robots_allowed(ok: bool, message: str) -> CheckResult:
    return CheckResult(name="robots_txt", passed=ok, message=message)


def source_fresh(products: list[FuelPrice], run_date: date, cfg: FuelConfig) -> CheckResult:
    """Share of prices stamped on run_date, counted in PARIS time: that is the day the file
    covers. Many stations update automatically just after midnight, which is still the day
    before in UTC, so counting UTC dates hid most of a Sunday's updates (2026-12-20 was
    skipped by mistake). An old file republished under a new date scores 0%."""
    priced = [p for p in products if p.price_updated_at is not None]
    updated = sum(p.price_updated_at.astimezone(PARIS).date() >= run_date for p in priced)
    share = updated / len(priced) if priced else 0.0
    passed = share >= cfg.min_updated_share
    return CheckResult(
        name="source_fresh",
        passed=passed,
        message=(
            f"{share:.1%} of prices updated on {run_date}, Paris time "
            f"(minimum {cfg.min_updated_share:.0%})"
            + ("" if passed else " — the source didn't really publish that day")
        ),
        details={"updated_on_run_date": updated, "priced_rows": len(priced)},
    )


def stale_price_share(products: list[FuelPrice], run_date: date, days: int) -> float:
    """Share of priced rows whose price wasn't updated in the last `days` days."""
    priced = [p for p in products if p.price_updated_at is not None]
    if not priced:
        return 0.0
    cutoff = run_date - timedelta(days=days)
    return round(sum(p.price_updated_at.date() < cutoff for p in priced) / len(priced), 4)


def price_validity(products: list[FuelPrice], cfg: FuelConfig) -> CheckResult:
    priced = [p.price for p in products if p.price is not None]
    bad = sum(not cfg.price_min_eur <= float(x) <= cfg.price_max_eur for x in priced)
    share = bad / len(priced) if priced else 1.0
    passed = bool(priced) and share <= cfg.max_invalid_price_share
    return CheckResult(
        name="price_validity",
        passed=passed,
        message=(
            f"{bad} of {len(priced)} prices outside {cfg.price_min_eur}-{cfg.price_max_eur} "
            f"EUR/L ({share:.2%}, max {cfg.max_invalid_price_share:.0%})"
            + ("" if passed else " — feed format probably changed")
        ),
        details={"out_of_range": bad, "priced_rows": len(priced)},
    )


def required_fields(products: list[FuelPrice], cfg: FuelConfig) -> CheckResult:
    def missing(p: FuelPrice) -> bool:
        no_price = p.price is None and p.stock_status != StockStatus.OUT_OF_STOCK
        return p.postcode is None or p.city is None or no_price

    bad = sum(missing(p) for p in products)
    share = bad / len(products) if products else 1.0
    passed = bool(products) and share <= cfg.max_missing_required_share
    return CheckResult(
        name="required_fields",
        passed=passed,
        message=(
            f"{bad} of {len(products)} rows miss postcode/city/price ({share:.2%}, "
            f"max {cfg.max_missing_required_share:.0%})"
        ),
        details={"rows_missing_required": bad},
    )


def row_count(current: int, previous: list[int], cfg: FuelConfig) -> CheckResult:
    return check_row_count(
        current,
        previous,
        min_rows_first_run=cfg.min_rows_first_run,
        max_drop_pct=cfg.max_drop_pct,
        trailing_runs=cfg.trailing_runs,
    )
