"""One full run: crawl -> clean -> flag anomalies -> report -> write outputs."""

from __future__ import annotations

import asyncio
import logging
import time
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from pathlib import Path

import httpx

from scraper.cleaning import clean_records, flag_anomalies
from scraper.config import Settings
from scraper.crawler import crawl
from scraper.history import (
    append_run,
    compute_changes,
    load_history,
    previous_prices,
    previous_run,
    run_counts,
    write_changes,
    write_history,
)
from scraper.http import PoliteClient
from scraper.models import Product
from scraper.parsers import Selectors
from scraper.quality_gate import check_row_count
from scraper.report import write_report
from scraper.selector_health import check_selectors
from scraper.storage import products_to_frame, write_latest_csv
from scraper.validation import QualityReport, fill_report

log = logging.getLogger(__name__)


@dataclass
class RunResult:
    report: QualityReport
    products: list[Product]


async def _crawl(settings: Settings, selectors: Selectors, pages: int, transport):
    async with PoliteClient(settings, transport=transport) as client:
        return await crawl(settings, selectors, pages, client)


def run_pipeline(
    settings: Settings,
    selectors: Selectors,
    *,
    pages: int,
    data_dir: Path,
    reports_dir: Path,
    dry_run: bool = False,
    transport: httpx.AsyncBaseTransport | None = None,
    now: datetime | None = None,
) -> RunResult:
    # `now` can be injected by tests to simulate runs on different days.
    started = now or datetime.now(UTC)
    t0 = time.monotonic()  # for duration; unaffected by clock changes or an injected `now`
    run_date = started.date()  # the UTC date, by design (see README output contract)
    report = QualityReport(run_date=run_date, started_at=started, pages_requested=pages)

    crawled = asyncio.run(_crawl(settings, selectors, pages, transport))
    report.urls_found = crawled.urls_found
    report.urls_skipped_by_robots = crawled.skipped_by_robots
    report.fetch_errors = crawled.fetch_errors

    cleaned = clean_records(
        crawled.raws, run_date, settings.site.currency_map, settings.cleaning.low_stock_threshold
    )
    # Compare with the last *successful* run (history only ever holds successful runs).
    history = load_history(data_dir)
    prev = previous_run(history, run_date)
    anomalies = flag_anomalies(
        cleaned.products, previous_prices(prev), settings.cleaning.price_change_anomaly_pct
    )
    fill_report(
        report,
        rows_scraped=len(crawled.raws),
        products=cleaned.products,
        dropped=cleaned.dropped,
        duplicates_removed=cleaned.duplicates_removed,
        anomalies=anomalies,
    )

    snapshot = products_to_frame(cleaned.products)  # after flag_anomalies filled the flags
    changes = compute_changes(prev, snapshot)
    report.prev_run_date = prev["run_date"].iloc[0].date() if not prev.empty else None
    report.changes_by_type = changes["change_type"].value_counts().to_dict()

    # Quality checks: any failure flips report.status to FAIL.
    report.add_check(
        check_selectors(
            crawled.raws,
            selectors,
            pages_fetched=crawled.pages_fetched,
            urls_found=crawled.urls_found,
            max_empty_ratio=settings.quality.selector_empty_ratio,
        )
    )
    q = settings.quality
    report.add_check(
        check_row_count(
            report.rows_clean,
            run_counts(history, run_date),
            min_rows_first_run=q.min_rows_first_run,
            max_drop_pct=q.max_drop_pct,
            trailing_runs=q.trailing_runs,
        )
    )

    report.duration_seconds = round(time.monotonic() - t0, 2)
    report.finished_at = started + timedelta(seconds=report.duration_seconds)

    if dry_run:
        log.info("Dry run: nothing written.")
        return RunResult(report, cleaned.products)

    if report.passed:
        write_latest_csv(snapshot, data_dir)
        write_history(append_run(history, snapshot), data_dir)
        write_changes(changes, data_dir)
    else:
        # Bad data never replaces good data: latest.csv, history and changes stay untouched.
        log.error("Run FAILED quality checks: data/ left unchanged, only the report is written.")
    write_report(report, reports_dir)
    return RunResult(report, cleaned.products)
