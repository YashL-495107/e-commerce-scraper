"""Build the per-run quality report: what came in, what was dropped and why, how complete it is."""

from __future__ import annotations

from collections import Counter
from datetime import date, datetime
from typing import Any

from pydantic import BaseModel, Field

from scraper.models import Product

# Bookkeeping columns that are never null, so they'd only add noise to the null-rate table.
_NULL_RATE_SKIP = {"run_date", "is_simulated", "anomaly_flags", "scraped_at"}


class CheckResult(BaseModel):
    name: str
    passed: bool
    message: str
    details: dict[str, Any] = Field(default_factory=dict)


class QualityReport(BaseModel):
    run_date: date  # UTC date
    started_at: datetime
    finished_at: datetime | None = None
    duration_seconds: float | None = None
    simulated: bool = False
    status: str = "PASS"  # PASS or FAIL
    pages_requested: int = 0
    urls_found: int = 0
    urls_skipped_by_robots: list[str] = Field(default_factory=list)
    fetch_errors: list[dict[str, str]] = Field(default_factory=list)
    rows_scraped: int = 0
    rows_clean: int = 0
    rows_dropped: int = 0
    dropped_by_reason: dict[str, int] = Field(default_factory=dict)
    dropped: list[dict[str, str]] = Field(default_factory=list)
    duplicates_removed: int = 0
    null_rate: dict[str, float] = Field(default_factory=dict)
    anomalies_found: int = 0
    anomalies_by_flag: dict[str, int] = Field(default_factory=dict)
    anomalies: list[dict[str, str]] = Field(default_factory=list)
    prev_run_date: date | None = None  # the run this one was compared against
    changes_by_type: dict[str, int] = Field(default_factory=dict)
    checks: list[CheckResult] = Field(default_factory=list)

    def add_check(self, check: CheckResult) -> None:
        self.checks.append(check)
        if not check.passed:
            self.status = "FAIL"

    @property
    def passed(self) -> bool:
        return self.status == "PASS"


def null_rates(products: list[Product]) -> dict[str, float]:
    """Share of rows (0.0-1.0) where each field is None."""
    fields = [f for f in Product.model_fields if f not in _NULL_RATE_SKIP]
    if not products:
        return {f: 1.0 for f in fields}
    n = len(products)
    return {f: round(sum(getattr(p, f) is None for p in products) / n, 4) for f in fields}


def fill_report(
    report: QualityReport,
    *,
    rows_scraped: int,
    products: list[Product],
    dropped: list[dict[str, str]],
    duplicates_removed: int,
    anomalies: list[dict[str, str]],
) -> QualityReport:
    """Fill the data-quality numbers of a report (in place) and return it."""
    report.rows_scraped = rows_scraped
    report.rows_clean = len(products)
    report.rows_dropped = len(dropped)
    report.dropped = dropped
    report.dropped_by_reason = dict(Counter(d["reason"] for d in dropped))
    report.duplicates_removed = duplicates_removed
    report.null_rate = null_rates(products)
    report.anomalies = anomalies
    report.anomalies_found = len(anomalies)
    report.anomalies_by_flag = dict(Counter(a["flag"] for a in anomalies))
    return report
