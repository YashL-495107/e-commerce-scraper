"""Command line entry point.

    python -m scraper run --pages 5 --out out/data
    python -m scraper run --dry-run
    python -m scraper demo-replay --days 5 --seed 42   # SIMULATED changes, clearly labelled
    python -m scraper export-sheets --data out/data --reports out/reports   # optional
    python -m scraper fuel daily          # v2 Source A: French fuel prices (see scraper/fuel)

Exit codes: 0 = success, 1 = unexpected error, 2 = quality gate failed (too few rows),
3 = selector health failed (site layout probably changed), 4 = Google Sheets export failed.
The fuel commands have their own codes, documented in scraper/fuel/cli.py (5 = source stale).
"""

from __future__ import annotations

import argparse
import logging
import sys
from pathlib import Path

from scraper.config import load_settings
from scraper.parsers import load_selectors
from scraper.pipeline import run_pipeline

log = logging.getLogger("scraper")

EXIT_OK, EXIT_ERROR, EXIT_QUALITY_FAILED, EXIT_SELECTORS_BROKEN, EXIT_SHEETS_FAILED = 0, 1, 2, 3, 4


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="python -m scraper", description=__doc__.splitlines()[0])
    sub = p.add_subparsers(dest="command", required=True)

    run = sub.add_parser("run", help="Scrape, clean, validate and write outputs")
    run.add_argument("--pages", type=int, help="listing pages to crawl (default: config.yaml)")
    run.add_argument("--out", type=Path, help="data folder (default: config.yaml -> out/data)")
    run.add_argument(
        "--reports", type=Path, help="reports folder (default: config.yaml -> out/reports)"
    )
    run.add_argument("--config", type=Path, help="path to config.yaml")
    run.add_argument(
        "--dry-run", action="store_true", help="fetch and parse, write nothing, print summary"
    )

    demo = sub.add_parser(
        "demo-replay",
        help="SIMULATED: apply fake price/stock changes to a copy of real data (labelled)",
    )
    demo.add_argument(
        "--source",
        type=Path,
        default=Path("data/latest.csv"),
        help="real snapshot to copy (default: data/latest.csv)",
    )
    demo.add_argument(
        "--out",
        type=Path,
        default=Path("sample_output/simulated"),
        help="where to write (never data/ or reports/)",
    )
    demo.add_argument("--days", type=int, default=5, help="simulated days after day 0")
    demo.add_argument("--seed", type=int, default=42, help="random seed (same seed = same output)")
    demo.add_argument(
        "--fail-day",
        type=int,
        default=3,
        help="simulated day (1..days) with a broken-selector FAIL; 0 = no failing day",
    )
    demo.add_argument("--config", type=Path, help="path to config.yaml")

    sheets = sub.add_parser(
        "export-sheets", help="Push latest/changes/run_log to a Google Sheet (optional)"
    )
    sheets.add_argument("--data", type=Path, help="data folder (default: config.yaml)")
    sheets.add_argument("--reports", type=Path, help="reports folder (default: config.yaml)")
    sheets.add_argument("--config", type=Path, help="path to config.yaml")

    from scraper.fuel.cli import add_parser as add_fuel_parser

    add_fuel_parser(sub)
    return p


def summary(report) -> str:
    return (
        f"\n  status:             {report.status}"
        f"\n  run_date (UTC):     {report.run_date}"
        f"\n  rows scraped:       {report.rows_scraped}"
        f"\n  rows clean:         {report.rows_clean}"
        f"\n  rows dropped:       {report.rows_dropped} {report.dropped_by_reason or ''}"
        f"\n  duplicates removed: {report.duplicates_removed}"
        f"\n  anomalies:          {report.anomalies_found} {report.anomalies_by_flag or ''}"
        f"\n  fetch errors:       {len(report.fetch_errors)}"
        f"\n  skipped by robots:  {len(report.urls_skipped_by_robots)}"
        f"\n  duration:           {report.duration_seconds}s"
    )


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    settings = load_settings(args.config)
    logging.basicConfig(
        level=settings.log_level,
        format="%(asctime)s %(levelname)-7s %(name)s: %(message)s",
        datefmt="%H:%M:%S",
    )
    # httpx logs every request at INFO; only show that when debugging.
    if settings.log_level != "DEBUG":
        logging.getLogger("httpx").setLevel(logging.WARNING)
    if args.command == "demo-replay":
        return demo_replay(args, settings)
    if args.command == "export-sheets":
        return export_sheets(args, settings)
    if args.command == "fuel":
        from scraper.fuel.cli import main as fuel_main

        return fuel_main(args, settings)
    try:
        result = run_pipeline(
            settings,
            load_selectors(),
            pages=args.pages or settings.crawl.pages,
            data_dir=args.out or settings.output.data_dir,
            reports_dir=args.reports or settings.output.reports_dir,
            dry_run=args.dry_run,
        )
    except Exception:
        log.exception("Run crashed")
        return EXIT_ERROR
    log.info("Run summary:%s", summary(result.report))
    return exit_code(result.report)


def demo_replay(args, settings) -> int:
    from scraper.demo_replay import run_replay

    try:
        res = run_replay(
            settings,
            args.source,
            args.out,
            days=args.days,
            seed=args.seed,
            fail_day=args.fail_day or None,
        )
    except Exception:
        log.exception("Demo replay failed")
        return EXIT_ERROR
    counts = res.all_changes["change_type"].value_counts().to_dict()
    log.info("SIMULATED change events over %d days: %s", res.days, counts)
    if res.failed_dates:
        log.info("SIMULATED FAIL day(s): %s", ", ".join(map(str, res.failed_dates)))
    return EXIT_OK


def export_sheets(args, settings) -> int:
    from scraper.sheets import SheetsNotConfigured, export_to_sheets

    try:
        export_to_sheets(
            args.data or settings.output.data_dir, args.reports or settings.output.reports_dir
        )
    except SheetsNotConfigured as exc:
        log.error("Google Sheets export not configured: %s", exc)
        return EXIT_SHEETS_FAILED
    except ModuleNotFoundError:
        log.error('Google Sheets support not installed: pip install -e ".[sheets]"')
        return EXIT_SHEETS_FAILED
    except Exception:
        log.exception("Google Sheets export failed")
        return EXIT_SHEETS_FAILED
    return EXIT_OK


def exit_code(report) -> int:
    failed = [c for c in report.checks if not c.passed]
    for check in failed:
        log.error("FAILED CHECK %s: %s", check.name, check.message)
    if not failed:
        return EXIT_OK
    # A broken selector usually also causes a row drop; report the root cause.
    if any(c.name == "selector_health" for c in failed):
        return EXIT_SELECTORS_BROKEN
    return EXIT_QUALITY_FAILED


if __name__ == "__main__":
    sys.exit(main())
