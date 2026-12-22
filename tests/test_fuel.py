"""Fuel source (v2 Source A) tests. No network: the official daily file is served from saved
excerpts of the real files (tests/fixtures/fuel/, 7 stations each) via httpx.MockTransport."""

from __future__ import annotations

import io
import json
import zipfile
from datetime import UTC, date, datetime, timedelta
from decimal import Decimal
from pathlib import Path

import httpx
import pandas as pd
import pytest

from scraper.config import DEFAULT_CONFIG, load_settings
from scraper.fuel import checks
from scraper.fuel.cleaning import (
    clean_city,
    clean_rows,
    department_code,
    departments,
    display_label,
    flag_anomalies,
    parse_coordinate,
    parse_local_time,
    parse_price,
)
from scraper.fuel.cli import EXIT_QUALITY_FAILED, EXIT_SOURCE_UNAVAILABLE, exit_code, outcome
from scraper.fuel.fetch import SourceUnavailable, unpack
from scraper.fuel.models import FUEL_COLUMNS, FuelPrice
from scraper.fuel.parser import parse_daily_xml
from scraper.fuel.pipeline import dates_to_run, run_daily, run_fuel
from scraper.fuel.storage import HISTORY_COLUMNS, history_dates
from scraper.history import compute_changes
from scraper.models import StockStatus
from scraper.runlog import read_run_log

FIX = Path(__file__).parent / "fixtures" / "fuel"
DAY1, DAY2 = date(2026, 12, 4), date(2026, 12, 5)
SCRAPED = datetime(2026, 12, 6, 6, 17, tzinfo=UTC)


def xml(day: date) -> bytes:
    return (FIX / f"quotidien_{day:%Y%m%d}_excerpt.xml").read_bytes()


def make_zip(xml_bytes: bytes, day: date) -> bytes:
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as zf:
        zf.writestr(f"PrixCarburants_quotidien_{day:%Y%m%d}.xml", xml_bytes)
    return buf.getvalue()


def fake_feed(files: dict[date, bytes], robots: str | None = None):
    """Serve {date: xml} like donnees.roulez-eco.fr. Unknown dates get an HTML page with
    HTTP 200, exactly what the real server does for a day that isn't published."""
    calls: list[str] = []

    def handler(request: httpx.Request) -> httpx.Response:
        url = str(request.url)
        calls.append(url)
        if url.endswith("/robots.txt"):
            return httpx.Response(200, text=robots) if robots else httpx.Response(404)
        day = date(int(url[-8:-4]), int(url[-4:-2]), int(url[-2:]))
        if day in files:
            return httpx.Response(
                200, content=make_zip(files[day], day), headers={"Last-Modified": "x"}
            )
        return httpx.Response(200, text="<html>Données publiques</html>")

    return httpx.MockTransport(handler), calls


def settings(tmp_path, **fuel):
    s = load_settings(DEFAULT_CONFIG, env_path=tmp_path / "none.env")
    s.crawl = s.crawl.model_copy(
        update={"delay_seconds": 0, "jitter_seconds": 0, "backoff_base_seconds": 0}
    )
    s.fuel = s.fuel.model_copy(update={"departments": ["13"], "min_rows_first_run": 5, **fuel})
    return s


def run(s, day, tmp_path, transport, **kw):
    return run_fuel(
        s,
        day,
        data_dir=tmp_path / "data",
        reports_dir=tmp_path / "reports",
        transport=transport,
        **kw,
    )


# ---------- parsing ----------


def test_parser_rows_and_shortages():
    feed = parse_daily_xml(xml(DAY2))
    assert feed.stations == 7
    rows = {(r.station_id, r.fuel): r for r in feed.rows}
    # Ongoing temporary shortage -> a row without a price (the feed drops the <prix>).
    e10 = rows[("13122001", "E10")]
    assert e10.price is None and e10.shortage_start == "2026-12-05T17:30:30"
    # Permanent shortages (definitive) are not rows: the fuel is no longer sold there.
    assert ("13122001", "GPLc") not in rows and ("13122001", "E85") not in rows
    assert rows[("13090017", "Gazole")].price == "1.979"


