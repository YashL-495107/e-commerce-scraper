"""Fuel quality report: the books report plus source attribution and fuel-specific metrics.

Files (reports/fuel/): run_<date>.json + .md, latest.json + .md, run_log.csv.
"""

from __future__ import annotations

import logging
import shutil
from collections import Counter
from pathlib import Path
from typing import Any

from pydantic import Field

from scraper.fuel.models import FuelPrice
from scraper.report import to_markdown
from scraper.storage import TEXT_ENCODING
from scraper.validation import QualityReport

log = logging.getLogger(__name__)

MAX_LISTED = 200  # keep the JSON small: counts are complete, example lists are capped
_NULL_RATE_SKIP = {"run_date", "anomaly_flags", "scraped_at", "station_closed"}


class FuelQualityReport(QualityReport):
    source: dict[str, Any] = Field(default_factory=dict)  # attribution + file details
    departments: list[str] = Field(default_factory=list)  # committed departments
    rows_in_scope: int = 0  # rows written to data/fuel (committed departments)
    out_of_stock_rows: int = 0  # all of France
    stale_price_share: float | None = None  # informational, never fails the run
    stale_price_days: int = 7
    lists_truncated: bool = False


def null_rates(products: list[FuelPrice]) -> dict[str, float]:
    fields = [f for f in FuelPrice.model_fields if f not in _NULL_RATE_SKIP]
    if not products:
        return {f: 1.0 for f in fields}
    n = len(products)
    return {f: round(sum(getattr(p, f) is None for p in products) / n, 4) for f in fields}


def fill_report(
    report: FuelQualityReport,
    *,
    rows_scraped: int,
    products: list[FuelPrice],
    dropped: list[dict[str, str]],
    duplicates_removed: int,
    anomalies: list[dict[str, str]],
) -> None:
    report.rows_scraped = rows_scraped
    report.rows_clean = len(products)
    report.rows_dropped = len(dropped)
    report.dropped_by_reason = dict(Counter(d["reason"] for d in dropped))
    report.dropped = dropped[:MAX_LISTED]
    report.duplicates_removed = duplicates_removed
    report.null_rate = null_rates(products)
    report.anomalies_found = len(anomalies)
    report.anomalies_by_flag = dict(Counter(a["flag"] for a in anomalies))
    report.anomalies = anomalies[:MAX_LISTED]
    report.lists_truncated = len(anomalies) > MAX_LISTED or len(dropped) > MAX_LISTED
    report.out_of_stock_rows = sum(p.stock_status == "OUT_OF_STOCK" for p in products)


def attribution_line(source: dict[str, Any]) -> str:
    """Source credit + last-update date, as the Licence Ouverte asks."""
    updated = source.get("last_modified") or "unknown"
    return (
        f"Source: {source.get('name', '')} ({source.get('page', '')}), "
        f"licence: {source.get('licence', '')}. File {source.get('file_name') or 'n/a'}, "
        f"last updated by the publisher: {updated}."
    )


def to_fuel_markdown(r: FuelQualityReport) -> str:
    base = to_markdown(r).replace("# Quality report", "# Fuel quality report", 1)
    extra = [
        "## Fuel specifics",
        "",
        "| Metric | Value |",
        "|---|---|",
        f"| Rows validated (all of France) | {r.rows_clean} |",
        f"| Rows committed (departments {', '.join(r.departments)}) | {r.rows_in_scope} |",
        f"| Out-of-stock rows (all of France) | {r.out_of_stock_rows} |",
        f"| Stale price share (not updated for >{r.stale_price_days} days, info only) | "
        + (f"{r.stale_price_share:.1%}" if r.stale_price_share is not None else "n/a")
        + " |",
        "",
        "Change counts above are for the committed departments (they are the ones with history).",
        "",
        "## Source and licence",
        "",
        attribution_line(r.source),
        "",
    ]
    return base + "\n" + "\n".join(extra)


def write_report(report: FuelQualityReport, reports_dir: Path) -> Path:
    reports_dir.mkdir(parents=True, exist_ok=True)
    stem = f"run_{report.run_date.isoformat()}"
    json_path, md_path = reports_dir / f"{stem}.json", reports_dir / f"{stem}.md"
    json_path.write_text(report.model_dump_json(indent=2), encoding="utf-8")
    md_path.write_text(to_fuel_markdown(report), encoding=TEXT_ENCODING)
    # latest.* = the newest run DATE (a catch-up run for an older day must not replace it).
    newest = max(p.stem.removeprefix("run_") for p in reports_dir.glob("run_*.json"))
    if report.run_date.isoformat() >= newest:
        shutil.copyfile(json_path, reports_dir / "latest.json")
        shutil.copyfile(md_path, reports_dir / "latest.md")
    log.info("Fuel quality report written: %s (%s)", json_path, report.status)
    return json_path
