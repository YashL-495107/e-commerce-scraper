"""Optional delivery: push the latest outputs to a Google Sheet.

Auth uses a Google *service account* (a robot Google account). Credentials come ONLY from
environment variables, never from a committed file:

    GOOGLE_SHEET_ID               the spreadsheet's ID (from its URL)
    GOOGLE_SERVICE_ACCOUNT_JSON   the key file's *content* (used in GitHub Actions secrets), or
    GOOGLE_SERVICE_ACCOUNT_FILE   a path to the key file (handy locally; keep it in secrets/,
                                  which is gitignored)

Tabs written (created if missing):
    latest          = data/latest.csv
    changes_latest  = data/changes_latest.csv
    run_log         = one row per run (PASS and FAIL), upserted by run_date

Safety choices:
- Scope is Sheets only (not Drive): the robot can only touch sheets shared with it.
- Values are written RAW: a product title like "=HYPERLINK(...)" stays text and can never
  run as a formula in your client's sheet ("formula injection").
- New values are written BEFORE the tab is shrunk to fit, so a tab is never left empty
  if the connection drops halfway.
- Formatting (bold header, frozen row 1, auto-fit columns) for ALL tabs is sent as ONE
  batch_update request, so it costs a single extra API call per export.
"""

from __future__ import annotations

import json
import logging
import math
import os
from collections.abc import Mapping
from datetime import UTC, datetime
from pathlib import Path
from typing import Any, Protocol

import pandas as pd

from scraper.config import PROJECT_ROOT
from scraper.history import CHANGES_CSV
from scraper.storage import LATEST_CSV, TEXT_ENCODING, read_snapshot_csv, to_text_formats

log = logging.getLogger(__name__)

SCOPES = ["https://www.googleapis.com/auth/spreadsheets"]
TAB_LATEST = "latest"
TAB_CHANGES = "changes_latest"
TAB_RUN_LOG = "run_log"

RUN_LOG_COLUMNS = [
    "run_date",
    "status",
    "rows_scraped",
    "rows_clean",
    "rows_dropped",
    "duplicates_removed",
    "anomalies_found",
    "PRICE_CHANGE",
    "OUT_OF_STOCK",
    "BACK_IN_STOCK",
    "NEW",
    "REMOVED",
    "failed_checks",
    "duration_seconds",
    "exported_at_utc",
]


class SheetsNotConfigured(RuntimeError):
    pass


class SheetsClient(Protocol):  # what we need from gspread (lets tests use a fake)
    def open_by_key(self, key: str) -> Any: ...


# ---------- configuration ----------


def load_credentials_info(env: Mapping[str, str] | None = None) -> dict[str, Any]:
    env = os.environ if env is None else env
    raw = (env.get("GOOGLE_SERVICE_ACCOUNT_JSON") or "").strip()
    path = (env.get("GOOGLE_SERVICE_ACCOUNT_FILE") or "").strip()
    if raw:
        try:
            info = json.loads(raw)
        except json.JSONDecodeError as exc:
            raise SheetsNotConfigured(
                "GOOGLE_SERVICE_ACCOUNT_JSON is set but is not valid JSON "
                "(paste the whole key file, including the { } braces)"
            ) from exc
    elif path:
        file = Path(path)
        if not file.is_absolute():
            file = PROJECT_ROOT / file
        if not file.exists():
            raise SheetsNotConfigured(f"GOOGLE_SERVICE_ACCOUNT_FILE points to {file}, not found")
        info = json.loads(file.read_text(encoding="utf-8"))
    else:
        raise SheetsNotConfigured(
            "No Google credentials: set GOOGLE_SERVICE_ACCOUNT_JSON (key content) "
            "or GOOGLE_SERVICE_ACCOUNT_FILE (path to the key file)"
        )
    if info.get("type") != "service_account" or "client_email" not in info:
        raise SheetsNotConfigured("The credentials are not a service-account key file")
    return info


def sheet_id_from_env(env: Mapping[str, str] | None = None) -> str:
    env = os.environ if env is None else env
    value = (env.get("GOOGLE_SHEET_ID") or "").strip()
    if not value:
        raise SheetsNotConfigured("GOOGLE_SHEET_ID is not set")
    # Accept a full URL too: https://docs.google.com/spreadsheets/d/<ID>/edit
    if "/d/" in value:
        value = value.split("/d/")[1].split("/")[0]
    return value


def make_client(info: dict[str, Any]) -> SheetsClient:
    import gspread  # optional dependency: pip install -e ".[sheets]"

    return gspread.service_account_from_dict(info, scopes=SCOPES)


# ---------- value conversion ----------


def _cell(value: Any) -> Any:
    """One value -> something the Sheets API accepts as JSON (no NaN, no numpy types)."""
    if value is None or value is pd.NA or value is pd.NaT:
        return ""
    if hasattr(value, "item"):  # numpy scalar -> plain Python
        value = value.item()
    if isinstance(value, float) and math.isnan(value):
        return ""
    if isinstance(value, bool | int | float):
        return value
    return str(value)


def frame_to_values(df: pd.DataFrame) -> list[list[Any]]:
    df = to_text_formats(df)
    return [list(df.columns)] + [[_cell(v) for v in row] for row in df.itertuples(index=False)]


# ---------- writing ----------


def _worksheet(spreadsheet: Any, title: str, rows: int, cols: int) -> Any:
    for ws in spreadsheet.worksheets():
        if ws.title == title:
            return ws
    log.info("Creating tab %r", title)
    return spreadsheet.add_worksheet(title=title, rows=max(rows, 1), cols=max(cols, 1))


