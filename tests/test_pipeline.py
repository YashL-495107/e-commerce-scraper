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
