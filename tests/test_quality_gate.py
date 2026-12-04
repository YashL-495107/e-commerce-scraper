import pytest

from scraper.quality_gate import check_row_count

CFG = dict(min_rows_first_run=50, max_drop_pct=30, trailing_runs=7)


def test_first_run_uses_minimum():
    ok = check_row_count(300, [], **CFG)
    assert ok.passed and ok.details["mode"] == "first_run"
    bad = check_row_count(49, [], **CFG)
    assert not bad.passed and "too few rows" in bad.message


def test_first_run_with_zero_rows_fails_even_if_minimum_is_zero():
    assert not check_row_count(0, [], **{**CFG, "min_rows_first_run": 0}).passed


@pytest.mark.parametrize(
    "previous, rows, passed",
    [
        ([300], 210, True),  # exactly 30% below the one previous run -> allowed
        ([300], 209, False),  # just over 30% below -> fails
        ([300, 200], 175, True),  # short history: average of 2 runs = 250, min 175
        ([300, 200], 174, False),
    ],
)
def test_short_history_uses_whatever_runs_exist(previous, rows, passed):
    r = check_row_count(rows, previous, **CFG)
    assert r.passed is passed
    assert r.details["mode"] == "short_history"
    assert r.details["runs_compared"] == len(previous)


def test_full_history_uses_only_last_7_runs():
    # Old runs of 1000 rows must not count; last 7 average 300 -> minimum 210.
    previous = [1000, 1000, 1000] + [300] * 7
    r = check_row_count(220, previous, **CFG)
    assert r.passed and r.details["mode"] == "trailing_average"
    assert r.details["trailing_average"] == 300
    fail = check_row_count(200, previous, **CFG)
    assert not fail.passed and "rows dropped 33.3%" in fail.message


def test_zero_rows_always_fail_with_history():
    assert not check_row_count(0, [0, 0], **CFG).passed
