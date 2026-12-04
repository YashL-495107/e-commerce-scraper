"""Read/write output files.

Writes are atomic: we write to a temporary file and then rename it over the target. If the
process dies halfway, the old file is still intact, so the dashboard never reads half a file.
"""

from __future__ import annotations

import logging
import os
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

_FLOAT_COLS = ("price", "original_price", "discount_pct")
_INT_COLS = ("stock_qty", "rating", "review_count")


def normalize_frame(df: pd.DataFrame) -> pd.DataFrame:
    """Give a products frame the same column order and dtypes wherever it came from
    (fresh scrape, CSV, Parquet). Comparisons between runs rely on this."""
    df = df.reindex(columns=PRODUCT_COLUMNS).copy()
    df["product_id"] = df["product_id"].astype("string")
    for col in ("url", "title", "brand", "category", "currency", "stock_status"):
        df[col] = df[col].astype("string")
    for col in _FLOAT_COLS:
        df[col] = pd.to_numeric(df[col], errors="coerce").astype("float64")
    for col in _INT_COLS:
        df[col] = pd.to_numeric(df[col], errors="coerce").astype("Int64")  # int allowing NA
    df["scraped_at"] = pd.to_datetime(df["scraped_at"], utc=True, format="ISO8601")
    # run_date: a calendar date (UTC). Stored as a midnight timestamp so tools can plot it.
    df["run_date"] = pd.to_datetime(df["run_date"]).dt.normalize()
    df["is_simulated"] = (
        df["is_simulated"].astype("string").str.lower().isin(["true", "1"]).astype(bool)
    )
    df["anomaly_flags"] = df["anomaly_flags"].fillna("").astype("string")
    return df


def products_to_frame(products: list[Product]) -> pd.DataFrame:
    return normalize_frame(
        pd.DataFrame([p.model_dump(mode="json") for p in products], columns=PRODUCT_COLUMNS)
    )


def to_text_formats(df: pd.DataFrame) -> pd.DataFrame:
    """Readable, stable text formats: 2026-12-04 and 2026-12-04T06:17:00.123456Z."""
    out = df.copy()
    if "run_date" in out and pd.api.types.is_datetime64_any_dtype(out["run_date"]):
        out["run_date"] = out["run_date"].dt.strftime("%Y-%m-%d")
    for col in ("prev_run_date",):
        if col in out and pd.api.types.is_datetime64_any_dtype(out[col]):
            out[col] = out[col].dt.strftime("%Y-%m-%d")
    if "scraped_at" in out and pd.api.types.is_datetime64_any_dtype(out["scraped_at"]):
        out["scraped_at"] = out["scraped_at"].dt.strftime("%Y-%m-%dT%H:%M:%S.%fZ")
    return out


def atomic_write_csv(df: pd.DataFrame, path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    to_text_formats(df).to_csv(tmp, index=False, encoding=TEXT_ENCODING, lineterminator="\n")
    os.replace(tmp, path)  # atomic on Windows and Linux


def atomic_write_parquet(df: pd.DataFrame, path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    df.to_parquet(tmp, index=False, engine="pyarrow")
    os.replace(tmp, path)


def write_latest_csv(df: pd.DataFrame, data_dir: Path) -> Path:
    path = data_dir / LATEST_CSV
    atomic_write_csv(df, path)
    log.info("Wrote %d rows to %s", len(df), path)
    return path


def read_snapshot_csv(path: Path) -> pd.DataFrame:
    """Read a latest.csv-format file back into a normalised frame."""
    return normalize_frame(pd.read_csv(path, dtype=str, encoding=TEXT_ENCODING))
