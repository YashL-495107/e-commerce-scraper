"""Google Sheets export, tested with a fake gspread client (no network, no credentials)."""

import json
import shutil

import pytest
from conftest import FIXTURES

from scraper.history import compute_changes
from scraper.sheets import (
    RUN_LOG_COLUMNS,
    SheetsNotConfigured,
    export_to_sheets,
    frame_to_values,
    load_credentials_info,
    sheet_id_from_env,
)
from scraper.storage import atomic_write_csv, read_snapshot_csv

FAKE_KEY = {"type": "service_account", "client_email": "bot@proj.iam.gserviceaccount.com"}


class FakeWorksheet:
    _next_id = 100

    def __init__(self, title, rows, cols):
        self.title, self.row_count, self.col_count = title, rows, cols
        FakeWorksheet._next_id += 1
        self.id = FakeWorksheet._next_id
        self.values: list[list] = []
        self.calls: list[str] = []

    def update(self, values, range_name=None, value_input_option=None):
        assert range_name == "A1" and value_input_option == "RAW"
        assert len(values) <= self.row_count, "must grow before writing"
        self.values = [list(r) for r in values]
        self.calls.append("update")

    def resize(self, rows=None, cols=None):
        self.row_count, self.col_count = rows, cols
        self.calls.append(f"resize:{rows}")

    def get_all_values(self):
        return [[str(v) for v in r] for r in self.values]


class FakeSpreadsheet:
    def __init__(self):
        self.tabs: dict[str, FakeWorksheet] = {}
        self.batch_calls: list[dict] = []

    def batch_update(self, body):
        self.batch_calls.append(body)

    def worksheets(self):
        return list(self.tabs.values())

    def add_worksheet(self, title, rows, cols):
        self.tabs[title] = FakeWorksheet(title, rows, cols)
        return self.tabs[title]


class FakeClient:
    def __init__(self):
        self.sheet = FakeSpreadsheet()
        self.opened = None

    def open_by_key(self, key):
        self.opened = key
        return self.sheet


@pytest.fixture
def outputs(tmp_path):
    """data/ + reports/ as the pipeline would leave them (day 2 of the fixtures)."""
    data, reports = tmp_path / "data", tmp_path / "reports"
    data.mkdir()
    reports.mkdir()
    day1 = read_snapshot_csv(FIXTURES / "snapshot_day1.csv")
    day2 = read_snapshot_csv(FIXTURES / "snapshot_day2.csv")
    shutil.copy(FIXTURES / "snapshot_day2.csv", data / "latest.csv")
    atomic_write_csv(compute_changes(day1, day2), data / "changes_latest.csv")
    report = {
        "run_date": "2026-12-02",
        "status": "PASS",
        "rows_scraped": 8,
        "rows_clean": 8,
        "rows_dropped": 0,
        "duplicates_removed": 0,
        "anomalies_found": 2,
        "changes_by_type": {"PRICE_CHANGE": 4, "OUT_OF_STOCK": 2},
        "duration_seconds": 3.2,
        "checks": [{"name": "row_count", "passed": True}],
    }
    (reports / "latest.json").write_text(json.dumps(report), encoding="utf-8")
    return data, reports, report


ENV = {"GOOGLE_SHEET_ID": "abc123"}


def test_export_writes_three_tabs(outputs):
    data, reports, _ = outputs
    client = FakeClient()
    url = export_to_sheets(data, reports, client=client, env=ENV)
    assert url.endswith("/abc123") and client.opened == "abc123"
    tabs = client.sheet.tabs
    assert set(tabs) == {"latest", "changes_latest", "run_log"}
    latest = tabs["latest"].values
    assert latest[0][0] == "product_id" and len(latest) == 9  # header + 8 products
    p1 = latest[1]
    assert p1[latest[0].index("price")] == 12.0  # numbers stay numbers
    assert p1[latest[0].index("brand")] == ""  # missing -> empty cell, not "nan"
    assert p1[latest[0].index("run_date")] == "2026-12-02"
    assert len(tabs["changes_latest"].values) == 1 + 9
    log = tabs["run_log"].values
    assert log[0] == RUN_LOG_COLUMNS
    assert log[1][:4] == ["2026-12-02", "PASS", 8, 8]


def test_tab_is_written_before_it_is_shrunk(outputs):
    data, reports, _ = outputs
    client = FakeClient()
    export_to_sheets(data, reports, client=client, env=ENV)
    old = client.sheet.tabs["latest"]
    old.values = [["x"]] * 50  # pretend yesterday had 50 rows
    old.row_count = 50
    old.calls.clear()
    export_to_sheets(data, reports, client=client, env=ENV)
    assert old.calls == ["update", "resize:9"]  # write first, then shrink


def test_run_log_upserts_by_run_date(outputs):
    data, reports, report = outputs
    client = FakeClient()
    export_to_sheets(data, reports, client=client, env=ENV)
    export_to_sheets(data, reports, client=client, env=ENV)  # same-day rerun
    report.update(
        run_date="2026-12-03", status="FAIL", checks=[{"name": "row_count", "passed": False}]
    )
    (reports / "latest.json").write_text(json.dumps(report), encoding="utf-8")
    export_to_sheets(data, reports, client=client, env=ENV)
    log = client.sheet.tabs["run_log"].values
    assert [r[0] for r in log[1:]] == ["2026-12-02", "2026-12-03"]
    assert log[2][1] == "FAIL" and log[2][RUN_LOG_COLUMNS.index("failed_checks")] == "row_count"


def test_formula_like_text_stays_text():
    import pandas as pd

    values = frame_to_values(pd.DataFrame({"title": ['=HYPERLINK("http://evil")'], "n": [1.5]}))
    assert values[1] == ['=HYPERLINK("http://evil")', 1.5]  # sent RAW -> shown as text


