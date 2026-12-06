"""Fuel output files (contract for the dashboard; keep paths and columns stable).

data/fuel/
  latest.csv                  newest clean snapshot, committed departments only
  changes_latest.csv          events between the newest run and the one before it
  summary_latest.csv          all of France: one row per department + fuel (newest run)
  history/<YYYY-MM-DD>.parquet   one immutable file per run date (committed departments)
  history/index.json             manifest of the history files (date, file, rows, bytes),
                                 rewritten every run: raw.githubusercontent.com can't list
                                 a folder, so the dashboard reads this to find the files
  summary/<YYYY-MM-DD>.parquet   one immutable file per run date (all of France, aggregated)

Why one file per day instead of one growing history.parquet: git stores every version of a
file in full. Rewriting one growing file every day makes the repo grow quadratically; one
small new file per day grows it linearly. History files also keep only HISTORY_COLUMNS (what
changes day to day, plus what's needed to rebuild the label): ~62 KB/day with zstd, versus
~194 KB with every column. Station details (address, coordinates...) are in latest.csv.
Read all days with:
    files = sorted(Path("data/fuel/history").glob("*.parquet"))
    pd.concat(pd.read_parquet(p) for p in files)
(Not pd.read_parquet("data/fuel/history/"): pyarrow would also try to read index.json.)
"""

from __future__ import annotations

import json
import logging
import os
from datetime import UTC, date, datetime
from decimal import Decimal
from pathlib import Path

import pandas as pd
import pyarrow.parquet as pq

from scraper.fuel.cleaning import departments, display_label
from scraper.fuel.models import FUEL_COLUMNS, FuelPrice
from scraper.history import CHANGE_COLUMNS, compute_changes
from scraper.storage import TEXT_ENCODING, atomic_write_csv

log = logging.getLogger(__name__)

LATEST_CSV = "latest.csv"
CHANGES_CSV = "changes_latest.csv"
SUMMARY_CSV = "summary_latest.csv"
HISTORY_DIR = "history"
SUMMARY_DIR = "summary"

HISTORY_COLUMNS = [
    "run_date",
    "product_id",
    "station_id",
    "category",
    "department_code",
    "postcode",
    "city",
    "price",
    "stock_status",
    "shortage_since",
    "price_updated_at",
    "anomaly_flags",
]
# Extra columns on fuel change events, so the dashboard can filter without a join.
FUEL_CHANGE_COLUMNS = [*CHANGE_COLUMNS, "category", "department_code", "department"]
SUMMARY_COLUMNS = [
    "run_date",
    "department_code",
    "department",
    "region",
    "category",
    "rows",
    "priced",
    "out_of_stock",
    "price_min",
    "price_median",
    "price_mean",
    "price_max",
]

_STRING_COLS = [
    "product_id",
    "station_id",
    "title",
    "brand",
    "category",
    "currency",
    "unit",
    "stock_status",
    "address",
    "postcode",
    "city",
    "department_code",
    "department",
    "region_code",
    "region",
    "road_type",
    "anomaly_flags",
]


def normalize_frame(df: pd.DataFrame) -> pd.DataFrame:
    """Same column order and dtypes wherever the frame came from (fresh, CSV, Parquet)."""
    df = df.reindex(columns=FUEL_COLUMNS).copy()
    for col in _STRING_COLS:
        df[col] = df[col].astype("string")
    df["anomaly_flags"] = df["anomaly_flags"].fillna("")
    for col in ("price", "latitude", "longitude"):
        df[col] = pd.to_numeric(df[col], errors="coerce").astype("float64")
    for col in ("shortage_since", "price_updated_at", "scraped_at"):
        df[col] = pd.to_datetime(df[col], utc=True, format="ISO8601")
    df["station_closed"] = df["station_closed"].astype("string").str.lower().isin(["true", "1"])
    df["run_date"] = pd.to_datetime(df["run_date"]).dt.normalize()
    return df


