"""CSV/Markdown outputs must start with a UTF-8 BOM so Excel and PowerShell 5.1 show
non-ASCII text (’ — ✅ £) correctly. JSON must NOT have one (the JSON spec forbids it)."""

import json
from datetime import date

import pandas as pd
from conftest import NOW

from scraper.models import Product
from scraper.report import write_report
from scraper.storage import products_to_frame, read_snapshot_csv, write_latest_csv
from scraper.validation import QualityReport

BOM = b"\xef\xbb\xbf"


def _product():
    return Product(
        product_id="x1",
        url="https://x/1",
        title="Shakespeare’s Sonnets — Café",
        price="12.50",
        currency="GBP",
        scraped_at=NOW,
        run_date=date(2026, 12, 4),
    )


def test_csv_has_bom_and_round_trips(tmp_path):
    path = write_latest_csv(products_to_frame([_product()]), tmp_path)
    assert path.read_bytes().startswith(BOM)
    df = pd.read_csv(path)  # pandas strips the BOM: first column name is clean
    assert df.columns[0] == "product_id"
    assert df.loc[0, "title"] == "Shakespeare’s Sonnets — Café"
    assert read_snapshot_csv(path).loc[0, "price"] == 12.5


def test_markdown_has_bom_json_does_not(tmp_path):
    write_report(QualityReport(run_date=date(2026, 12, 4), started_at=NOW), tmp_path)
    for name in ("latest.md", "run_2026-12-04.md"):
        raw = (tmp_path / name).read_bytes()
        assert raw.startswith(BOM)
        assert "—" in raw.decode("utf-8-sig") and "✅" in raw.decode("utf-8-sig")
    for name in ("latest.json", "run_2026-12-04.json"):
        raw = (tmp_path / name).read_bytes()
        assert not raw.startswith(BOM)
        json.loads(raw)
