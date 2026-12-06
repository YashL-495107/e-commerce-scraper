"""DEMO REPLAY — applies SIMULATED price/stock changes to a COPY of real data.

Why: books.toscrape.com is a sandbox whose prices and stock never change, so real runs
always show "0 changes". To show what change tracking looks like, this module:

1. takes a real snapshot (e.g. data/latest.csv) as day 0, re-dated N days back;
2. creates days 1..N by applying seeded, random price and stock changes;
3. runs each simulated day through the SAME code as real runs (anomaly flags, change
   detection, history append, quality report).

Everything it writes is labelled: is_simulated=True on every row, "SIMULATED" in every file
name, "simulated": true + a banner in every report. It refuses to write into the real
data/ or reports/ folders.
"""

from __future__ import annotations

import logging
import random
from dataclasses import dataclass, field
from datetime import UTC, datetime, time, timedelta
from pathlib import Path

import pandas as pd

from scraper.cleaning import flag_anomalies
from scraper.config import PROJECT_ROOT, Settings
from scraper.history import append_run, compute_changes, previous_prices
from scraper.models import Product, RawProduct, StockStatus
from scraper.parsers import Selectors, load_selectors
from scraper.quality_gate import check_row_count
from scraper.report import write_report
from scraper.runlog import append_run_log, row_from_report
from scraper.selector_health import check_selectors
from scraper.storage import (
    atomic_write_csv,
    atomic_write_parquet,
    normalize_frame,
    read_snapshot_csv,
)
from scraper.validation import QualityReport, fill_report

log = logging.getLogger(__name__)

LABEL = "SIMULATED"
LATEST = f"latest_{LABEL}.csv"
HISTORY = f"history_{LABEL}.parquet"
CHANGES_LATEST = f"changes_latest_{LABEL}.csv"
CHANGES_ALL = f"changes_all_days_{LABEL}.csv"
RUN_LOG = f"run_log_{LABEL}.csv"  # same columns as reports/run_log.csv
BROKEN_PRICE_RATIO = 0.8  # fail day: price selector empty on 80% of pages

# Daily probabilities for the simulation (tuned so 300 products give a readable diff).
P_PRICE_CHANGE = 0.05  # normal price move of 5-20%
P_SELL_OUT = 0.02  # an in-stock product sells out
P_RESTOCK = 0.5  # an out-of-stock product comes back


class ProtectedPathError(ValueError):
    pass


@dataclass
class ReplayResult:
    days: int
    history: pd.DataFrame
    all_changes: pd.DataFrame
    out_dir: Path
    failed_dates: list = field(default_factory=list)


def _guard(out_dir: Path) -> None:
    """Simulated data must never land in the real output-contract folders."""
    resolved = out_dir.resolve()
    for protected in (PROJECT_ROOT / "data", PROJECT_ROOT / "reports"):
        if resolved == protected.resolve() or protected.resolve() in resolved.parents:
            raise ProtectedPathError(
                f"Refusing to write SIMULATED data into {protected}: "
                "that folder holds real data only."
            )