def test_parser_closure_and_ended_shortage():
    doc = b"""<?xml version="1.0" encoding="ISO-8859-1"?><pdv_liste>
    <pdv id="1" latitude="4300000" longitude="500000" cp="13001" pop="A">
      <adresse>1 rue</adresse><ville>MARSEILLE</ville>
      <prix nom="Gazole" id="1" maj="2026-12-05T08:00:00" valeur="1.9"/>
      <rupture nom="E10" id="5" debut="2026-12-01T00:00:00" fin="2026-12-02T00:00:00"
        type="temporaire"/>
      <fermeture type="T" debut="2026-12-04T00:00:00" fin=""/>
    </pdv></pdv_liste>"""
    feed = parse_daily_xml(doc)
    assert [(r.fuel, r.station_closed) for r in feed.rows] == [("Gazole", True)]


# ---------- cleaning ----------


@pytest.mark.parametrize(
    "postcode,code",
    [
        ("13001", "13"),
        ("01000", "01"),
        ("20090", "2A"),  # Ajaccio
        ("20200", "2B"),  # Bastia
        ("97100", "971"),
        ("99999", None),
        ("1300", None),
        (None, None),
    ],
)
def test_department_from_postcode(postcode, code):
    assert department_code(postcode) == code


def test_departments_table_is_complete():
    table = departments()
    assert len(table) == 101 and table["13"]["region"] == "Provence-Alpes-Côte d'Azur"
    assert all(row["region"] and row["department"] for row in table.values())


def test_times_are_converted_from_paris_to_utc():
    assert parse_local_time("2026-12-05T08:30:00") == datetime(2026, 12, 5, 7, 30, tzinfo=UTC)
    assert parse_local_time("2026-07-05 08:30:00") == datetime(2026, 7, 5, 6, 30, tzinfo=UTC)
    assert parse_local_time("") is None and parse_local_time("garbage") is None


def test_small_parsers():
    assert parse_price("1.975") == Decimal("1.975") and parse_price("x") is None
    assert parse_coordinate("4329600") == 43.296 and parse_coordinate("0") is None
    assert clean_city("SAINT-DENIS-LèS-BOURG") == "Saint-Denis-Lès-Bourg"
    assert clean_city("Aix-en-Provence") == "Aix-en-Provence"
    assert display_label("Gazole", "13001", "Marseille", "13001004") == (
        "Gazole · 13001 Marseille · #13001004"
    )


def test_clean_rows_contract():
    res = clean_rows(parse_daily_xml(xml(DAY2)).rows, DAY2, SCRAPED)
    assert res.dropped == [] and res.duplicates_removed == 0
    p = {x.product_id: x for x in res.products}
    gaz = p["13090017-Gazole"]
    assert gaz.price == Decimal("1.979") and gaz.currency == "EUR" and gaz.unit == "litre"
    assert gaz.brand is None and gaz.category == "Gazole" and gaz.stock_status == "IN_STOCK"
    assert gaz.department == "Bouches-du-Rhône" and gaz.region_code == "93"
    assert gaz.title.startswith("Gazole · 13090 ") and gaz.title.endswith("#13090017")
    oos = p["13122001-E10"]
    assert oos.stock_status == StockStatus.OUT_OF_STOCK and oos.price is None
    assert oos.shortage_since == datetime(2026, 12, 5, 16, 30, 30, tzinfo=UTC)
    assert p["20000002-Gazole"].department_code == "2A"


def _product(**kw) -> FuelPrice:
    base = dict(
        product_id="1-Gazole",
        station_id="1",
        title="t",
        category="Gazole",
        price=Decimal("1.900"),
        stock_status=StockStatus.IN_STOCK,
        postcode="13001",
        city="Marseille",
        scraped_at=SCRAPED,
        run_date=DAY2,
    )
    return FuelPrice(**(base | kw))


