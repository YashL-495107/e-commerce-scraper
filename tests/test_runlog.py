"""reports/run_log.csv: one row per run, appended even when the run FAILS or crashes."""

import shutil
from datetime import UTC, datetime

import pytest
from test_crawler import fake_site, fast_settings

from scraper.config import PROJECT_ROOT
from scraper.pipeline import run_pipeline
from scraper.runlog import RUN_LOG_COLUMNS, append_run_log, read_run_log, seed_rows

BOM = b"\xef\xbb\xbf"


def _run(tmp_path, selectors, day, transport, pages=2, dry_run=False):
    return run_pipeline(
        fast_settings(tmp_path),
        selectors,
        pages=pages,
        data_dir=tmp_path / "data",
        reports_dir=tmp_path / "reports",
        transport=transport,
        dry_run=dry_run,
        now=datetime(2026, 12, day, 6, 17, tzinfo=UTC),
    )


def _log(tmp_path):
    return read_run_log(tmp_path / "reports" / "run_log.csv")


def test_pass_run_appends_a_pass_row(tmp_path, selectors):
    _run(tmp_path, selectors, 1, fake_site()[0])
    (row,) = _log(tmp_path)
    assert list(row) == RUN_LOG_COLUMNS
    assert row["run_date"] == "2026-12-01" and row["status"] == "PASS"
    assert row["rows_clean"] == 39 and isinstance(row["duration_seconds"], float)
    assert row["error_message"] == "" and row["failed_checks"] == ""
    assert row["started_at"] == "2026-12-01T06:17:00Z"
    assert row["finished_at"].startswith("2026-12-01T06:17:") and row["finished_at"][-1] == "Z"
    assert row["exported_at_utc"] == ""  # only the Sheets export fills this


def test_failed_run_still_appends_a_fail_row(tmp_path, selectors):
    _run(tmp_path, selectors, 1, fake_site()[0])
    broken, _ = fake_site(detail_fixture="product_detail_broken_layout_edited.html")
    res = _run(tmp_path, selectors, 2, broken)
    assert res.report.status == "FAIL"
    rows = _log(tmp_path)
    assert [(r["run_date"], r["status"]) for r in rows] == [
        ("2026-12-01", "PASS"),
        ("2026-12-02", "FAIL"),
    ]
    fail = rows[1]
    assert "selector_health" in fail["failed_checks"]
    assert fail["error_message"].startswith("selector_health: site layout probably changed")


def test_crash_halfway_still_appends_a_fail_row(tmp_path, selectors, monkeypatch):
    def boom(*args, **kwargs):
        raise RuntimeError("disk full")

    monkeypatch.setattr("scraper.pipeline.clean_records", boom)
    with pytest.raises(RuntimeError):
        _run(tmp_path, selectors, 3, fake_site()[0])
    (row,) = _log(tmp_path)
    assert row["status"] == "FAIL"
    assert row["error_message"] == "crash: RuntimeError: disk full"
    assert row["started_at"] == "2026-12-03T06:17:00Z" and row["finished_at"]
    assert not (tmp_path / "data").exists()  # nothing else was written


def test_dry_run_writes_no_run_log(tmp_path, selectors):
    _run(tmp_path, selectors, 1, fake_site()[0], dry_run=True)
    assert not (tmp_path / "reports").exists()


def test_append_only_and_bom_once(tmp_path, selectors):
    _run(tmp_path, selectors, 1, fake_site()[0])
    path = tmp_path / "reports" / "run_log.csv"
    before = path.read_bytes()
    _run(tmp_path, selectors, 1, fake_site()[0])  # same-day rerun: a NEW row, nothing replaced
    _run(tmp_path, selectors, 2, fake_site()[0])
    after = path.read_bytes()
    assert after.startswith(before)  # past rows untouched, byte for byte
    assert after.startswith(BOM) and after.count(BOM) == 1
    assert [r["run_date"] for r in _log(tmp_path)] == ["2026-12-01", "2026-12-01", "2026-12-02"]


def test_new_log_is_seeded_from_existing_real_reports(tmp_path):
    reports = tmp_path / "reports"
    reports.mkdir()
    for day in ("2026-12-04", "2026-12-05"):  # the real reports the bot committed
        shutil.copy(PROJECT_ROOT / "reports" / f"run_{day}.json", reports)
    shutil.copy(  # a simulated report must never be seeded into the real log
        PROJECT_ROOT / "sample_output/simulated/reports/run_2026-12-04_SIMULATED.json", reports
    )
    row = dict.fromkeys(RUN_LOG_COLUMNS, "")
    row.update(run_date="2026-12-06", status="PASS")
    append_run_log(reports, row)
    rows = read_run_log(reports / "run_log.csv")
    assert [(r["run_date"], r["status"]) for r in rows] == [
        ("2026-12-04", "PASS"),
        ("2026-12-05", "PASS"),
        ("2026-12-06", "PASS"),
    ]
    assert rows[0]["rows_clean"] == 300
    assert rows[0]["started_at"] == "2026-12-04T11:44:11Z"


def test_seed_skips_the_current_runs_own_report(tmp_path):
    for day in ("2026-12-04", "2026-12-05"):  # copies, so new bot runs can't break this test
        shutil.copy(PROJECT_ROOT / "reports" / f"run_{day}.json", tmp_path)
    rows = seed_rows(tmp_path, exclude_run_date="2026-12-05")
    assert [r["run_date"] for r in rows] == ["2026-12-04"]