def products_to_frame(products: list[FuelPrice]) -> pd.DataFrame:
    rows = [p.model_dump(mode="json") for p in products]
    return normalize_frame(pd.DataFrame(rows, columns=FUEL_COLUMNS))


def to_text(df: pd.DataFrame) -> pd.DataFrame:
    """CSV formats: dates as 2026-12-05, timestamps as 2026-12-05T07:30:00Z."""
    out = df.copy()
    for col in ("run_date", "prev_run_date"):
        if col in out and pd.api.types.is_datetime64_any_dtype(out[col]):
            out[col] = out[col].dt.strftime("%Y-%m-%d")
    for col in ("shortage_since", "price_updated_at", "scraped_at"):
        if col in out and pd.api.types.is_datetime64_any_dtype(out[col]):
            out[col] = out[col].dt.strftime("%Y-%m-%dT%H:%M:%SZ")
    return out


def write_csv(df: pd.DataFrame, path: Path) -> None:
    atomic_write_csv(to_text(df), path)  # UTF-8 with BOM, like every CSV in this repo


def write_parquet(df: pd.DataFrame, path: Path) -> None:
    """Atomic (temp file + rename) and zstd-compressed: ~30% smaller than the default."""
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    df.to_parquet(tmp, index=False, compression="zstd", compression_level=19)
    os.replace(tmp, path)


def read_history_file(path: Path) -> pd.DataFrame:
    """A compact history file back to the full column layout (title rebuilt from its parts;
    columns not stored in history stay empty)."""
    df = pd.read_parquet(path)
    df["title"] = [
        display_label(f, pc if pd.notna(pc) else None, c if pd.notna(c) else None, s)
        for f, pc, c, s in zip(
            df["category"], df["postcode"], df["city"], df["station_id"], strict=True
        )
    ]
    return normalize_frame(df)


def read_latest_csv(path: Path) -> pd.DataFrame:
    return normalize_frame(pd.read_csv(path, dtype=str, encoding=TEXT_ENCODING))


# ---------- history (one file per run date) ----------


def history_path(data_dir: Path, day: date) -> Path:
    return data_dir / HISTORY_DIR / f"{day.isoformat()}.parquet"


def summary_path(data_dir: Path, day: date) -> Path:
    return data_dir / SUMMARY_DIR / f"{day.isoformat()}.parquet"


def _dates(folder: Path) -> list[date]:
    if not folder.exists():
        return []
    out = []
    for path in folder.glob("*.parquet"):
        try:
            out.append(date.fromisoformat(path.stem))
        except ValueError:
            continue
    return sorted(out)


def history_dates(data_dir: Path) -> list[date]:
    return _dates(data_dir / HISTORY_DIR)


HISTORY_INDEX = "index.json"
HISTORY_INDEX_VERSION = 1


def write_history_index(data_dir: Path, now: datetime | None = None) -> Path:
    """Rewrite history/index.json from the files actually on disk.

    Built from the folder itself (not from this run's result), so it is always exactly what
    is there, after a PASS, a FAIL, a skipped day or a back-fill. Row counts come from each
    Parquet file's footer metadata, so no data is loaded."""
    folder = data_dir / HISTORY_DIR
    folder.mkdir(parents=True, exist_ok=True)
    files = []
    for day in history_dates(data_dir):
        path = history_path(data_dir, day)
        files.append(
            {
                "date": day.isoformat(),
                "file": path.name,
                "rows": pq.ParquetFile(path).metadata.num_rows,
                "bytes": path.stat().st_size,
            }
        )
    manifest = {
        "version": HISTORY_INDEX_VERSION,
        "generated_at": (now or datetime.now(UTC)).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "description": "Fuel price history: one Parquet file per run date (Europe/Paris day "
        "covered by the official file). Paths are relative to this folder.",
        "count": len(files),
        "first_date": files[0]["date"] if files else None,
        "last_date": files[-1]["date"] if files else None,
        "total_rows": sum(f["rows"] for f in files),
        "files": files,
    }
    path = folder / HISTORY_INDEX
    tmp = path.with_suffix(".json.tmp")
    tmp.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")  # JSON: no BOM
    os.replace(tmp, path)
    log.info("History index: %d files, %d rows -> %s", len(files), manifest["total_rows"], path)
    return path