def test_anomaly_flags(tmp_path):
    cfg = settings(tmp_path).fuel  # range 0.3-5.0, jump 20%
    oos = _product(product_id="a", price=None, stock_status=StockStatus.OUT_OF_STOCK)
    no_price = _product(product_id="b", price=None)
    huge = _product(product_id="c", price=Decimal("19.990"))
    zero = _product(product_id="d", price=Decimal("0"))
    jump = _product(product_id="e", price=Decimal("2.500"))
    small = _product(product_id="f", price=Decimal("1.950"))
    found = flag_anomalies(
        [oos, no_price, huge, zero, jump, small],
        {"e": Decimal("1.900"), "f": Decimal("1.900")},
        cfg,
    )
    assert oos.anomaly_flags == ""  # OUT_OF_STOCK legitimately has no price
    assert no_price.anomaly_flags == "missing_required:price"
    assert huge.anomaly_flags == "price_out_of_range"
    assert zero.anomaly_flags == "price_non_positive"
    assert jump.anomaly_flags == "price_jump" and small.anomaly_flags == ""
    assert len(found) == 4


# ---------- checks ----------


def test_stale_price_share_and_freshness(tmp_path):
    cfg = settings(tmp_path).fuel
    fresh = _product(price_updated_at=datetime(2026, 12, 5, 7, tzinfo=UTC))
    old = _product(price_updated_at=datetime(2026, 11, 1, 7, tzinfo=UTC))
    assert checks.stale_price_share([fresh, old, old, old], DAY2, 7) == 0.75
    assert checks.source_fresh([fresh, old], DAY2, cfg).passed
    stale = checks.source_fresh([old, old], DAY2, cfg)
    assert not stale.passed and "didn't really publish" in stale.message


def test_freshness_counts_the_paris_day_in_winter_and_summer(tmp_path):
    cfg = settings(tmp_path).fuel
    # 00:01 in Paris is still the previous day in UTC: 23:01 in winter, 22:01 in summer.
    winter = _product(price_updated_at=datetime(2026, 12, 19, 23, 1, tzinfo=UTC))
    summer = _product(price_updated_at=datetime(2026, 7, 4, 22, 1, tzinfo=UTC))
    assert checks.source_fresh([winter], date(2026, 12, 20), cfg).passed
    assert checks.source_fresh([summer], date(2026, 7, 5), cfg).passed
    # 23:59 Paris the evening before belongs to the previous day's file.
    late = _product(price_updated_at=datetime(2026, 12, 19, 22, 59, tzinfo=UTC))
    assert not checks.source_fresh([late], date(2026, 12, 20), cfg).passed


def test_price_validity_catches_format_change(tmp_path):
    cfg = settings(tmp_path).fuel
    # e.g. the publisher switching to prices in thousandths (1975 instead of 1.975)
    bad = [_product(price=Decimal("1975")) for _ in range(5)] + [_product()]
    assert not checks.price_validity(bad, cfg).passed
    assert checks.price_validity([_product()] * 200 + [bad[0]], cfg).passed  # 0.5% < 1%


def test_change_precision_is_configurable():
    def snap(price):
        return pd.DataFrame(
            {
                "product_id": ["1"],
                "title": ["t"],
                "price": [price],
                "stock_status": ["IN_STOCK"],
                "run_date": [pd.Timestamp(DAY2)],
            }
        )

    prev, curr = snap(1.995), snap(1.999)
    assert compute_changes(prev, curr).empty  # books precision: 2 decimals
    assert compute_changes(prev, curr, price_decimals=3)["change_type"].tolist() == ["PRICE_CHANGE"]


# ---------- fetch ----------


def test_unpack_rejects_html_and_wrong_day():
    with pytest.raises(SourceUnavailable, match="not a ZIP"):
        unpack(b"<html>", DAY2)
    with pytest.raises(SourceUnavailable, match="expected PrixCarburants_quotidien_20261205"):
        unpack(make_zip(xml(DAY1), DAY1), DAY2)
    name, data = unpack(make_zip(xml(DAY2), DAY2), DAY2)
    assert name.endswith("20261205.xml") and data == xml(DAY2)