def _simulate_day(
    prev: pd.DataFrame,
    rng: random.Random,
    low_stock: int,
    day: int,
    parked: pd.DataFrame,
    big_jump: bool,
) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Return (next day's frame, rows currently 'delisted')."""
    df = prev.copy()
    for i in df.index:
        price = df.at[i, "price"]
        if pd.notna(price) and rng.random() < P_PRICE_CHANGE:
            factor = rng.uniform(0.80, 0.95) if rng.random() < 0.5 else rng.uniform(1.05, 1.20)
            df.at[i, "price"] = round(price * factor, 2)

        status = df.at[i, "stock_status"]
        qty = df.at[i, "stock_qty"]
        if status == StockStatus.OUT_OF_STOCK:
            if rng.random() < P_RESTOCK:
                qty = rng.randint(6, 22)
        elif rng.random() < P_SELL_OUT:
            qty = 0
        elif pd.notna(qty):
            qty = max(int(qty) - rng.randint(0, 2), 0)  # a few copies sold
        df.at[i, "stock_qty"] = qty
        if pd.notna(qty):
            df.at[i, "stock_status"] = (
                StockStatus.OUT_OF_STOCK
                if qty == 0
                else StockStatus.LOW_STOCK
                if qty <= low_stock
                else StockStatus.IN_STOCK
            ).value

    # Every other day (always including the last), one big price jump (>50%) so the
    # anomaly flag shows up in the latest report.
    if big_jump:
        i = rng.choice(list(df.index))
        if pd.notna(df.at[i, "price"]):
            df.at[i, "price"] = round(df.at[i, "price"] * rng.uniform(1.6, 1.9), 2)

    # Day 2: one product is delisted; day 4: it comes back (REMOVED then NEW events).
    if day == 2:
        i = rng.choice(list(df.index))
        parked = df.loc[[i]]
        df = df.drop(index=i)
    elif day == 4 and not parked.empty:
        df = pd.concat([df, parked], ignore_index=True)
        parked = parked.iloc[0:0]
    return df.reset_index(drop=True), parked


def _to_products(df: pd.DataFrame) -> list[Product]:
    rows = df.astype(object).where(df.notna(), None).to_dict("records")
    for r in rows:
        r["anomaly_flags"] = ""
    return [Product.model_validate(r) for r in rows]


def _scraped_raws(df: pd.DataFrame, scraped_at: datetime) -> list[RawProduct]:
    """What the scraper would have parsed from the pages: raw TEXT, like the real parser
    returns (price "£51.77", stock "In stock (22 available)"), so the REAL selector-health
    check can run on simulated days exactly as on real ones."""
    raws = []
    for r in df.itertuples(index=False):
        if r.stock_status == StockStatus.OUT_OF_STOCK:
            stock = "Out of stock"
        elif pd.notna(r.stock_qty):
            stock = f"In stock ({int(r.stock_qty)} available)"
        else:
            stock = None
        raws.append(
            RawProduct(
                url=r.url,
                product_id=r.product_id,
                title=r.title,
                category=None if pd.isna(r.category) else r.category,
                price=None if pd.isna(r.price) else f"£{r.price:.2f}",
                stock=stock,
                scraped_at=scraped_at,
            )
        )
    return raws


def _break_prices(df: pd.DataFrame, rng: random.Random) -> pd.DataFrame:
    """Simulate a site redesign: the price selector matches nothing on 80% of pages."""
    broken = df.copy()
    n_broken = round(len(broken) * BROKEN_PRICE_RATIO)
    broken.loc[rng.sample(list(broken.index), n_broken), "price"] = float("nan")
    return broken


def _clean_old_outputs(out_dir: Path) -> None:
    """The replay regenerates its folder from scratch (dates move with today's date), so
    old SIMULATED files are removed first. _guard() already ensured this isn't data/."""
    for path in out_dir.rglob(f"*_{LABEL}.*"):
        path.unlink()


def run_replay(
    settings: Settings,
    source_csv: Path,
    out_dir: Path,
    *,
    days: int = 5,
    seed: int = 42,
    end_date=None,
    fail_day: int | None = 3,
    selectors: Selectors | None = None,
) -> ReplayResult:
    """fail_day: which simulated day (1..days) gets a broken-selector FAIL; None = none."""
    _guard(out_dir)
    if fail_day is not None and not 1 <= fail_day <= days:
        raise ValueError(f"fail_day must be between 1 and {days} (or None)")
    rng = random.Random(seed)  # seeded: same inputs -> same simulated output, every time
    base = read_snapshot_csv(source_csv)
    if base.empty:
        raise ValueError(f"{source_csv} has no rows to replay")
    selectors = selectors or load_selectors()

    end = end_date or datetime.now(UTC).date()
    start = end - timedelta(days=days)
    low_stock = settings.cleaning.low_stock_threshold
    reports_dir = out_dir / "reports"
    _clean_old_outputs(out_dir)

    history = normalize_frame(pd.DataFrame(columns=base.columns))
    written_changes: list[pd.DataFrame] = []  # what changes_latest.csv would have held
    prev = base.iloc[0:0]  # last GOOD day (same columns, zero rows at first)
    parked = base.iloc[0:0]
    site = base.copy()  # the "true" state of the simulated site; evolves every day
    failed_dates = []

    for day in range(days + 1):
        run_date = start + timedelta(days=day)
        started = datetime.combine(run_date, time(6, 17), UTC)
        if day > 0:
            site, parked = _simulate_day(
                site, rng, low_stock, day, parked, big_jump=(days - day) % 2 == 0
            )
        # What this day's scrape returned (on the fail day: prices missing on 80% of pages).
        scraped = _break_prices(site, rng) if day == fail_day else site.copy()
        scraped["run_date"] = pd.Timestamp(run_date)
        scraped["scraped_at"] = pd.Timestamp(started)
        scraped["is_simulated"] = True  # the label travels with every single row

        products = _to_products(scraped)
        anomalies = flag_anomalies(
            products, previous_prices(prev), settings.cleaning.price_change_anomaly_pct
        )
        scraped["anomaly_flags"] = [p.anomaly_flags for p in products]
        scraped = normalize_frame(scraped)
        changes = compute_changes(prev, scraped)

        report = QualityReport(run_date=run_date, started_at=started, simulated=True)
        report.pages_requested = report.urls_found = len(scraped)
        fill_report(
            report,
            rows_scraped=len(scraped),
            products=products,
            dropped=[],
            duplicates_removed=0,
            anomalies=anomalies,
        )
        report.prev_run_date = prev["run_date"].iloc[0].date() if not prev.empty else None
        report.changes_by_type = changes["change_type"].value_counts().to_dict()
        # The SAME two checks as a real run, in the same order.
        report.add_check(
            check_selectors(
                _scraped_raws(scraped, started),
                selectors,
                pages_fetched=max(1, len(scraped) // 20),
                urls_found=len(scraped),
                max_empty_ratio=settings.quality.selector_empty_ratio,
            )
        )
        q = settings.quality
        report.add_check(
            check_row_count(
                len(scraped),
                history.groupby("run_date").size().tolist(),
                min_rows_first_run=q.min_rows_first_run,
                max_drop_pct=q.max_drop_pct,
                trailing_runs=q.trailing_runs,
            )
        )
        report.duration_seconds = 0.0
        report.finished_at = started
        write_report(report, reports_dir)
        row = row_from_report(report.model_dump(mode="json"))
        if row["error_message"]:
            row["error_message"] = f"[{LABEL}] " + row["error_message"]
        append_run_log(reports_dir, row, filename=RUN_LOG, seed=False)

        if report.passed:
            # Same rule as real runs: only a PASS updates history / latest / changes.
            history = append_run(history, scraped)
            written_changes.append(changes)
            prev = scraped
        else:
            failed_dates.append(run_date)
            log.warning(
                "SIMULATED FAIL on %s: data not appended (same rule as real runs)", run_date
            )

    changes_all = pd.concat([c for c in written_changes if not c.empty], ignore_index=True)
    out_dir.mkdir(parents=True, exist_ok=True)
    atomic_write_csv(prev, out_dir / LATEST)  # the last GOOD day, as data/latest.csv would be
    atomic_write_parquet(history, out_dir / HISTORY)
    atomic_write_csv(written_changes[-1], out_dir / CHANGES_LATEST)
    atomic_write_csv(changes_all, out_dir / CHANGES_ALL)
    log.warning(
        "DEMO REPLAY wrote %s data (%d simulated days, %d FAIL, %d change events) to %s",
        LABEL,
        days,
        len(failed_dates),
        len(changes_all),
        out_dir,
    )
    return ReplayResult(days, history, changes_all, out_dir, failed_dates)
