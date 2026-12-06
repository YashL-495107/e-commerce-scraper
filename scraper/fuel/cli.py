"""`python -m scraper fuel ...` commands.

    python -m scraper fuel daily                      # every missing recent day (first time: 30)
    python -m scraper fuel run --date 2026-12-05      # one date (re-runs it if it exists)
    python -m scraper fuel run --dry-run              # yesterday, fetch + check, write nothing
    python -m scraper fuel export-sheets              # optional Google Sheets tabs

Exit codes (fuel's own): 0 = PASS, 1 = crash, 2 = quality check failed,
4 = Google Sheets export failed, 5 = source not published / stale for that date.
"""

from __future__ import annotations

import argparse
import logging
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


def exit_code(report) -> int:
    failed = [c for c in report.checks if not c.passed]
    for check in failed:
        log.error("FAILED CHECK %s: %s", check.name, check.message)
    if not failed:
        return EXIT_OK
    from scraper.fuel.pipeline import SOURCE_CHECKS

    if any(c.name in SOURCE_CHECKS for c in failed):
        return EXIT_SOURCE_UNAVAILABLE
    return EXIT_QUALITY_FAILED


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

    data_dir = args.out or settings.fuel.data_dir
    reports_dir = args.reports or settings.fuel.reports_dir
    if args.fuel_command == "export-sheets":
        return _export(data_dir, reports_dir, settings)
    try:
        if args.fuel_command == "run":
            day = args.date or datetime.now(UTC).date() - timedelta(days=1)
            reports = [
                run_fuel(
                    settings, day, data_dir=data_dir, reports_dir=reports_dir, dry_run=args.dry_run
                ).report
            ]
        else:
            reports = [
                r.report
                for r in run_daily(settings, data_dir=data_dir, reports_dir=reports_dir).runs
            ]
    except Exception:
        log.exception("Fuel run crashed")
        return EXIT_ERROR
    codes = []
    for report in reports:
        log.info("Fuel run summary:%s", summary(report))
        codes.append(exit_code(report))
    failed = [c for c in codes if c != EXIT_OK]
    if failed:
        log.error("%d of %d fuel run(s) failed", len(failed), len(codes))
    # The newest date decides first; otherwise report any older failure.
    return codes[-1] if codes and codes[-1] != EXIT_OK else (failed[0] if failed else EXIT_OK)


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
