"""Optional: push the fuel outputs to the same Google Sheet as books (same secrets).

Tabs (created if missing; the books tabs are never touched):
    fuel_latest   = data/fuel/latest.csv
    fuel_changes  = data/fuel/changes_latest.csv
    fuel_source   = attribution required by the Licence Ouverte (source, licence, the
                    publisher's last-update date of the file) + this run's status
"""

from __future__ import annotations

import json
import logging
from collections.abc import Mapping
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import pandas as pd

from scraper.config import Settings
from scraper.fuel.report import attribution_line
from scraper.fuel.storage import CHANGES_CSV, LATEST_CSV, read_latest_csv
from scraper.sheets import (
    SheetsClient,
    format_tabs,
    frame_to_values,
    load_credentials_info,
    make_client,
    sheet_id_from_env,
    write_tab,
)
from scraper.storage import TEXT_ENCODING

log = logging.getLogger(__name__)

TAB_LATEST = "fuel_latest"
TAB_CHANGES = "fuel_changes"
TAB_SOURCE = "fuel_source"


def source_values(report: dict[str, Any], settings: Settings, now: datetime) -> list[list[Any]]:
    src = report.get("source") or {}
    cfg = settings.fuel
    return [
        ["field", "value"],
        ["attribution", attribution_line(src)],
        ["source", src.get("name") or cfg.source_name],
        ["source_page", src.get("page") or cfg.source_url],
        ["licence", src.get("licence") or cfg.licence],
        ["licence_url", src.get("licence_url") or cfg.licence_url],
        ["file", src.get("file_name") or ""],
        ["file_last_updated_by_publisher", src.get("last_modified") or ""],
        ["run_date", str(report.get("run_date", ""))],
        ["run_status", report.get("status", "")],
        ["departments_in_tabs", ", ".join(report.get("departments") or cfg.departments)],
        ["note", "title is a label derived from published fields, not a station name"],
        ["exported_at_utc", now.strftime("%Y-%m-%dT%H:%M:%SZ")],
    ]


def export_fuel_to_sheets(
    data_dir: Path,
    reports_dir: Path,
    settings: Settings,
    *,
    client: SheetsClient | None = None,
    env: Mapping[str, str] | None = None,
    now: datetime | None = None,
) -> str:
    sheet_id = sheet_id_from_env(env)
    if client is None:
        client = make_client(load_credentials_info(env))
    report = json.loads((reports_dir / "latest.json").read_text(encoding="utf-8"))
    latest = read_latest_csv(data_dir / LATEST_CSV)
    changes = pd.read_csv(data_dir / CHANGES_CSV, encoding=TEXT_ENCODING, dtype={"product_id": str})

    spreadsheet = client.open_by_key(sheet_id)
    tabs = [
        write_tab(spreadsheet, TAB_LATEST, frame_to_values(latest)),
        write_tab(spreadsheet, TAB_CHANGES, frame_to_values(changes)),
        write_tab(
            spreadsheet, TAB_SOURCE, source_values(report, settings, now or datetime.now(UTC))
        ),
    ]
    format_tabs(spreadsheet, tabs)
    url = f"https://docs.google.com/spreadsheets/d/{sheet_id}"
    log.info("Google Sheet fuel tabs updated: %s", url)
    return url
