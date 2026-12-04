"""Read/write output files.

Writes are atomic: we write to a temporary file and then rename it over the target. If the
process dies halfway, the old file is still intact, so the dashboard never reads half a CSV.
"""

from __future__ import annotations

import logging
import os
from decimal import Decimal
from pathlib import Path

import pandas as pd

from scraper.models import PRODUCT_COLUMNS, Product

log = logging.getLogger(__name__)

LATEST_CSV = "latest.csv"

# CSV and Markdown are written as UTF-8 *with* a BOM ("utf-8-sig"). Excel and Windows
# PowerShell 5.1 read BOM-less UTF-8 as ANSI, turning "Shakespeare’s" into "Shakespeareâ€™s".
# pandas, Python's csv module and Streamlit all read the BOM transparently. JSON and Parquet
# stay plain UTF-8 / binary (the JSON spec forbids a BOM).
TEXT_ENCODING = "utf-8-sig"


def products_to_frame(products: list[Product]) -> pd.DataFrame:
    rows = [p.model_dump(mode="json") for p in products]
    df = pd.DataFrame(rows, columns=PRODUCT_COLUMNS)
    # Prices as floats in files: CSV/Parquet readers (and Streamlit) handle them natively.
    for col in ("price", "original_price", "discount_pct"):
        df[col] = pd.to_numeric(df[col], errors="coerce")
    for col in ("stock_qty", "rating", "review_count"):
        df[col] = df[col].astype("Int64")  # integer column that allows missing values
    return df


def atomic_write_csv(df: pd.DataFrame, path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    df.to_csv(tmp, index=False, encoding=TEXT_ENCODING, lineterminator="\n")
    os.replace(tmp, path)  # atomic on Windows and Linux


def write_latest_csv(products: list[Product], data_dir: Path) -> Path:
    path = data_dir / LATEST_CSV
    atomic_write_csv(products_to_frame(products), path)
    log.info("Wrote %d rows to %s", len(products), path)
    return path


def read_previous_prices(data_dir: Path) -> dict[str, Decimal]:
    """product_id -> price from the previous snapshot (empty if there is none yet)."""
    path = data_dir / LATEST_CSV
    if not path.exists():
        return {}
    df = pd.read_csv(
        path, dtype={"product_id": str}, usecols=["product_id", "price"], encoding=TEXT_ENCODING
    )
    df = df.dropna(subset=["price"])
    return {
        pid: Decimal(str(price)) for pid, price in zip(df["product_id"], df["price"], strict=True)
    }
