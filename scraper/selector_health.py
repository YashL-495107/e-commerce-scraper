"""Detect a site layout change: key fields empty for most rows means a selector broke.

The failure message names the exact selectors.yaml key and CSS, so the fix is obvious:
    "price (detail.price = 'div.product_main p.price_color') empty in 100% of 300 rows"
"""

from __future__ import annotations

from scraper.models import RawProduct
from scraper.parsers import Selectors
from scraper.validation import CheckResult

NAME = "selector_health"


def _describe(field: str, sel: Selectors) -> str:
    detail = sel.get("detail", {})
    labels = detail.get("info_table_labels", {})
    if field in labels:
        return (
            f"detail.info_table_labels.{field} = {labels[field]!r} "
            f"in rows of {detail.get('info_table_row')!r}"
        )
    spec = detail.get(field)
    css = spec["css"] if isinstance(spec, dict) else spec
    return f"detail.{field} = {css!r}"


def check_selectors(
    raws: list[RawProduct],
    sel: Selectors,
    *,
    pages_fetched: int,
    urls_found: int,
    max_empty_ratio: float,
) -> CheckResult:
    if pages_fetched > 0 and urls_found == 0:
        listing = sel["listing"]
        return CheckResult(
            name=NAME,
            passed=False,
            message=(
                f"{pages_fetched} listing page(s) loaded but no product links found — check "
                f"listing.product_card = {listing['product_card']!r} and "
                f"listing.product_link = {listing['product_link']['css']!r}"
            ),
            details={"broken": ["listing.product_card", "listing.product_link"]},
        )
    if not raws:
        return CheckResult(
            name=NAME,
            passed=True,
            message="no product pages parsed; nothing to check",
            details={"empty_ratio": {}},
        )

    n = len(raws)
    ratios = {f: round(sum(getattr(r, f) is None for r in raws) / n, 4) for f in sel["key_fields"]}
    broken = {f: r for f, r in ratios.items() if r > max_empty_ratio}
    if not broken:
        return CheckResult(
            name=NAME,
            passed=True,
            message=f"all key fields filled (checked {', '.join(ratios)} on {n} rows)",
            details={"empty_ratio": ratios},
        )
    parts = [f"{f} ({_describe(f, sel)}) empty in {r:.0%} of {n} rows" for f, r in broken.items()]
    return CheckResult(
        name=NAME,
        passed=False,
        message="site layout probably changed — broken selectors: " + "; ".join(parts),
        details={"empty_ratio": ratios, "broken": sorted(broken)},
    )