def previous_snapshot(data_dir: Path, run_date: date) -> pd.DataFrame:
    """The newest committed run strictly before run_date (empty frame if none). Only PASS
    runs are ever written, so this is always the last good run."""
    earlier = [d for d in history_dates(data_dir) if d < run_date]
    if not earlier:
        return normalize_frame(pd.DataFrame(columns=FUEL_COLUMNS))
    return read_history_file(history_path(data_dir, earlier[-1]))


def previous_prices(prev: pd.DataFrame) -> dict[str, Decimal]:
    rows = prev.dropna(subset=["price"])
    return {
        str(pid): Decimal(str(price)).quantize(Decimal("0.001"))
        for pid, price in zip(rows["product_id"], rows["price"], strict=True)
    }


def national_counts(data_dir: Path, before: date) -> list[int]:
    """All-France clean row counts of earlier good runs, oldest first (row-count gate)."""
    counts = []
    for day in _dates(data_dir / SUMMARY_DIR):
        if day < before:
            counts.append(int(pd.read_parquet(summary_path(data_dir, day))["rows"].sum()))
    return counts


def build_summary(national: pd.DataFrame) -> pd.DataFrame:
    """One row per department + fuel, over ALL of France (unknown department = 'UNKNOWN')."""
    df = national.copy()
    df["department_code"] = df["department_code"].fillna("UNKNOWN")
    grouped = df.groupby(["department_code", "category"], dropna=False)
    summary = grouped.agg(
        run_date=("run_date", "first"),
        department=("department", "first"),
        region=("region", "first"),
        rows=("product_id", "size"),
        priced=("price", "count"),
        out_of_stock=("stock_status", lambda s: int((s == "OUT_OF_STOCK").sum())),
        price_min=("price", "min"),
        price_median=("price", "median"),
        price_mean=("price", "mean"),
        price_max=("price", "max"),
    ).reset_index()
    for col in ("price_median", "price_mean"):
        summary[col] = summary[col].round(3)
    return summary[SUMMARY_COLUMNS].sort_values(["department_code", "category"], ignore_index=True)


def fuel_changes(prev: pd.DataFrame, curr: pd.DataFrame) -> pd.DataFrame:
    """Books' change detection (same event types), at 3-decimal precision, plus filter columns."""
    changes = compute_changes(prev, curr, price_decimals=3)
    info = pd.concat([prev, curr])[["product_id", "category", "department_code", "department"]]
    info = info.drop_duplicates("product_id", keep="last")
    out = changes.merge(info, on="product_id", how="left")
    # REMOVED rows only exist in the (compact) previous run, which has no department name.
    names = {code: d["department"] for code, d in departments().items()}
    out["department"] = out["department"].fillna(out["department_code"].map(names))
    return out.reindex(columns=FUEL_CHANGE_COLUMNS)


def write_outputs(
    data_dir: Path,
    run_date: date,
    snapshot: pd.DataFrame,
    changes: pd.DataFrame,
    summary: pd.DataFrame,
) -> None:
    """Write this run's immutable day files, and refresh the *_latest files only if this is
    the newest run date (re-running an old date must never replace newer 'latest' data)."""
    compact = snapshot[HISTORY_COLUMNS].sort_values("product_id", ignore_index=True)
    write_parquet(compact, history_path(data_dir, run_date))
    write_parquet(summary, summary_path(data_dir, run_date))
    newest = max(history_dates(data_dir))
    if run_date >= newest:
        write_csv(snapshot, data_dir / LATEST_CSV)
        write_csv(changes, data_dir / CHANGES_CSV)
        write_csv(summary, data_dir / SUMMARY_CSV)
        log.info("Wrote latest files (%d rows, %d changes)", len(snapshot), len(changes))
    else:
        log.info("%s is older than %s: latest files left unchanged", run_date, newest)
