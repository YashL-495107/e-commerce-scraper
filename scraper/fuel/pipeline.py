"""One fuel run for one date: fetch -> parse -> clean -> validate -> quality gate -> history ->
changes -> report -> run log. Plus `daily`, which runs every missing recent date in order
(the first time: the last 30 days, so there's a month of real history from day one).
"""

from __future__ import annotations

import logging
import time
from dataclasses import dataclass, field
from datetime import UTC, date, datetime, timedelta
from pathlib import Path

import httpx
import pandas as pd

from scraper.config import Settings
from scraper.fuel import checks
from scraper.fuel.cleaning import clean_rows, flag_anomalies
from scraper.fuel.fetch import SourceBlocked, SourceUnavailable, fetch_daily
from scraper.fuel.parser import parse_daily_xml
from scraper.fuel.report import FuelQualityReport, fill_report, write_report
from scraper.fuel.storage import (
    build_summary,
    fuel_changes,
    history_dates,
    national_counts,
    previous_prices,
    previous_snapshot,
    products_to_frame,
    write_history_index,
    write_outputs,
)
from scraper.runlog import append_run_log, row_from_report

log = logging.getLogger(__name__)

SOURCE_CHECKS = {"source_published", "source_fresh"}
SKIPPED = "SKIPPED"


def mark_skipped(report: FuelQualityReport) -> None:
    """If the ONLY failures are "the source didn't (really) publish this day", the run is
    SKIPPED, not FAIL: nothing is wrong with our pipeline or the data, the file just isn't
    there yet, and the next runs retry that day. Any other failed check keeps it FAIL."""
    failed = {c.name for c in report.checks if not c.passed}
    if failed and failed <= SOURCE_CHECKS:
        report.status = SKIPPED


@dataclass
class FuelRunResult:
    report: FuelQualityReport
    snapshot: pd.DataFrame | None = None
    changes: pd.DataFrame | None = None


@dataclass
class DailyResult:
    runs: list[FuelRunResult] = field(default_factory=list)
    skipped_dates: list[date] = field(default_factory=list)  # already in history
    today: date | None = None


def new_report(settings: Settings, run_date: date, started: datetime) -> FuelQualityReport:
    cfg = settings.fuel
    return FuelQualityReport(
        run_date=run_date,
        started_at=started,
        pages_requested=1,
        departments=cfg.departments,
        stale_price_days=cfg.stale_price_days,
        source={
            "name": cfg.source_name,
            "page": cfg.source_url,
            "licence": cfg.licence,
            "licence_url": cfg.licence_url,
        },
    )


def run_fuel(
    settings: Settings,
    run_date: date,
    *,
    data_dir: Path,
    reports_dir: Path,
    dry_run: bool = False,
    transport: httpx.AsyncBaseTransport | None = None,
    now: datetime | None = None,
) -> FuelRunResult:
    """Run one date. Whatever happens (PASS, FAIL or crash), one row is appended to
    reports/fuel/run_log.csv at the end, like the books pipeline."""
    started = now or datetime.now(UTC)
    t0 = time.monotonic()
    report = new_report(settings, run_date, started)
    crash: BaseException | None = None
    try:
        return _steps(settings, report, t0, data_dir, reports_dir, dry_run, transport)
    except BaseException as exc:
        crash = exc
        report.status = "FAIL"
        raise
    finally:
        if report.finished_at is None:
            report.duration_seconds = round(time.monotonic() - t0, 2)
            report.finished_at = started + timedelta(seconds=report.duration_seconds)
        if not dry_run:
            error = f"crash: {type(crash).__name__}: {crash}" if crash is not None else None
            try:
                row = row_from_report(report.model_dump(mode="json"), error_message=error)
                append_run_log(reports_dir, row)
            except Exception:
                log.exception("Could not append to the fuel run log")
            try:
                write_history_index(data_dir)  # rewritten every run, whatever the outcome
            except Exception:
                log.exception("Could not rewrite the fuel history index")


def _finish(report: FuelQualityReport, t0: float) -> None:
    report.duration_seconds = round(time.monotonic() - t0, 2)
    report.finished_at = report.started_at + timedelta(seconds=report.duration_seconds)