def test_robots_disallow_blocks_download(tmp_path):
    transport, calls = fake_feed({DAY2: xml(DAY2)}, robots="User-agent: *\nDisallow: /")
    res = run(settings(tmp_path), DAY2, tmp_path, transport)
    check = res.report.checks[0]
    assert res.report.status == "FAIL"  # a robots block is a rule, never just "skipped"
    assert check.name == "robots_txt" and "robots.txt disallows" in check.message
    assert len(calls) == 1  # only robots.txt was fetched


# ---------- pipeline ----------


def test_two_days_real_changes(tmp_path):
    s = settings(tmp_path)
    transport, _ = fake_feed({DAY1: xml(DAY1), DAY2: xml(DAY2)})
    first = run(s, DAY1, tmp_path, transport)
    assert first.report.status == "PASS" and first.report.prev_run_date is None
    second = run(s, DAY2, tmp_path, transport)
    r = second.report
    assert r.status == "PASS" and r.prev_run_date == DAY1
    # 13090017: 3 fuels changed; 13122001: Gazole changed, E10 ran out; 13090018: 3 new fuels.
    assert r.changes_by_type == {"PRICE_CHANGE": 4, "OUT_OF_STOCK": 1, "NEW": 3}
    assert r.rows_clean == 19 and r.rows_in_scope == 10  # all France vs department 13
    assert r.source["file_name"] == "PrixCarburants_quotidien_20261205.xml"
    assert r.source["licence"].startswith("Licence Ouverte")

    data = tmp_path / "data"
    latest = pd.read_csv(data / "latest.csv", encoding="utf-8-sig", dtype=str)
    assert list(latest.columns) == FUEL_COLUMNS and set(latest["department_code"]) == {"13"}
    assert latest.set_index("product_id").loc["13122001-E10", "stock_status"] == "OUT_OF_STOCK"
    changes = pd.read_csv(data / "changes_latest.csv", encoding="utf-8-sig", dtype=str)
    gazole = changes.set_index("product_id").loc["13090017-Gazole"]
    assert (gazole["old_price"], gazole["new_price"], gazole["pct_change"]) == (
        "1.954",
        "1.979",
        "1.28",
    )
    # Read every day's file (glob *.parquet: the folder also holds index.json).
    hist = pd.concat(pd.read_parquet(f) for f in sorted((data / "history").glob("*.parquet")))
    assert list(pd.read_parquet(data / "history" / "2026-12-05.parquet").columns) == (
        HISTORY_COLUMNS
    )
    assert hist.groupby("run_date").size().tolist() == [7, 10]
    summary = pd.read_csv(data / "summary_latest.csv", encoding="utf-8-sig", dtype=str)
    assert {"13", "34", "2A", "2B"} <= set(summary["department_code"])  # all of France
    log = read_run_log(tmp_path / "reports" / "run_log.csv")
    assert [(x["run_date"], x["status"], x["PRICE_CHANGE"]) for x in log] == [
        ("2026-12-04", "PASS", 0),
        ("2026-12-05", "PASS", 4),
    ]
    md = (tmp_path / "reports" / "latest.md").read_text(encoding="utf-8-sig")
    assert "Licence Ouverte" in md and "last updated by the publisher" in md


def test_back_in_stock_and_removed(tmp_path):
    # Day 3 republishes day 1's content: E10 comes back, the new station disappears.
    s = settings(tmp_path, min_updated_share=0)
    day3 = date(2026, 12, 6)
    transport, _ = fake_feed({DAY1: xml(DAY1), DAY2: xml(DAY2), day3: xml(DAY1)})
    for day in (DAY1, DAY2):
        run(s, day, tmp_path, transport)
    r = run(s, day3, tmp_path, transport).report
    assert r.changes_by_type == {"PRICE_CHANGE": 4, "BACK_IN_STOCK": 1, "REMOVED": 3}
    changes = pd.read_csv(tmp_path / "data" / "changes_latest.csv", encoding="utf-8-sig")
    removed = changes[changes["change_type"] == "REMOVED"]
    assert removed["department"].eq("Bouches-du-Rhône").all()  # filled for removed rows too
    assert removed["title"].str.contains("#13090018").all()


