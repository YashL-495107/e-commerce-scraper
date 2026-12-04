"""End-to-end pipeline test over the fake site from test_crawler (no network)."""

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
    # Every fake detail page is the same book, so dedupe collapses 19 rows to 1.
    assert res.report.rows_clean == 1 and res.report.duplicates_removed == 18
    df = pd.read_csv(data / "latest.csv")
    assert list(df.columns) == PRODUCT_COLUMNS
    row = df.iloc[0]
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