def write_tab(spreadsheet: Any, title: str, values: list[list[Any]]) -> Any:
    data_rows = len(values) - 1
    cols = max((len(r) for r in values), default=1)
    if len(values) < 2:
        # Header-only tab (e.g. no changes today). Google refuses to freeze row 1 when it is
        # the only row ("can't freeze all visible rows"), so keep one BLANK row under it.
        # Writing "" (not just keeping the row) also wipes any stale row left from yesterday.
        values = values + [[""] * cols]
    rows = len(values)
    ws = _worksheet(spreadsheet, title, rows, cols)
    # Grow first if needed, write, THEN shrink: the tab is never empty mid-update.
    if ws.row_count < rows or ws.col_count < cols:
        ws.resize(rows=max(ws.row_count, rows), cols=max(ws.col_count, cols))
    ws.update(values, range_name="A1", value_input_option="RAW")
    ws.resize(rows=rows, cols=cols)
    log.info("Sheet tab %r: %d rows", title, data_rows)
    return ws


def format_requests(worksheets: list[Any]) -> list[dict[str, Any]]:
    """Sheets API requests: bold header, freeze row 1, auto-fit column widths."""
    requests: list[dict[str, Any]] = []
    for ws in worksheets:
        requests += [
            {
                "repeatCell": {
                    "range": {"sheetId": ws.id, "startRowIndex": 0, "endRowIndex": 1},
                    "cell": {"userEnteredFormat": {"textFormat": {"bold": True}}},
                    "fields": "userEnteredFormat.textFormat.bold",
                }
            },
            {
                "updateSheetProperties": {
                    "properties": {"sheetId": ws.id, "gridProperties": {"frozenRowCount": 1}},
                    "fields": "gridProperties.frozenRowCount",
                }
            },
            {
                "autoResizeDimensions": {
                    "dimensions": {
                        "sheetId": ws.id,
                        "dimension": "COLUMNS",
                        "startIndex": 0,
                        "endIndex": ws.col_count,
                    }
                }
            },
        ]
    return requests


def format_tabs(spreadsheet: Any, worksheets: list[Any]) -> None:
    """Cosmetic only: by now the data is delivered, so a formatting error is a warning,
    not a failed export (the job stays green and the numbers in the sheet are correct)."""
    try:
        spreadsheet.batch_update({"requests": format_requests(worksheets)})  # one API call
    except Exception as exc:
        log.warning("Sheet formatting skipped (data was written fine): %s", exc)


def run_log_row(report: dict[str, Any], now: datetime | None = None) -> list[Any]:
    changes = report.get("changes_by_type") or {}
    failed = [c["name"] for c in report.get("checks", []) if not c.get("passed")]
    row = {
        "run_date": report["run_date"],
        "status": report["status"],
        "rows_scraped": report.get("rows_scraped", 0),
        "rows_clean": report.get("rows_clean", 0),
        "rows_dropped": report.get("rows_dropped", 0),
        "duplicates_removed": report.get("duplicates_removed", 0),
        "anomalies_found": report.get("anomalies_found", 0),
        **{t: changes.get(t, 0) for t in RUN_LOG_COLUMNS[7:12]},
        "failed_checks": ", ".join(failed),
        "duration_seconds": report.get("duration_seconds") or 0,
        "exported_at_utc": (now or datetime.now(UTC)).strftime("%Y-%m-%dT%H:%M:%SZ"),
    }
    return [row[c] for c in RUN_LOG_COLUMNS]


def upsert_run_log(spreadsheet: Any, row: list[Any]) -> Any:
    """Add this run's row, replacing an earlier row for the same run_date (reruns)."""
    ws = _worksheet(spreadsheet, TAB_RUN_LOG, 1, len(RUN_LOG_COLUMNS))
    existing = ws.get_all_values()
    body = [r for r in existing[1:] if r and r[0] != row[0]]
    body.append(row)
    body.sort(key=lambda r: str(r[0]))
    return write_tab(spreadsheet, TAB_RUN_LOG, [RUN_LOG_COLUMNS] + body)


def export_to_sheets(
    data_dir: Path,
    reports_dir: Path,
    *,
    client: SheetsClient | None = None,
    env: Mapping[str, str] | None = None,
) -> str:
    """Push latest/changes/run_log to the sheet. Returns the spreadsheet URL."""
    sheet_id = sheet_id_from_env(env)
    if client is None:
        info = load_credentials_info(env)
        log.info("Using service account %s", info["client_email"])
        client = make_client(info)

    report = json.loads((reports_dir / "latest.json").read_text(encoding="utf-8"))
    latest = read_snapshot_csv(data_dir / LATEST_CSV)
    changes = pd.read_csv(data_dir / CHANGES_CSV, encoding=TEXT_ENCODING, dtype={"product_id": str})

    spreadsheet = client.open_by_key(sheet_id)
    tabs = [
        write_tab(spreadsheet, TAB_LATEST, frame_to_values(latest)),
        write_tab(spreadsheet, TAB_CHANGES, frame_to_values(changes)),
        upsert_run_log(spreadsheet, run_log_row(report)),
    ]
    format_tabs(spreadsheet, tabs)
    url = f"https://docs.google.com/spreadsheets/d/{sheet_id}"
    log.info("Google Sheet updated: %s", url)
    return url