def test_unpublished_day_is_skipped_without_touching_data(tmp_path):
    s = settings(tmp_path)
    transport, _ = fake_feed({DAY1: xml(DAY1)})
    run(s, DAY1, tmp_path, transport)
    before = (tmp_path / "data" / "latest.csv").read_bytes()
    r = run(s, DAY2, tmp_path, transport).report
    assert r.status == "SKIPPED" and exit_code(r) == EXIT_SOURCE_UNAVAILABLE
    assert (tmp_path / "data" / "latest.csv").read_bytes() == before
    assert history_dates(tmp_path / "data") == [DAY1]
    report = json.loads((tmp_path / "reports" / "latest.json").read_text(encoding="utf-8"))
    assert report["run_date"] == "2026-12-05" and report["status"] == "SKIPPED"
    last = read_run_log(tmp_path / "reports" / "run_log.csv")[-1]
    assert (last["status"], last["failed_checks"]) == ("SKIPPED", "source_published")
    md = (tmp_path / "reports" / "latest.md").read_text(encoding="utf-8-sig")
    assert "⚠️ SKIPPED" in md


def test_quality_failure_exit_code_and_data_unchanged(tmp_path):
    s = settings(tmp_path)
    broken = xml(DAY2).replace(b'valeur="1.', b'valeur="1')  # 1.979 -> 1979: format change
    transport, _ = fake_feed({DAY1: xml(DAY1), DAY2: broken})
    run(s, DAY1, tmp_path, transport)
    r = run(s, DAY2, tmp_path, transport).report
    assert exit_code(r) == EXIT_QUALITY_FAILED
    assert [c.name for c in r.checks if not c.passed] == ["price_validity"]
    assert history_dates(tmp_path / "data") == [DAY1]


def test_rerunning_an_older_day_keeps_newest_latest(tmp_path):
    s = settings(tmp_path)
    transport, _ = fake_feed({DAY1: xml(DAY1), DAY2: xml(DAY2)})
    for day in (DAY1, DAY2, DAY1):
        run(s, day, tmp_path, transport)
    latest = pd.read_csv(tmp_path / "data" / "latest.csv", encoding="utf-8-sig", dtype=str)
    assert set(latest["run_date"]) == {"2026-12-05"}
    report = json.loads((tmp_path / "reports" / "latest.json").read_text(encoding="utf-8"))
    assert report["run_date"] == "2026-12-05"


def test_dry_run_writes_nothing(tmp_path):
    transport, _ = fake_feed({DAY2: xml(DAY2)})
    res = run(settings(tmp_path), DAY2, tmp_path, transport, dry_run=True)
    assert res.report.status == "PASS" and res.snapshot is not None
    assert not (tmp_path / "data").exists() and not (tmp_path / "reports").exists()


def test_daily_backfills_then_catches_up(tmp_path):
    s = settings(tmp_path, initial_backfill_days=3, catch_up_days=2, min_updated_share=0)
    data = tmp_path / "data"
    today = date(2026, 12, 7)  # newest file = 12-06
    todo, skipped = dates_to_run(s, data, today)
    assert todo == [date(2026, 12, 4), date(2026, 12, 5), date(2026, 12, 6)] and skipped == []

    # 12-06 isn't published yet: backfill keeps going, that day FAILs and is retried later.
    transport, _ = fake_feed({DAY1: xml(DAY1), DAY2: xml(DAY2)})
    res = run_daily(
        s, data_dir=data, reports_dir=tmp_path / "reports", today=today, transport=transport
    )
    assert [r.report.status for r in res.runs] == ["PASS", "PASS", "SKIPPED"]
    todo, skipped = dates_to_run(s, data, today)
    assert todo == [date(2026, 12, 6)] and skipped == [DAY2]

    # The manifest lists only the days actually in history (the SKIPPED day has no file).
    index = json.loads((data / "history" / "index.json").read_text(encoding="utf-8"))
    assert [f["date"] for f in index["files"]] == ["2026-12-04", "2026-12-05"]

    # An "already up to date" morning runs no date at all, but still rewrites the manifest.
    (data / "history" / "index.json").unlink()
    up_to_date = run_daily(
        s,
        data_dir=data,
        reports_dir=tmp_path / "reports",
        today=DAY2 + timedelta(days=1),
        transport=transport,
    )
    assert up_to_date.runs == []
    assert json.loads((data / "history" / "index.json").read_text(encoding="utf-8"))["count"] == 2


