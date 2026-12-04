"""One full run: crawl -> clean -> flag anomalies -> report -> write outputs."""

from __future__ import annotations

import asyncio
import logging
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path

import httpx

from scraper.cleaning import clean_records, flag_anomalies
from scraper.config import Settings
from scraper.crawler import crawl
from scraper.http import PoliteClient
from scraper.models import Product
from scraper.parsers import Selectors
from scraper.report import write_report
from scraper.storage import read_previous_prices, write_latest_csv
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
) -> RunResult:
    started = datetime.now(UTC)
    run_date = started.date()  # the UTC date, by design (see README output contract)
    report = QualityReport(run_date=run_date, started_at=started, pages_requested=pages)

    crawled = asyncio.run(_crawl(settings, selectors, pages, transport))
    report.urls_found = crawled.urls_found
    report.urls_skipped_by_robots = crawled.skipped_by_robots
    report.fetch_errors = crawled.fetch_errors

    cleaned = clean_records(
        crawled.raws, run_date, settings.site.currency_map, settings.cleaning.low_stock_threshold
    )
    anomalies = flag_anomalies(
        cleaned.products,
        read_previous_prices(data_dir),
        settings.cleaning.price_change_anomaly_pct,
    )
    fill_report(
        report,
        rows_scraped=len(crawled.raws),
        products=cleaned.products,
        dropped=cleaned.dropped,
        duplicates_removed=cleaned.duplicates_removed,
        anomalies=anomalies,
    )

    report.finished_at = datetime.now(UTC)
    report.duration_seconds = round((report.finished_at - started).total_seconds(), 2)

    if dry_run:
        log.info("Dry run: nothing written.")
        return RunResult(report, cleaned.products)

    if report.passed:
        write_latest_csv(cleaned.products, data_dir)
    else:
        log.error("Run FAILED quality checks: keeping the previous good snapshot untouched.")
    write_report(report, reports_dir)
    return RunResult(report, cleaned.products)
