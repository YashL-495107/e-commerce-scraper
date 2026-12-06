"""Write the quality report as JSON (machine-readable) and Markdown (human-readable)."""

from __future__ import annotations

import logging
import shutil
from pathlib import Path

from scraper.storage import TEXT_ENCODING
from scraper.validation import QualityReport

log = logging.getLogger(__name__)


def to_markdown(r: QualityReport) -> str:
    icon = {"PASS": "✅ PASS", "SKIPPED": "⚠️ SKIPPED"}.get(r.status, "❌ FAIL")
    lines = []
    if r.simulated:
        lines += ["> **SIMULATED DATA** — demo replay, not real site data.", ""]
    lines += [
        f"# Quality report — {r.run_date.isoformat()} (UTC) — {icon}",
        "",
        "| Metric | Value |",
        "|---|---|",
        f"| Rows scraped | {r.rows_scraped} |",
        f"| Rows clean | {r.rows_clean} |",
        f"| Rows dropped | {r.rows_dropped} |",
        f"| Duplicates removed | {r.duplicates_removed} |",
        f"| Anomalies found | {r.anomalies_found} |",
        f"| Fetch errors | {len(r.fetch_errors)} |",
        f"| URLs skipped by robots.txt | {len(r.urls_skipped_by_robots)} |",
        f"| Duration | {r.duration_seconds or 0:.1f}s |",
        "",
    ]
    lines += ["## Changes since previous run", ""]
    if r.prev_run_date is None:
        lines.append("First run: nothing to compare against yet.")
    elif r.changes_by_type:
        lines.append(f"Compared with {r.prev_run_date.isoformat()}:")
        lines.append("")
        lines += [f"- `{k}`: {v}" for k, v in r.changes_by_type.items()]
    else:
        lines.append(f"No changes since {r.prev_run_date.isoformat()}.")
    lines.append("")
    if r.checks:
        lines += ["## Checks", "", "| Check | Result | Message |", "|---|---|---|"]
        lines += [f"| {c.name} | {'✅' if c.passed else '❌'} | {c.message} |" for c in r.checks]
        lines.append("")
    if r.dropped_by_reason:
        lines += ["## Dropped rows by reason", ""]
        lines += [f"- `{k}`: {v}" for k, v in r.dropped_by_reason.items()]
        lines.append("")
    if r.anomalies_by_flag:
        lines += ["## Anomalies by flag", ""]
        lines += [f"- `{k}`: {v}" for k, v in r.anomalies_by_flag.items()]
        lines.append("")
    nonzero = {k: v for k, v in r.null_rate.items() if v > 0}
    lines += ["## Null rate per field (fields not listed are 100% filled)", ""]
    if nonzero:
        lines += ["| Field | Null rate |", "|---|---|"]
        lines += [f"| {k} | {v:.0%} |" for k, v in nonzero.items()]
    else:
        lines.append("All fields filled.")
    return "\n".join(lines) + "\n"


def write_report(report: QualityReport, reports_dir: Path) -> Path:
    """Write run_<date>.json/.md and refresh latest.json/.md. Returns the JSON path."""
    reports_dir.mkdir(parents=True, exist_ok=True)
    suffix = "_SIMULATED" if report.simulated else ""
    stem = f"run_{report.run_date.isoformat()}{suffix}"
    json_path = reports_dir / f"{stem}.json"
    md_path = reports_dir / f"{stem}.md"
    json_path.write_text(report.model_dump_json(indent=2), encoding="utf-8")
    md_path.write_text(to_markdown(report), encoding=TEXT_ENCODING)  # BOM for Windows
    shutil.copyfile(json_path, reports_dir / f"latest{suffix}.json")
    shutil.copyfile(md_path, reports_dir / f"latest{suffix}.md")
    log.info("Quality report written: %s (%s)", json_path, report.status)
    return json_path