# ---------- Google Sheets (fake client, no network) ----------


def test_sheets_fuel_tabs_with_attribution(tmp_path):
    from test_sheets import FakeClient

    from scraper.fuel.sheets import export_fuel_to_sheets

    s = settings(tmp_path)
    transport, _ = fake_feed({DAY1: xml(DAY1), DAY2: xml(DAY2)})
    for day in (DAY1, DAY2):
        run(s, day, tmp_path, transport)
    client = FakeClient()
    client.sheet.add_worksheet("latest", 1, 1)  # a books tab: must be left alone
    export_fuel_to_sheets(
        tmp_path / "data",
        tmp_path / "reports",
        s,
        client=client,
        env={"GOOGLE_SHEET_ID": "abc"},
        now=SCRAPED,
    )
    tabs = client.sheet.tabs
    assert set(tabs) == {"latest", "fuel_latest", "fuel_changes", "fuel_source"}
    assert tabs["latest"].values == []
    assert tabs["fuel_latest"].values[0] == FUEL_COLUMNS and len(tabs["fuel_latest"].values) == 11
    assert len(tabs["fuel_changes"].values) == 1 + 8
    source = dict(tabs["fuel_source"].values[1:])
    assert source["licence"].startswith("Licence Ouverte")
    assert source["file_last_updated_by_publisher"] == "x"  # the HTTP Last-Modified header
    assert "last updated by the publisher" in source["attribution"]


def test_cli_dry_run_and_exit_code(tmp_path, monkeypatch):
    import scraper.fuel.fetch as fetch
    from scraper.__main__ import main

    transport, _ = fake_feed({})  # nothing published
    real = fetch.fetch_daily
    monkeypatch.setattr(
        "scraper.fuel.pipeline.fetch_daily", lambda st, day, _t=None: real(st, day, transport)
    )
    code = main(
        [
            "fuel",
            "run",
            "--date",
            "2026-12-05",
            "--dry-run",
            "--out",
            str(tmp_path / "d"),
            "--reports",
            str(tmp_path / "r"),
        ]
    )
    assert code == EXIT_SOURCE_UNAVAILABLE and not (tmp_path / "d").exists()


def test_cli_daily_up_to_date_and_failing_day(tmp_path, monkeypatch):
    from scraper.__main__ import main

    transport, _ = fake_feed({DAY1: xml(DAY1)})  # DAY2 not published
    real_run_daily = __import__("scraper.fuel.pipeline", fromlist=["run_daily"]).run_daily

    def fake_daily(st, **kw):
        st.fuel = st.fuel.model_copy(
            update={"departments": ["13"], "min_rows_first_run": 5, "initial_backfill_days": 2}
        )
        st.crawl = st.crawl.model_copy(update={"delay_seconds": 0, "jitter_seconds": 0})
        return real_run_daily(st, today=date(2026, 12, 6), transport=transport, **kw)

    monkeypatch.setattr("scraper.fuel.pipeline.run_daily", fake_daily)
    args = ["fuel", "daily", "--out", str(tmp_path / "d"), "--reports", str(tmp_path / "r")]
    # 12-04 PASS, 12-05 not published: SKIPPED, newest data 2 days old -> still green.
    assert main(args) == 0
    assert history_dates(tmp_path / "d") == [DAY1]


# ---------- skipped days vs stale data (exit codes + GitHub annotations) ----------


def _skipped_then(tmp_path, today):
    """History holds DAY1 only; DAY2 wasn't published. Return outcome() for `today`."""
    s = settings(tmp_path)
    transport, _ = fake_feed({DAY1: xml(DAY1)})
    run(s, DAY1, tmp_path, transport)
    skipped = run(s, DAY2, tmp_path, transport).report
    return outcome([skipped], tmp_path / "data", today, s.fuel.max_data_age_days)


