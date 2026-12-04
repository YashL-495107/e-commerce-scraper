import json
from datetime import date

from conftest import NOW

from scraper.cleaning import clean_records, flag_anomalies
from scraper.models import RawProduct
from scraper.report import write_report
from scraper.validation import CheckResult, QualityReport, fill_report, null_rates

RUN = date(2026, 12, 4)


def _raws():
    base = dict(scraped_at=NOW, stock="In stock (9 available)", rating="Two")
    return [
        RawProduct(url="u1", product_id="a", title="A", price="£5.00", **base),
        RawProduct(url="u2", product_id="b", title="B", price=None, **base),
        RawProduct(url="u3", product_id="b", title="B", price="£1.00", **base),
        RawProduct(url="u4", product_id=None, title="C", price="£1.00", **base),
    ]


def _report():
    res = clean_records(_raws(), RUN, {"£": "GBP"}, 5)
    anomalies = flag_anomalies(res.products, {}, 50)
    report = QualityReport(run_date=RUN, started_at=NOW)
    return fill_report(
        report,
        rows_scraped=4,
        products=res.products,
        dropped=res.dropped,
        duplicates_removed=res.duplicates_removed,
        anomalies=anomalies,
    )


def test_report_numbers():
    r = _report()
    assert (r.rows_scraped, r.rows_clean, r.rows_dropped, r.duplicates_removed) == (4, 2, 1, 1)
    assert r.dropped_by_reason == {"missing_identity_field:product_id": 1}
    assert r.null_rate["price"] == 0.5
    assert r.null_rate["brand"] == 1.0  # site never shows a brand
    assert r.anomalies_by_flag == {"missing_required:price": 1, "missing_required:currency": 1}
    assert r.status == "PASS"


def test_failed_check_flips_status():
    r = _report()
    r.add_check(CheckResult(name="x", passed=False, message="boom"))
    assert r.status == "FAIL" and not r.passed


def test_null_rates_empty():
    assert all(v == 1.0 for v in null_rates([]).values())


def test_write_report_files(tmp_path):
    path = write_report(_report(), tmp_path)
    assert path.name == "run_2026-12-04.json"
    for name in ("run_2026-12-04.md", "latest.json", "latest.md"):
        assert (tmp_path / name).exists()
    data = json.loads((tmp_path / "latest.json").read_text(encoding="utf-8"))
    assert data["rows_clean"] == 2 and data["simulated"] is False


def test_simulated_report_is_labelled(tmp_path):
    r = _report()
    r.simulated = True
    path = write_report(r, tmp_path)
    assert "SIMULATED" in path.name
    assert "SIMULATED DATA" in (tmp_path / "latest_SIMULATED.md").read_text(encoding="utf-8-sig")
    assert not (tmp_path / "latest.md").exists()  # never masquerades as the real latest