def test_credentials_from_json_env():
    info = load_credentials_info({"GOOGLE_SERVICE_ACCOUNT_JSON": json.dumps(FAKE_KEY)})
    assert info["client_email"].endswith("gserviceaccount.com")


def test_credentials_from_file_env(tmp_path):
    key = tmp_path / "key.json"
    key.write_text(json.dumps(FAKE_KEY), encoding="utf-8")
    assert load_credentials_info({"GOOGLE_SERVICE_ACCOUNT_FILE": str(key)}) == FAKE_KEY


@pytest.mark.parametrize(
    "env, message",
    [
        ({}, "No Google credentials"),
        ({"GOOGLE_SERVICE_ACCOUNT_JSON": "{not json"}, "not valid JSON"),
        ({"GOOGLE_SERVICE_ACCOUNT_JSON": '{"type": "user"}'}, "not a service-account key"),
        ({"GOOGLE_SERVICE_ACCOUNT_FILE": "/nope/key.json"}, "not found"),
    ],
)
def test_bad_credentials_give_clear_errors(env, message):
    with pytest.raises(SheetsNotConfigured, match=message):
        load_credentials_info(env)


def test_sheet_id_accepts_full_url():
    url = "https://docs.google.com/spreadsheets/d/1AbC-xyz_123/edit#gid=0"
    assert sheet_id_from_env({"GOOGLE_SHEET_ID": url}) == "1AbC-xyz_123"
    with pytest.raises(SheetsNotConfigured, match="GOOGLE_SHEET_ID"):
        sheet_id_from_env({})


def test_cli_without_config_exits_4(monkeypatch, tmp_path):
    from scraper.__main__ import main

    for var in ("GOOGLE_SHEET_ID", "GOOGLE_SERVICE_ACCOUNT_JSON", "GOOGLE_SERVICE_ACCOUNT_FILE"):
        monkeypatch.setenv(var, "")
    assert main(["export-sheets", "--data", str(tmp_path), "--reports", str(tmp_path)]) == 4


def test_formatting_is_one_batch_call_for_all_tabs(outputs):
    data, reports, _ = outputs
    client = FakeClient()
    export_to_sheets(data, reports, client=client, env=ENV)
    assert len(client.sheet.batch_calls) == 1  # cheap: one API call per export
    reqs = client.sheet.batch_calls[0]["requests"]
    ids = {t.id for t in client.sheet.tabs.values()}
    bold = [r["repeatCell"] for r in reqs if "repeatCell" in r]
    frozen = [r["updateSheetProperties"] for r in reqs if "updateSheetProperties" in r]
    fit = [r["autoResizeDimensions"] for r in reqs if "autoResizeDimensions" in r]
    assert {b["range"]["sheetId"] for b in bold} == ids
    assert all(b["range"]["endRowIndex"] == 1 for b in bold)  # header row only
    assert all(b["cell"]["userEnteredFormat"]["textFormat"]["bold"] for b in bold)
    assert {f["properties"]["sheetId"] for f in frozen} == ids
    assert all(f["properties"]["gridProperties"]["frozenRowCount"] == 1 for f in frozen)
    latest = client.sheet.tabs["latest"]
    fit_latest = next(f for f in fit if f["dimensions"]["sheetId"] == latest.id)
    assert fit_latest["dimensions"]["dimension"] == "COLUMNS"
    assert fit_latest["dimensions"]["endIndex"] == latest.col_count == 17


def test_header_only_tab_keeps_a_blank_row_and_wipes_stale_data(outputs):
    import pandas as pd

    from scraper.history import CHANGE_COLUMNS

    data, reports, _ = outputs
    client = FakeClient()
    export_to_sheets(data, reports, client=client, env=ENV)  # yesterday: 9 change events
    atomic_write_csv(pd.DataFrame(columns=CHANGE_COLUMNS), data / "changes_latest.csv")
    export_to_sheets(data, reports, client=client, env=ENV)  # today: no changes
    tab = client.sheet.tabs["changes_latest"]
    assert tab.row_count == 2  # header + 1 row, so "freeze row 1" is allowed
    assert tab.values[0] == CHANGE_COLUMNS
    assert tab.values[1] == [""] * len(CHANGE_COLUMNS)  # yesterday's row 2 overwritten


def test_formatting_error_does_not_fail_the_export(outputs, caplog):
    data, reports, _ = outputs
    client = FakeClient()

    def boom(body):
        raise RuntimeError("API said no")

    client.sheet.batch_update = boom
    url = export_to_sheets(data, reports, client=client, env=ENV)  # no exception
    assert url.endswith("/abc123")
    assert len(client.sheet.tabs["latest"].values) == 9  # data still delivered
    assert "Sheet formatting skipped" in caplog.text


def test_sheet_run_log_uses_last_csv_row_even_after_a_crash(outputs):
    from scraper.runlog import append_run_log, row_from_report

    data, reports, report = outputs
    crash = row_from_report(
        {"run_date": "2026-12-03", "status": "FAIL"}, error_message="crash: OSError: boom"
    )
    append_run_log(reports, row_from_report(report))  # 2026-12-02 PASS
    append_run_log(reports, crash)  # newer than latest.json (a crash writes no report)
    client = FakeClient()
    export_to_sheets(data, reports, client=client, env=ENV)
    log = client.sheet.tabs["run_log"].values
    assert log[0] == RUN_LOG_COLUMNS  # same schema as reports/run_log.csv
    last = dict(zip(log[0], log[-1], strict=True))
    assert last["run_date"] == "2026-12-03" and last["status"] == "FAIL"
    assert last["error_message"] == "crash: OSError: boom"
    assert last["exported_at_utc"].endswith("Z")
