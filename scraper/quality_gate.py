"""Row-count quality gate: fail loudly if a run returns far fewer rows than usual.

- First ever run (no history): compare against a fixed minimum (quality.min_rows_first_run).
- Fewer than `trailing_runs` previous runs: average however many exist.
- Otherwise: average of the last `trailing_runs` runs.
A run fails if its clean rows fall more than `max_drop_pct` below that average.
"""

from __future__ import annotations

from scraper.validation import CheckResult

NAME = "row_count"


def check_row_count(
    current_rows: int,
    previous_counts: list[int],
    *,
    min_rows_first_run: int,
    max_drop_pct: float,
    trailing_runs: int,
) -> CheckResult:
    if not previous_counts:
        passed = current_rows >= max(min_rows_first_run, 1)
        return CheckResult(
            name=NAME,
            passed=passed,
            message=(
                f"first run: {current_rows} rows vs minimum {min_rows_first_run}"
                + ("" if passed else " — too few rows")
            ),
            details={"mode": "first_run", "rows": current_rows, "minimum": min_rows_first_run},
        )

    window = previous_counts[-trailing_runs:]
    average = sum(window) / len(window)
    threshold = average * (1 - max_drop_pct / 100)
    passed = current_rows >= threshold and current_rows > 0
    drop_pct = (1 - current_rows / average) * 100 if average else 0.0
    return CheckResult(
        name=NAME,
        passed=passed,
        message=(
            f"{current_rows} rows vs trailing average {average:.1f} over {len(window)} run(s) "
            f"(minimum allowed {threshold:.1f}, max drop {max_drop_pct:g}%)"
            + ("" if passed else f" — rows dropped {drop_pct:.1f}%")
        ),
        details={
            "mode": "trailing_average" if len(window) >= trailing_runs else "short_history",
            "rows": current_rows,
            "runs_compared": len(window),
            "trailing_average": round(average, 2),
            "minimum_allowed": round(threshold, 2),
        },
    )