def _steps(
    settings: Settings,
    report: FuelQualityReport,
    t0: float,
    data_dir: Path,
    reports_dir: Path,
    dry_run: bool,
    transport: httpx.AsyncBaseTransport | None,
) -> FuelRunResult:
    cfg = settings.fuel
    run_date = report.run_date
    try:
        daily = fetch_daily(settings, run_date, transport)
    except SourceUnavailable as exc:
        log.error("Source not available: %s", exc)
        url = cfg.daily_url.format(date=f"{run_date:%Y%m%d}")
        report.fetch_errors = [{"url": url, "error": str(exc)}]
        if isinstance(exc, SourceBlocked):  # a rule, not a late file: real FAIL
            report.add_check(checks.robots_allowed(False, str(exc)))
        else:
            report.add_check(checks.source_published(False, str(exc)))
        mark_skipped(report)
        _finish(report, t0)
        if not dry_run:
            write_report(report, reports_dir)
        return FuelRunResult(report)

    report.source |= {
        "file_url": daily.url,
        "file_name": daily.xml_name,
        "last_modified": daily.last_modified,
        "zip_bytes": daily.zip_bytes,
    }
    report.urls_found = 1
    report.add_check(checks.source_published(True, f"{daily.xml_name} downloaded"))

    feed = parse_daily_xml(daily.xml_bytes)
    cleaned = clean_rows(feed.rows, run_date, daily.fetched_at)
    products = cleaned.products

    prev = previous_snapshot(data_dir, run_date)
    anomalies = flag_anomalies(products, previous_prices(prev), cfg)
    fill_report(
        report,
        rows_scraped=len(feed.rows),
        products=products,
        dropped=cleaned.dropped,
        duplicates_removed=cleaned.duplicates_removed,
        anomalies=anomalies,
    )
    report.stale_price_share = checks.stale_price_share(products, run_date, cfg.stale_price_days)

    national = products_to_frame(products)  # after flag_anomalies filled the flags
    snapshot = national[national["department_code"].isin(cfg.departments)].reset_index(drop=True)
    changes = fuel_changes(prev, snapshot)
    report.rows_in_scope = len(snapshot)
    report.prev_run_date = prev["run_date"].iloc[0].date() if not prev.empty else None
    report.changes_by_type = changes["change_type"].value_counts().to_dict()

    report.add_check(checks.source_fresh(products, run_date, cfg))
    report.add_check(checks.price_validity(products, cfg))
    report.add_check(checks.required_fields(products, cfg))
    report.add_check(checks.row_count(report.rows_clean, national_counts(data_dir, run_date), cfg))
    mark_skipped(report)
    _finish(report, t0)

    if dry_run:
        log.info("Dry run: nothing written.")
        return FuelRunResult(report, snapshot, changes)
    if report.passed:
        write_outputs(data_dir, run_date, snapshot, changes, build_summary(national))
    else:
        log.error("Fuel run %s: data/fuel left unchanged, report written.", report.status)
    write_report(report, reports_dir)
    return FuelRunResult(report, snapshot, changes)


def dates_to_run(settings: Settings, data_dir: Path, today: date) -> tuple[list[date], list[date]]:
    """(dates to run, dates skipped because they're already in history), oldest first.

    The newest available file is yesterday's. First ever run (no history): the last
    `initial_backfill_days` days. Afterwards: any missing day among the last `catch_up_days`,
    so a day that failed (e.g. published late) is retried automatically the next morning."""
    have = set(history_dates(data_dir))
    window = settings.fuel.catch_up_days if have else settings.fuel.initial_backfill_days
    wanted = [today - timedelta(days=k) for k in range(window, 0, -1)]
    return [d for d in wanted if d not in have], [d for d in wanted if d in have]


def run_daily(
    settings: Settings,
    *,
    data_dir: Path,
    reports_dir: Path,
    today: date | None = None,
    transport: httpx.AsyncBaseTransport | None = None,
) -> DailyResult:
    today = today or datetime.now(UTC).date()
    todo, skipped = dates_to_run(settings, data_dir, today)
    if skipped:
        log.info("Already in history, skipped: %s", ", ".join(map(str, skipped)))
    log.info("Fuel dates to run: %s", ", ".join(map(str, todo)) or "none (up to date)")
    result = DailyResult(skipped_dates=skipped, today=today)
    for day in todo:
        result.runs.append(
            run_fuel(settings, day, data_dir=data_dir, reports_dir=reports_dir, transport=transport)
        )
    if not todo:
        # Nothing to fetch today: still rewrite the manifest so every run leaves it fresh.
        write_history_index(data_dir)
    return result


def data_age_days(data_dir: Path, today: date) -> int | None:
    """Days between today and the newest day we hold good data for (None = no data at all).
    Normal: 1 (yesterday's file). One unpublished day: 2. Two in a row: 3."""
    have = history_dates(data_dir)
    return (today - have[-1]).days if have else None