def test_one_missing_day_is_a_warning_not_a_failure(tmp_path, monkeypatch, capsys):
    monkeypatch.setenv("GITHUB_ACTIONS", "true")
    assert _skipped_then(tmp_path, date(2026, 12, 6)) == 0  # newest data 2 days old: OK
    out = capsys.readouterr().out
    assert "::warning title=Fuel day skipped::2026-12-05" in out and "::error" not in out


def test_two_missing_days_turn_the_job_red(tmp_path, monkeypatch, capsys):
    monkeypatch.setenv("GITHUB_ACTIONS", "true")
    assert _skipped_then(tmp_path, date(2026, 12, 7)) == EXIT_SOURCE_UNAVAILABLE  # 3 days old
    assert "::error title=Fuel data stale::" in capsys.readouterr().out


def test_no_data_at_all_is_red(tmp_path):
    assert outcome([], tmp_path / "nothing", date(2026, 12, 6), 2) == EXIT_SOURCE_UNAVAILABLE


def test_quality_failure_is_red_even_with_fresh_data(tmp_path, monkeypatch, capsys):
    monkeypatch.delenv("GITHUB_ACTIONS", raising=False)  # no annotations outside Actions
    s = settings(tmp_path)
    broken = xml(DAY2).replace(b'valeur="1.', b'valeur="1')
    transport, _ = fake_feed({DAY1: xml(DAY1), DAY2: broken})
    run(s, DAY1, tmp_path, transport)
    failed = run(s, DAY2, tmp_path, transport).report
    assert failed.status == "FAIL"
    assert outcome([failed], tmp_path / "data", date(2026, 12, 5), 2) == EXIT_QUALITY_FAILED
    assert "::" not in capsys.readouterr().out


def test_stale_republication_is_skipped_not_failed(tmp_path):
    # The server republishes an old file under a new date: nothing updated that day.
    s = settings(tmp_path)
    transport, _ = fake_feed({DAY1: xml(DAY1), date(2026, 12, 20): xml(DAY1)})
    run(s, DAY1, tmp_path, transport)
    r = run(s, date(2026, 12, 20), tmp_path, transport).report
    assert r.status == "SKIPPED" and [c.name for c in r.checks if not c.passed] == ["source_fresh"]


def _feed_xml(stamps: list[str]) -> bytes:
    """A daily file with one station + Gazole price per Paris-time timestamp."""
    stations = "".join(
        f'<pdv id="13001{i:03}" latitude="4329600" longitude="537000" cp="13001" pop="R">'
        f"<adresse>{i} rue</adresse><ville>MARSEILLE</ville>"
        f'<prix nom="Gazole" id="1" maj="{stamp}" valeur="1.900"/></pdv>'
        for i, stamp in enumerate(stamps)
    )
    head = '<?xml version="1.0" encoding="ISO-8859-1"?>'
    return f"{head}<pdv_liste>{stations}</pdv_liste>".encode("latin-1")


SATURDAY, SUNDAY = date(2026, 12, 19), date(2026, 12, 20)
SATURDAY_XML = _feed_xml(["2026-12-19T23:59:00"] * 20 + ["2026-12-18T09:00:00"] * 80)
# Quiet Sunday: 4 daytime updates (4%, under the 5% floor) + 12 automatic ones at 00:01.
SUNDAY_XML = _feed_xml(
    ["2026-12-20T10:00:00"] * 4 + ["2026-12-20T00:01:00"] * 12 + ["2026-12-18T09:00:00"] * 84
)


def _sunday_status(tmp_path, sunday_xml):
    transport, _ = fake_feed({SATURDAY: SATURDAY_XML, SUNDAY: sunday_xml})
    s = settings(tmp_path)
    assert run(s, SATURDAY, tmp_path, transport).report.status == "PASS"
    return run(s, SUNDAY, tmp_path, transport).report


def test_quiet_real_sunday_passes(tmp_path):
    r = _sunday_status(tmp_path, SUNDAY_XML)
    fresh = next(c for c in r.checks if c.name == "source_fresh")
    assert r.status == "PASS" and fresh.details["updated_on_run_date"] == 16
    assert history_dates(tmp_path / "data") == [SATURDAY, SUNDAY]


