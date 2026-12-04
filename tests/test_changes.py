"""Change detection, proven with two hand-made snapshots (the live sandbox never changes)."""

from datetime import date
from decimal import Decimal

import pandas as pd
from conftest import FIXTURES, NOW

from scraper.cleaning import flag_anomalies
from scraper.history import (
    append_run,
    compute_changes,
    load_history,
    previous_prices,
    previous_run,
    run_counts,
    write_history,
)
from scraper.models import Product
from scraper.storage import read_snapshot_csv

DAY1 = read_snapshot_csv(FIXTURES / "snapshot_day1.csv")
DAY2 = read_snapshot_csv(FIXTURES / "snapshot_day2.csv")


def events(changes: pd.DataFrame) -> set[tuple[str, str]]:
    return set(zip(changes["product_id"], changes["change_type"], strict=True))


def test_every_change_type_is_detected():
    changes = compute_changes(DAY1, DAY2)
    assert events(changes) == {
        ("p1", "PRICE_CHANGE"),
        ("p2", "PRICE_CHANGE"),
        ("p4", "PRICE_CHANGE"),
        ("p8", "PRICE_CHANGE"),
        ("p3", "OUT_OF_STOCK"),
        ("p9", "OUT_OF_STOCK"),  # LOW_STOCK -> OUT_OF_STOCK counts too
        ("p4", "BACK_IN_STOCK"),  # one product, two events
        ("p6", "NEW"),
        ("p5", "REMOVED"),
    }
    assert "p7" not in set(changes["product_id"])  # unchanged -> no event


def test_price_change_values():
    c = compute_changes(DAY1, DAY2).set_index(["product_id", "change_type"])
    p1 = c.loc[("p1", "PRICE_CHANGE")]
    assert (p1["old_price"], p1["new_price"], p1["pct_change"]) == (10.0, 12.0, 20.0)
    assert c.loc[("p2", "PRICE_CHANGE"), "pct_change"] == 75.0
    assert c.loc[("p4", "PRICE_CHANGE"), "pct_change"] == -6.67
    assert c.loc[("p8", "PRICE_CHANGE"), "pct_change"] == -100.0
    assert c.loc[("p3", "OUT_OF_STOCK"), "old_stock"] == "IN_STOCK"
    assert c.loc[("p4", "BACK_IN_STOCK"), "new_stock"] == "IN_STOCK"
    assert pd.isna(c.loc[("p6", "NEW"), "old_price"])
    assert c["run_date"].iloc[0] == pd.Timestamp("2026-12-02")
    assert c["prev_run_date"].iloc[0] == pd.Timestamp("2026-12-01")
    assert not c["is_simulated"].any()


def test_first_run_has_no_changes():
    assert compute_changes(DAY1.iloc[0:0], DAY2).empty


def test_anomalies_use_previous_run_prices():
    products = [
        Product(
            product_id=r.product_id,
            url=r.url,
            title=r.title,
            price=str(r.price),
            currency="GBP",
            scraped_at=NOW,
            run_date=date(2026, 12, 2),
        )
        for r in DAY2.itertuples()
    ]
    flag_anomalies(products, previous_prices(DAY1), max_change_pct=50)
    flags = {p.product_id: p.anomaly_flags for p in products}
    assert flags["p2"] == "price_jump"  # +75%
    assert flags["p8"] == "price_non_positive"  # 9.00 -> 0.00
    assert flags["p1"] == "" and flags["p4"] == ""  # +20% and -6.7% are normal
    assert previous_prices(DAY1)["p1"] == Decimal("10.0")


def test_history_append_is_idempotent_per_run_date(tmp_path):
    h = append_run(load_history(tmp_path), DAY1)
    h = append_run(h, DAY2)
    h = append_run(h, DAY2)  # same-day rerun replaces, doesn't duplicate
    write_history(h, tmp_path)
    back = load_history(tmp_path)
    assert len(back) == len(DAY1) + len(DAY2)
    assert run_counts(back, before=date(2026, 12, 3)) == [8, 8]
    prev = previous_run(back, date(2026, 12, 2))
    assert set(prev["run_date"]) == {pd.Timestamp("2026-12-01")}
    # Parquet round trip keeps dtypes the dashboard relies on
    assert str(back["run_date"].dtype).startswith("datetime64")
    assert back["price"].dtype == "float64"


def test_change_columns_are_numeric():
    c = compute_changes(DAY1, DAY2)
    for col in ("old_price", "new_price", "pct_change"):
        assert c[col].dtype == "float64"
