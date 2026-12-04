"""Demo replay: simulated data must be labelled everywhere and never touch real folders."""

import json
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
    dates = sorted(res.history["run_date"].dt.date.unique())
    assert dates[0] == date(2026, 11, 29) and dates[-1] == END and len(dates) == 6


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