def test_saturday_file_republished_as_sunday_is_skipped(tmp_path):
    # The hardest stale case: only one day old, with updates up to 23:59 the evening before.
    r = _sunday_status(tmp_path, SATURDAY_XML)
    fresh = next(c for c in r.checks if c.name == "source_fresh")
    assert r.status == "SKIPPED" and fresh.details["updated_on_run_date"] == 0
    assert [c.name for c in r.checks if not c.passed] == ["source_fresh"]
    assert history_dates(tmp_path / "data") == [SATURDAY]


def test_skipped_sunday_is_reprocessed_by_a_later_daily_run(tmp_path):
    # The real 2026-12-20 case: skipped on Monday, picked up by Tuesday's run, before Monday.
    assert _sunday_status(tmp_path, SATURDAY_XML).status == "SKIPPED"
    monday = date(2026, 12, 21)
    monday_xml = _feed_xml(["2026-12-21T09:00:00"] * 100)
    transport, _ = fake_feed({SUNDAY: SUNDAY_XML, monday: monday_xml})
    res = run_daily(
        settings(tmp_path),
        data_dir=tmp_path / "data",
        reports_dir=tmp_path / "reports",
        today=date(2026, 12, 22),
        transport=transport,
    )
    done = [(r.report.run_date, r.report.status) for r in res.runs]
    # catch_up_days=3 -> the window is 12-19..12-21, and 12-19 is already in history.
    assert done == [(SUNDAY, "PASS"), (monday, "PASS")]


# ---------- history manifest (data/fuel/history/index.json) ----------


def test_history_index_lists_files_dates_and_rows(tmp_path):
    s = settings(tmp_path)
    transport, _ = fake_feed({DAY1: xml(DAY1), DAY2: xml(DAY2)})
    run(s, DAY1, tmp_path, transport)
    run(s, DAY2, tmp_path, transport)
    folder = tmp_path / "data" / "history"
    raw = (folder / "index.json").read_bytes()
    assert not raw.startswith(b"\xef\xbb\xbf")  # JSON: never a BOM
    index = json.loads(raw)
    assert index["version"] == 1 and index["count"] == 2
    assert (index["first_date"], index["last_date"]) == ("2026-12-04", "2026-12-05")
    assert [(f["date"], f["file"], f["rows"]) for f in index["files"]] == [
        ("2026-12-04", "2026-12-04.parquet", 7),
        ("2026-12-05", "2026-12-05.parquet", 10),
    ]
    assert index["total_rows"] == 17
    assert index["generated_at"].endswith("Z")
    for f in index["files"]:  # every listed file exists, with the stated size and row count
        path = folder / f["file"]
        assert path.stat().st_size == f["bytes"] and len(pd.read_parquet(path)) == f["rows"]
    # The manifest is enough to read all history without listing the folder (the dashboard's
    # situation on raw.githubusercontent.com).
    hist = pd.concat(pd.read_parquet(folder / f["file"]) for f in index["files"])
    assert len(hist) == index["total_rows"]


def test_history_index_is_rewritten_after_a_failed_run(tmp_path):
    s = settings(tmp_path)
    transport, _ = fake_feed({DAY1: xml(DAY1)})  # DAY2 not published -> SKIPPED
    run(s, DAY1, tmp_path, transport)
    index_path = tmp_path / "data" / "history" / "index.json"
    index_path.write_text("stale", encoding="utf-8")
    res = run(s, DAY2, tmp_path, transport)
    assert res.report.status == "SKIPPED"
    index = json.loads(index_path.read_text(encoding="utf-8"))  # rewritten, valid again
    assert [f["date"] for f in index["files"]] == ["2026-12-04"]


def test_history_index_on_empty_history(tmp_path):
    from scraper.fuel.storage import write_history_index

    index = json.loads(write_history_index(tmp_path).read_text(encoding="utf-8"))
    assert index["count"] == 0 and index["files"] == [] and index["first_date"] is None
