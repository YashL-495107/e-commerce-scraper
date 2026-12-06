"""History (all successful runs) and change detection between consecutive runs.

Only runs that PASS the quality checks are appended (a failed run must not pollute the
trend data). Re-running on the same UTC day replaces that day's rows, so reruns are safe.
"""

from __future__ import annotations

import logging
from datetime import date
from decimal import Decimal
from pathlib import Path

import pandas as pd

from scraper.models import PRODUCT_COLUMNS, StockStatus
from scraper.storage import atomic_write_csv, atomic_write_parquet, normalize_frame

log = logging.getLogger(__name__)

HISTORY_PARQUET = "history.parquet"
CHANGES_CSV = "changes_latest.csv"

CHANGE_COLUMNS = [
    "run_date",
    "prev_run_date",
    "product_id",
    "title",
    "change_type",
    "old_price",
    "new_price",
    "pct_change",
    "old_stock",
    "new_stock",
    "is_simulated",
]
# change_type values
PRICE_CHANGE = "PRICE_CHANGE"
OUT_OF_STOCK = "OUT_OF_STOCK"
BACK_IN_STOCK = "BACK_IN_STOCK"
NEW = "NEW"
REMOVED = "REMOVED"

_AVAILABLE = {StockStatus.IN_STOCK.value, StockStatus.LOW_STOCK.value}


def load_history(data_dir: Path) -> pd.DataFrame:
    path = data_dir / HISTORY_PARQUET
    if not path.exists():
        return normalize_frame(pd.DataFrame(columns=PRODUCT_COLUMNS))
    return normalize_frame(pd.read_parquet(path))


def previous_run(history: pd.DataFrame, run_date: date) -> pd.DataFrame:
    """Rows of the most recent run strictly before run_date (empty if none)."""
    earlier = history[history["run_date"] < pd.Timestamp(run_date)]
    if earlier.empty:
        return earlier
    return earlier[earlier["run_date"] == earlier["run_date"].max()]


def previous_prices(prev: pd.DataFrame) -> dict[str, Decimal]:
    rows = prev.dropna(subset=["price"])
    return {
        str(pid): Decimal(str(price))
        for pid, price in zip(rows["product_id"], rows["price"], strict=True)
    }


def run_counts(history: pd.DataFrame, before: date) -> list[int]:
    """Row counts of earlier runs, oldest first (used by the quality gate)."""
    earlier = history[history["run_date"] < pd.Timestamp(before)]
    return earlier.groupby("run_date").size().sort_index().tolist()


def append_run(history: pd.DataFrame, run: pd.DataFrame) -> pd.DataFrame:
    """Add this run to history, replacing any earlier rows with the same run_date."""
    run_dates = set(run["run_date"].unique())
    kept = history[~history["run_date"].isin(run_dates)]
    frames = [f for f in (kept, run) if not f.empty]
    combined = pd.concat(frames, ignore_index=True) if frames else run
    return normalize_frame(combined).sort_values(["run_date", "product_id"], ignore_index=True)


def write_history(history: pd.DataFrame, data_dir: Path) -> Path:
    path = data_dir / HISTORY_PARQUET
    atomic_write_parquet(history, path)
    log.info(
        "History: %d rows over %d runs -> %s", len(history), history["run_date"].nunique(), path
    )
    return path


def compute_changes(
    prev: pd.DataFrame, curr: pd.DataFrame, *, price_decimals: int = 2
) -> pd.DataFrame:
    """Price changes and stock events between two snapshots. One row per event, so a product
    that got cheaper AND came back in stock appears twice.

    price_decimals: precision at which two prices count as different (books: 2; fuel prices
    are published to 3 decimals, so 1.995 -> 1.999 is a real change there)."""
    if prev.empty or curr.empty:
        return pd.DataFrame(columns=CHANGE_COLUMNS)
    run_date = curr["run_date"].iloc[0]
    prev_run_date = prev["run_date"].iloc[0]
    simulated = bool(curr["is_simulated"].any()) if "is_simulated" in curr else False
    merged = prev[["product_id", "title", "price", "stock_status"]].merge(
        curr[["product_id", "title", "price", "stock_status"]],
        on="product_id",
        how="outer",
        suffixes=("_old", "_new"),
        indicator=True,
    )

    events: list[dict] = []

    def add(row, change_type: str) -> None:
        old_p, new_p = row["price_old"], row["price_new"]
        pct = None
        if change_type == PRICE_CHANGE and old_p and old_p > 0:
            pct = round((new_p - old_p) / old_p * 100, 2)
        events.append(
            {
                "run_date": run_date,
                "prev_run_date": prev_run_date,
                "product_id": row["product_id"],
                "title": row["title_new"] if pd.notna(row["title_new"]) else row["title_old"],
                "change_type": change_type,
                "old_price": old_p,
                "new_price": new_p,
                "pct_change": pct,
                "old_stock": row["stock_status_old"],
                "new_stock": row["stock_status_new"],
                "is_simulated": simulated,
            }
        )

    for _, row in merged.iterrows():
        if row["_merge"] == "right_only":
            add(row, NEW)
            continue
        if row["_merge"] == "left_only":
            add(row, REMOVED)
            continue
        old_p, new_p = row["price_old"], row["price_new"]
        both = pd.notna(old_p) and pd.notna(new_p)
        if both and round(old_p, price_decimals) != round(new_p, price_decimals):
            add(row, PRICE_CHANGE)
        old_s, new_s = row["stock_status_old"], row["stock_status_new"]
        if old_s != StockStatus.OUT_OF_STOCK.value and new_s == StockStatus.OUT_OF_STOCK.value:
            add(row, OUT_OF_STOCK)
        elif old_s == StockStatus.OUT_OF_STOCK.value and new_s in _AVAILABLE:
            add(row, BACK_IN_STOCK)

    changes = pd.DataFrame(events, columns=CHANGE_COLUMNS)
    # Numeric columns must be numeric (None -> NaN) so the dashboard can sort/filter them.
    for col in ("old_price", "new_price", "pct_change"):
        changes[col] = pd.to_numeric(changes[col], errors="coerce").astype("float64")
    order = {t: i for i, t in enumerate([PRICE_CHANGE, OUT_OF_STOCK, BACK_IN_STOCK, NEW, REMOVED])}
    return changes.sort_values(
        ["change_type", "product_id"],
        key=lambda s: s.map(order) if s.name == "change_type" else s,
        ignore_index=True,
    )


def write_changes(changes: pd.DataFrame, data_dir: Path) -> Path:
    path = data_dir / CHANGES_CSV
    atomic_write_csv(changes, path)
    log.info("Wrote %d change events to %s", len(changes), path)
    return path
