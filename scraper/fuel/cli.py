"""`python -m scraper fuel ...` commands.

    python -m scraper fuel daily                      # every missing recent day (first time: 30)
    python -m scraper fuel run --date 2026-12-05      # one date (re-runs it if it exists)
    python -m scraper fuel run --dry-run              # yesterday, fetch + check, write nothing
    python -m scraper fuel export-sheets              # optional Google Sheets tabs

Exit codes (fuel's own): 0 = OK, 1 = crash, 2 = quality check failed,
4 = Google Sheets export failed, 5 = our newest data is too old (see below).

A day the source hasn't published (or published stale) is SKIPPED, not failed: it gets a
warning (a yellow annotation in GitHub Actions), a SKIPPED row in run_log.csv, and the job
stays green, because the next daily runs retry it automatically. The job only goes red (exit 5)
when the newest day we hold is more than `max_data_age_days` (default 2) days old, i.e. two
days in a row are missing. A dry run returns 5 directly if that day's file isn't published.
"""

from __future__ import annotations

import argparse
import logging
import os
import sys
from datetime import UTC, date, datetime, timedelta
from pathlib import Path

from scraper.config import Settings

log = logging.getLogger("scraper.fuel")

EXIT_OK, EXIT_ERROR, EXIT_QUALITY_FAILED, EXIT_SHEETS_FAILED, EXIT_SOURCE_UNAVAILABLE = (
    0,
    1,
    2,
    4,
    5,
)


def add_parser(sub: argparse._SubParsersAction) -> None:
    fuel = sub.add_parser("fuel", help="v2 Source A: French fuel prices (official open data)")
    fsub = fuel.add_subparsers(dest="fuel_command", required=True)

    def common(p: argparse.ArgumentParser) -> None:
        p.add_argument("--out", type=Path, help="data folder (default: config.yaml fuel)")
        p.add_argument("--reports", type=Path, help="reports folder (default: config.yaml fuel)")
        p.add_argument("--config", type=Path, help="path to config.yaml")

    run = fsub.add_parser("run", help="run one date (default: yesterday, UTC)")
    run.add_argument("--date", type=date.fromisoformat, help="YYYY-MM-DD")
    run.add_argument("--dry-run", action="store_true", help="fetch + check, write nothing")
    common(run)

    daily = fsub.add_parser("daily", help="run every missing recent date, oldest first")
    common(daily)

    sheets = fsub.add_parser("export-sheets", help="push fuel tabs to the Google Sheet")
    common(sheets)


def annotate(level: str, title: str, message: str) -> None:
    """A GitHub Actions annotation (shown on the run page). Workflow commands must go to
    stdout, so this is the one place we write there directly instead of using logging."""
    if os.getenv("GITHUB_ACTIONS") == "true":
        sys.stdout.write(f"::{level} title={title}::{message}\n")
        sys.stdout.flush()


def exit_code(report) -> int:
    """One run on its own: PASS -> 0, SKIPPED (source not published) -> 5, FAIL -> 2."""
    from scraper.fuel.pipeline import SKIPPED

    if report.status == "PASS":
        return EXIT_OK
    return EXIT_SOURCE_UNAVAILABLE if report.status == SKIPPED else EXIT_QUALITY_FAILED


def outcome(reports: list, data_dir: Path, today: date, max_age_days: int) -> int:
    """Exit code for a whole command: red for real failures, green with a warning for a
    skipped day, red again if the data is getting too old."""
    from scraper.fuel.pipeline import SKIPPED, data_age_days

    quality_failed = False
    for r in reports:
        failed = [c for c in r.checks if not c.passed]
        reason = "; ".join(f"{c.name}: {c.message}" for c in failed)
        if r.status == SKIPPED:
            log.warning(
                "SKIPPED %s: %s (retried automatically on the next runs)", r.run_date, reason
            )
            annotate(
                "warning", "Fuel day skipped", f"{r.run_date}: {reason}. Retried on the next runs."
            )
        elif r.status != "PASS":
            quality_failed = True
            log.error("FAILED %s: %s", r.run_date, reason)
            annotate("error", "Fuel quality check failed", f"{r.run_date}: {reason}")
    if quality_failed:
        return EXIT_QUALITY_FAILED
    age = data_age_days(data_dir, today)
    if age is None or age > max_age_days:
        newest = "no data yet" if age is None else f"newest day is {age} days old"
        msg = f"Fuel data is stale: {newest} (allowed: {max_age_days})"
        log.error(msg)
        annotate("error", "Fuel data stale", msg)
        return EXIT_SOURCE_UNAVAILABLE
    return EXIT_OK


def summary(r) -> str:
    return (
        f"\n  status:               {r.status}"
        f"\n  run_date:             {r.run_date}"
        f"\n  rows (all France):    {r.rows_clean} clean of {r.rows_scraped}"
        f"\n  rows committed:       {r.rows_in_scope} (departments {', '.join(r.departments)})"
        f"\n  out of stock:         {r.out_of_stock_rows}"
        f"\n  anomalies:            {r.anomalies_found} {r.anomalies_by_flag or ''}"
        f"\n  changes vs {r.prev_run_date}: {r.changes_by_type or 'none'}"
        f"\n  stale price share:    {r.stale_price_share}"
        f"\n  duration:             {r.duration_seconds}s"
    )


def main(args: argparse.Namespace, settings: Settings) -> int:
    from scraper.fuel.pipeline import run_daily, run_fuel
    from scraper.fuel.storage import write_history_index

    data_dir = args.out or settings.fuel.data_dir
    reports_dir = args.reports or settings.fuel.reports_dir
    if args.fuel_command == "export-sheets":
        return _export(data_dir, reports_dir, settings)
    try:
        today = datetime.now(UTC).date()
        if args.fuel_command == "run":
            day = args.date or datetime.now(UTC).date() - timedelta(days=1)
            reports = [
                run_fuel(
                    settings, day, data_dir=data_dir, reports_dir=reports_dir, dry_run=args.dry_run
                ).report
            ]
        else:
            daily = run_daily(settings, data_dir=data_dir, reports_dir=reports_dir)
            reports = [r.report for r in daily.runs]
            today = daily.today
        if not (args.fuel_command == "run" and args.dry_run):
            write_history_index(data_dir)  # every run; unchanged files -> identical bytes
    except Exception:
        log.exception("Fuel run crashed")
        return EXIT_ERROR
    for report in reports:
        log.info("Fuel run summary:%s", summary(report))
    if args.fuel_command == "run" and args.dry_run:
        return exit_code(reports[0])  # nothing written, so the data age doesn't apply
    return outcome(reports, data_dir, today, settings.fuel.max_data_age_days)


def _export(data_dir: Path, reports_dir: Path, settings: Settings) -> int:
    from scraper.fuel.sheets import export_fuel_to_sheets
    from scraper.sheets import SheetsNotConfigured

    try:
        export_fuel_to_sheets(data_dir, reports_dir, settings)
    except SheetsNotConfigured as exc:
        log.error("Google Sheets export not configured: %s", exc)
        return EXIT_SHEETS_FAILED
    except ModuleNotFoundError:
        log.error('Google Sheets support not installed: pip install -e ".[sheets]"')
        return EXIT_SHEETS_FAILED
    except Exception:
        log.exception("Fuel Google Sheets export failed")
        return EXIT_SHEETS_FAILED
    return EXIT_OK
