"""reports/run_log.csv: one row per run, appended at the end of EVERY run (PASS, FAIL or crash).

- One schema shared with the Google Sheet `run_log` tab (RUN_LOG_COLUMNS).
- Append only: past rows are never rewritten (we open the file in append mode).
- UTF-8 with BOM (written once, at the start of the file) so Excel shows it correctly.
- If the file doesn't exist yet, it is first seeded from the per-run quality reports already
  in reports/ (run_<date>.json), so the log starts with the real past runs, not empty.
"""

from __future__ import annotations

import csv
import json
import logging
from datetime import datetime
from pathlib import Path
from typing import Any

from scraper.storage import TEXT_ENCODING

log = logging.getLogger(__name__)

RUN_LOG_FILE = "run_log.csv"
CHANGE_TYPES = ["PRICE_CHANGE", "OUT_OF_STOCK", "BACK_IN_STOCK", "NEW", "REMOVED"]
RUN_LOG_COLUMNS = [
    "run_date",
    "status",
    "rows_scraped",
    "rows_clean",
    "rows_dropped",
    "duplicates_removed",
    "anomalies_found",
    *CHANGE_TYPES,
    "failed_checks",
    "duration_seconds",
    "exported_at_utc",  # set by the Google Sheets export; always empty in the CSV
    "started_at",
    "finished_at",
    "error_message",
]
NUMERIC_COLUMNS = {
    "rows_scraped",
    "rows_clean",
    "rows_dropped",
    "duplicates_removed",
    "anomalies_found",
    *CHANGE_TYPES,
    "duration_seconds",
}


def iso_utc(value: datetime | str | None) -> str:
    """2026-12-05T06:17:00Z (seconds precision)."""
    if not value:
        return ""
    if isinstance(value, str):
        value = datetime.fromisoformat(value.replace("Z", "+00:00"))
    return value.strftime("%Y-%m-%dT%H:%M:%SZ")


def error_message_for(report: dict[str, Any]) -> str:
    """Empty on PASS; otherwise the failed checks' messages."""
    if report.get("status") == "PASS":
        return ""
    failed = [c for c in report.get("checks", []) if not c.get("passed")]
    return " | ".join(f"{c['name']}: {c.get('message', '')}" for c in failed)


def row_from_report(
    report: dict[str, Any], *, error_message: str | None = None, exported_at: str = ""
) -> dict[str, Any]:
    """Build a run-log row from a quality report (as a JSON-style dict)."""
    changes = report.get("changes_by_type") or {}
    return {
        "run_date": str(report["run_date"]),
        "status": report.get("status", "FAIL"),
        "rows_scraped": report.get("rows_scraped", 0),
        "rows_clean": report.get("rows_clean", 0),
        "rows_dropped": report.get("rows_dropped", 0),
        "duplicates_removed": report.get("duplicates_removed", 0),
        "anomalies_found": report.get("anomalies_found", 0),
        **{t: changes.get(t, 0) for t in CHANGE_TYPES},
        "failed_checks": ", ".join(
            c["name"] for c in report.get("checks", []) if not c.get("passed")
        ),
        "duration_seconds": report.get("duration_seconds") or 0,
        "exported_at_utc": exported_at,
        "started_at": iso_utc(report.get("started_at")),
        "finished_at": iso_utc(report.get("finished_at")),
        "error_message": error_message if error_message is not None else error_message_for(report),
    }


def seed_rows(reports_dir: Path, exclude_run_date: str) -> list[dict[str, Any]]:
    """Rows for past runs, from the per-run reports already in reports/ (oldest first)."""
    rows = []
    for path in sorted(reports_dir.glob("run_*.json")):
        if "SIMULATED" in path.name:  # never mix simulated runs into the real log
            continue
        report = json.loads(path.read_text(encoding="utf-8"))
        if report.get("simulated") or str(report.get("run_date")) == exclude_run_date:
            continue  # this run's own report is written as the new row instead
        rows.append(row_from_report(report))
    return rows


def append_run_log(
    reports_dir: Path, row: dict[str, Any], *, filename: str = RUN_LOG_FILE, seed: bool = True
) -> Path:
    """Append one row (seeding the file first if it doesn't exist). Never rewrites rows.
    The demo replay passes filename="run_log_SIMULATED.csv" and seed=False."""
    reports_dir.mkdir(parents=True, exist_ok=True)
    path = reports_dir / filename
    is_new = not path.exists() or path.stat().st_size == 0
    rows = (seed_rows(reports_dir, row["run_date"]) if is_new and seed else []) + [row]
    # "a" = append mode: existing bytes are never touched. The BOM goes in only once.
    with path.open("a", encoding=TEXT_ENCODING if is_new else "utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=RUN_LOG_COLUMNS, lineterminator="\n")
        if is_new:
            writer.writeheader()
        writer.writerows(rows)
    if is_new and len(rows) > 1:
        log.info("Run log created and seeded with %d past run(s): %s", len(rows) - 1, path)
    log.info("Run log: appended %s %s to %s", row["run_date"], row["status"], path)
    return path


def read_run_log(path: Path) -> list[dict[str, Any]]:
    """All rows, with numeric columns converted back to numbers."""
    if not path.exists():
        return []
    with path.open(encoding=TEXT_ENCODING, newline="") as f:
        rows = list(csv.DictReader(f))
    for row in rows:
        for col in NUMERIC_COLUMNS & row.keys():
            value = row[col]
            try:
                row[col] = int(value) if value.lstrip("-").isdigit() else float(value)
            except (ValueError, AttributeError):
                pass
    return rows
