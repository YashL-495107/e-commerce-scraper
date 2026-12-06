"""Demo replay: simulated data must be labelled everywhere and never touch real folders."""

import json
import re
from datetime import date

import pandas as pd
import pytest
from conftest import FIXTURES

from scraper.config import DEFAULT_CONFIG, PROJECT_ROOT, load_settings
from scraper.demo_replay import ProtectedPathError, run_replay
from scraper.history import load_history

SOURCE = FIXTURES / "snapshot_day1.csv"  # 8 products is enough for the mechanics
END = date(2026, 12, 4)


@pytest.fixture
def settings(tmp_path):
    s = load_settings(DEFAULT_CONFIG, env_path=tmp_path / "none.env")
    s.quality = s.quality.model_copy(update={"min_rows_first_run": 1})
    return s


def _replay(settings, out, seed=42):
    return run_replay(settings, SOURCE, out, days=5, seed=seed, end_date=END)


def test_every_output_is_labelled_simulated(settings, tmp_path):
    out = tmp_path / "sim"
    res = _replay(settings, out)
    files = sorted(p.name for p in out.rglob("*") if p.is_file())
    assert files and all("SIMULATED" in f for f in files)  # no exceptions
    assert res.history["is_simulated"].all()
    assert pd.read_csv(out / "latest_SIMULATED.csv")["is_simulated"].all()
    assert pd.read_csv(out / "changes_all_days_SIMULATED.csv")["is_simulated"].all()
    for report in (out / "reports").glob("*.json"):
        assert json.loads(report.read_text(encoding="utf-8"))["simulated"] is True
    for md in (out / "reports").glob("*.md"):
        assert md.read_text(encoding="utf-8-sig").startswith("> **SIMULATED DATA**")


def test_dates_end_today_and_never_in_future(settings, tmp_path):
    res = _replay(settings, tmp_path / "sim")
    reports = sorted((tmp_path / "sim" / "reports").glob("run_2026-*_SIMULATED.json"))
    assert reports[0].name == "run_2026-11-29_SIMULATED.json"
    assert reports[-1].name == "run_2026-12-04_SIMULATED.json" and len(reports) == 6
    dates = sorted(res.history["run_date"].dt.date.unique())
    assert dates[0] == date(2026, 11, 29) and dates[-1] == END
    assert len(dates) == 5  # 6 simulated days minus the FAIL day (never appended)


def test_replay_produces_a_realistic_diff(settings, tmp_path):
    res = _replay(settings, tmp_path / "sim")
    types = set(res.all_changes["change_type"])
    assert {"PRICE_CHANGE", "REMOVED", "NEW"} <= types
    jumps = res.all_changes[res.all_changes["pct_change"].abs() > 50]
    assert not jumps.empty  # the >50% anomaly case is demonstrated


def test_same_seed_same_output(settings, tmp_path):
    a = _replay(settings, tmp_path / "a", seed=7).all_changes
    b = _replay(settings, tmp_path / "b", seed=7).all_changes
    pd.testing.assert_frame_equal(a, b)


@pytest.mark.parametrize("folder", ["data", "reports", "data/sub"])
def test_refuses_to_write_into_real_folders(settings, folder):
    with pytest.raises(ProtectedPathError):
        run_replay(settings, SOURCE, PROJECT_ROOT / folder, days=1, end_date=END)


def test_source_data_is_not_modified(settings, tmp_path):
    before = SOURCE.read_bytes()
    _replay(settings, tmp_path / "sim")
    assert SOURCE.read_bytes() == before
    assert load_history(tmp_path).empty  # nothing written outside the out folder


def _report(out, day):
    return json.loads((out / "reports" / f"run_{day}_SIMULATED.json").read_text(encoding="utf-8"))


def test_simulated_reports_have_the_same_checks_as_real_ones(settings, tmp_path):
    out = tmp_path / "sim"
    _replay(settings, out)
    for path in (out / "reports").glob("run_*_SIMULATED.json"):
        checks = json.loads(path.read_text(encoding="utf-8"))["checks"]
        assert [c["name"] for c in checks] == ["selector_health", "row_count"]


def test_fail_day_follows_the_real_failure_rules(settings, tmp_path):
    out = tmp_path / "sim"
    res = _replay(settings, out)  # default fail_day=3 -> 2026-12-02
    assert res.failed_dates == [date(2026, 12, 2)]

    fail = _report(out, "2026-12-02")
    assert fail["status"] == "FAIL" and fail["simulated"] is True
    health = fail["checks"][0]
    assert health["name"] == "selector_health" and not health["passed"]
    assert health["details"]["broken"] == ["price"]
    assert re.search(
        r"price \(detail\.price = 'div\.product_main p\.price_color'\) empty in \d+% of \d+ rows",
        health["message"],
    )
    # ~80% of rows (7 rows here after a delisting -> 6/7); the real 300 rows give exactly 80%
    assert 0.75 <= health["details"]["empty_ratio"]["price"] <= 0.9
    md = (out / "reports" / "run_2026-12-02_SIMULATED.md").read_text(encoding="utf-8-sig")
    assert md.startswith("> **SIMULATED DATA**") and "FAIL" in md

    # Not appended: history skips the fail day, and the next day compares with the day before.
    assert pd.Timestamp("2026-12-02") not in set(res.history["run_date"])
    assert _report(out, "2026-12-03")["prev_run_date"] == "2026-12-01"
    assert "2026-12-02" not in set(res.all_changes["run_date"])

    # Simulated run log: same columns as the real one, FAIL row labelled SIMULATED.
    from scraper.runlog import RUN_LOG_COLUMNS, read_run_log

    rows = read_run_log(out / "reports" / "run_log_SIMULATED.csv")
    assert list(rows[0]) == RUN_LOG_COLUMNS and len(rows) == 6
    assert [r["status"] for r in rows] == ["PASS", "PASS", "PASS", "FAIL", "PASS", "PASS"]
    assert rows[3]["failed_checks"] == "selector_health"
    assert rows[3]["error_message"].startswith("[SIMULATED] selector_health: site layout")
    assert all(r["error_message"] == "" for r in rows if r["status"] == "PASS")


def test_fail_on_last_day_keeps_last_good_latest(settings, tmp_path):
    out = tmp_path / "sim"
    res = run_replay(settings, SOURCE, out, days=5, seed=42, end_date=END, fail_day=5)
    latest = pd.read_csv(out / "latest_SIMULATED.csv")
    assert set(latest["run_date"]) == {"2026-12-03"}  # day 4 = last good day
    assert res.failed_dates == [END]


def test_no_fail_day_option(settings, tmp_path):
    res = run_replay(settings, SOURCE, tmp_path / "sim", days=5, end_date=END, fail_day=None)
    assert res.failed_dates == [] and res.history["run_date"].nunique() == 6


def test_regenerating_removes_stale_simulated_files(settings, tmp_path):
    out = tmp_path / "sim"
    run_replay(settings, SOURCE, out, days=5, end_date=date(2026, 12, 1))
    _replay(settings, out)  # dates move forward; old 2026-11-26 files must go
    names = {p.name for p in (out / "reports").iterdir()}
    assert "run_2026-11-26_SIMULATED.json" not in names
    assert (
        len(
            read_rows := (out / "reports" / "run_log_SIMULATED.csv")
            .read_text(encoding="utf-8-sig")
            .splitlines()
        )
        == 7
    )  # header + 6, not 13
    assert read_rows[0].startswith("run_date,")
