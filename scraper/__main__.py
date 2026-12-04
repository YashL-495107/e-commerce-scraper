"""Command line entry point.

    python -m scraper run --pages 5 --out out/data
    python -m scraper run --dry-run

Exit codes: 0 = success, 1 = unexpected error, 2 = quality checks failed.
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

EXIT_OK, EXIT_ERROR, EXIT_QUALITY_FAILED = 0, 1, 2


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
    if not result.report.passed:
        for check in result.report.checks:
            if not check.passed:
                log.error("FAILED CHECK %s: %s", check.name, check.message)
        return EXIT_QUALITY_FAILED
    return EXIT_OK


if __name__ == "__main__":
    sys.exit(main())
