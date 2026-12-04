from datetime import date
from decimal import Decimal

import pytest
from conftest import NOW

from scraper.cleaning import (
    clean_records,
    clean_text,
    discount_pct,
    flag_anomalies,
    parse_price,
    parse_rating,
    parse_stock,
)
from scraper.models import RawProduct, StockStatus

CUR = {"£": "GBP", "$": "USD"}
RUN = date(2026, 12, 4)


@pytest.mark.parametrize(
    "text, expected",
    [
        ("£51.77", (Decimal("51.77"), "GBP")),
        ("Â£51.77", (Decimal("51.77"), "GBP")),  # wrong-charset glitch
        ("  $1,234.5 ", (Decimal("1234.50"), "USD")),
        ("GBP 10", (Decimal("10.00"), "GBP")),
        ("£0.00", (Decimal("0.00"), "GBP")),
        ("Free!", (None, None)),
        (None, (None, None)),
    ],
)
def test_parse_price(text, expected):
    assert parse_price(text, CUR) == expected


@pytest.mark.parametrize(
    "text, expected",
    [
        ("In stock (22 available)", (StockStatus.IN_STOCK, 22)),
        ("In stock (5 available)", (StockStatus.LOW_STOCK, 5)),
        ("In stock (0 available)", (StockStatus.OUT_OF_STOCK, 0)),
        ("In stock", (StockStatus.IN_STOCK, None)),
        ("Only 2 left", (StockStatus.LOW_STOCK, 2)),
        ("Out of stock", (StockStatus.OUT_OF_STOCK, 0)),
        ("Sold out", (StockStatus.OUT_OF_STOCK, 0)),
        ("Pre-order", (StockStatus.UNKNOWN, None)),
        (None, (StockStatus.UNKNOWN, None)),
    ],
)
def test_parse_stock(text, expected):
    assert parse_stock(text, low_stock_threshold=5) == expected


def test_parse_rating_and_text():
    assert parse_rating("Three") == 3
    assert parse_rating("5") == 5
    assert parse_rating("Seven") is None
    assert clean_text("  A   Light\n in the\tAttic ") == "A Light in the Attic"
    assert clean_text("   ") is None


def test_discount_only_when_both_prices_shown():
    assert discount_pct(Decimal("80"), Decimal("100")) == Decimal("20.0")
    assert discount_pct(Decimal("80"), None) is None


def _raw(pid, price="£10.00", title="Book", stock="In stock (9 available)"):
    return RawProduct(
        url=f"https://x/{pid}",
        product_id=pid,
        title=title,
        price=price,
        stock=stock,
        rating="Four",
        review_count="0",
        scraped_at=NOW,
    )


def test_clean_records_drops_dedupes_and_keeps_none():
    raws = [_raw("a"), _raw("a"), _raw(None), _raw("b", title="  "), _raw("c", price=None)]
    res = clean_records(raws, RUN, CUR, 5)
    assert [p.product_id for p in res.products] == ["a", "c"]
    assert res.duplicates_removed == 1
    assert [d["reason"] for d in res.dropped] == [
        "missing_identity_field:product_id",
        "missing_identity_field:title",
    ]
    c = res.products[1]
    assert c.price is None and c.currency is None  # never invented
    assert c.brand is None
    assert c.rating == 4 and c.stock_qty == 9


def test_flag_anomalies():
    res = clean_records(
        [
            _raw("ok"),
            _raw("zero", price="£0.00"),
            _raw("jump", price="£30.00"),
            _raw("noprice", price=None),
        ],
        RUN,
        CUR,
        5,
    )
    found = flag_anomalies(
        res.products, {"ok": Decimal("9.00"), "jump": Decimal("10.00")}, max_change_pct=50
    )
    flags = {p.product_id: p.anomaly_flags for p in res.products}
    assert flags["ok"] == ""  # +11% is fine
    assert flags["zero"] == "price_non_positive"
    assert flags["jump"] == "price_jump"
    assert flags["noprice"] == "missing_required:price;missing_required:currency"
    assert len(found) == 4
    assert "+200.0%" in next(f["detail"] for f in found if f["flag"] == "price_jump")
