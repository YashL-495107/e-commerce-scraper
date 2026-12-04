"""End-to-end pipeline test over the fake site from test_crawler (no network)."""

import json

import pandas as pd
from test_crawler import fake_site, fast_settings

from scraper.models import PRODUCT_COLUMNS
from scraper.pipeline import run_pipeline


def test_dry_run_writes_nothing(tmp_path, selectors):
    transport, _ = fake_site()
    data, reports = tmp_path / "data", tmp_path / "reports"
    res = run_pipeline(
        fast_settings(tmp_path),
        selectors,
        pages=1,
        data_dir=data,
        reports_dir=reports,
        dry_run=True,
        transport=transport,
    )
    assert res.report.rows_scraped == 19  # 20 links, 1 always returns 500
    assert not data.exists() and not reports.exists()


def test_full_run_writes_contract_files(tmp_path, selectors):
    transport, _ = fake_site()
    data, reports = tmp_path / "data", tmp_path / "reports"
    res = run_pipeline(
        fast_settings(tmp_path),
        selectors,
        pages=1,
        data_dir=data,
        reports_dir=reports,
        transport=transport,
    )
    assert res.report.rows_clean == 19 and res.report.duplicates_removed == 0
    assert res.report.status == "PASS"
    df = pd.read_csv(data / "latest.csv")
    assert list(df.columns) == PRODUCT_COLUMNS
    row = df.iloc[0]
    assert len(df) == 19
    assert row["price"] == 51.77 and row["currency"] == "GBP"
    assert row["stock_status"] == "IN_STOCK" and row["stock_qty"] == 22
    assert pd.isna(row["brand"]) and bool(row["is_simulated"]) is False
    assert (reports / "latest.json").exists() and (reports / "latest.md").exists()


def test_two_days_build_history_and_changes_file(tmp_path, selectors):
    from datetime import UTC, datetime

    from scraper.history import load_history

    data, reports = tmp_path / "data", tmp_path / "reports"
    for day in (1, 2):
        transport, _ = fake_site()
        res = run_pipeline(
            fast_settings(tmp_path),
            selectors,
            pages=1,
            data_dir=data,
            reports_dir=reports,
            transport=transport,
            now=datetime(2026, 12, day, 6, 17, tzinfo=UTC),
        )
    assert res.report.prev_run_date.isoformat() == "2026-12-01"
    assert res.report.changes_by_type == {}  # the fake site didn't change
    assert load_history(data)["run_date"].nunique() == 2
    changes = pd.read_csv(data / "changes_latest.csv")
    assert changes.empty and "change_type" in changes.columns  # header written even if empty
    assert (reports / "run_2026-12-01.json").exists() and (reports / "run_2026-12-02.json").exists()


def _run(tmp_path, selectors, transport, day, pages=1):
    from datetime import UTC, datetime

    return run_pipeline(
        fast_settings(tmp_path),
        selectors,
        pages=pages,
        data_dir=tmp_path / "data",
        reports_dir=tmp_path / "reports",
        transport=transport,
        now=datetime(2026, 12, day, 6, 17, tzinfo=UTC),
    )


def test_failed_run_keeps_last_good_data_but_writes_report(tmp_path, selectors):
    from scraper.__main__ import exit_code
    from scraper.history import load_history

    transport, _ = fake_site()
    _run(tmp_path, selectors, transport, day=1, pages=2)  # 39 good rows
    data = tmp_path / "data"
    before = {f.name: f.read_bytes() for f in data.iterdir()}

    # Day 2: the site "redesigns" -> titles/prices/stock vanish -> selector health fails.
    broken, _ = fake_site(detail_fixture="product_detail_broken_layout_edited.html")
    res = _run(tmp_path, selectors, broken, day=2, pages=2)
    assert res.report.status == "FAIL"
    assert exit_code(res.report) == 3  # selector health is the root cause
    # data/ is byte-for-byte unchanged; history still has only day 1
    assert {f.name: f.read_bytes() for f in data.iterdir()} == before
    assert load_history(data)["run_date"].nunique() == 1
    # ...but the failed report IS written, so the failure is visible
    report = json.loads((tmp_path / "reports" / "latest.json").read_text(encoding="utf-8"))
    assert report["status"] == "FAIL" and report["run_date"] == "2026-12-02"


def test_row_drop_fails_with_exit_code_2(tmp_path, selectors):
    from scraper.__main__ import exit_code

    transport, _ = fake_site()
    _run(tmp_path, selectors, transport, day=1, pages=2)  # 39 rows
    transport, _ = fake_site()
    res = _run(tmp_path, selectors, transport, day=2, pages=1)  # 19 rows: -51%
    assert res.report.status == "FAIL"
    assert exit_code(res.report) == 2
    gate = next(c for c in res.report.checks if c.name == "row_count")
    assert "rows dropped" in gate.message
