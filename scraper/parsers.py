"""Turn HTML into RawProduct records, using selectors from selectors.yaml only.

Parsers do no cleaning: they return text as found (stripped of surrounding whitespace),
so a bug in cleaning can never hide what the page actually said.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Any
from urllib.parse import urljoin

import yaml
from selectolax.lexbor import LexborHTMLParser as HTMLParser
from selectolax.lexbor import LexborNode as Node

from scraper.config import DEFAULT_SELECTORS
from scraper.models import RawProduct

Selectors = dict[str, Any]


def load_selectors(path: Path | None = None) -> Selectors:
    return yaml.safe_load(Path(path or DEFAULT_SELECTORS).read_text(encoding="utf-8"))


@dataclass
class ListingPage:
    product_urls: list[str]
    next_url: str | None


def _extract(root: HTMLParser | Node, spec: str | dict | None) -> str | None:
    """Apply one selector spec (see selectors.yaml header) and return clean-ish text."""
    if spec is None:
        return None
    css, attr = (spec, None) if isinstance(spec, str) else (spec["css"], spec.get("attr"))
    node = root.css_first(css)
    if node is None:
        return None
    value = node.attributes.get(attr) if attr else node.text(deep=True)
    if value is None:
        return None
    value = " ".join(value.split())  # collapse newlines/indentation into single spaces
    return value or None


def parse_listing(html: str, page_url: str, sel: Selectors) -> ListingPage:
    tree = HTMLParser(html)
    s = sel["listing"]
    urls: list[str] = []
    for card in tree.css(s["product_card"]):
        href = _extract(card, s["product_link"])
        if href:
            urls.append(urljoin(page_url, href))
    next_href = _extract(tree, s["next_page"])
    return ListingPage(urls, urljoin(page_url, next_href) if next_href else None)


def _info_table(tree: HTMLParser, row_css: str) -> dict[str, str]:
    table: dict[str, str] = {}
    for row in tree.css(row_css):
        th, td = row.css_first("th"), row.css_first("td")
        if th is not None and td is not None:
            table[th.text(strip=True)] = " ".join(td.text().split())
    return table


def parse_detail(html: str, url: str, sel: Selectors, scraped_at: datetime) -> RawProduct:
    tree = HTMLParser(html)
    s = sel["detail"]
    info = _info_table(tree, s["info_table_row"])
    labels = s.get("info_table_labels", {})

    rating = _extract(tree, s["rating"])
    if rating and s["rating"] and isinstance(s["rating"], dict) and s["rating"].get("attr"):
        # class="star-rating Three" -> "Three"
        rating = rating.replace("star-rating", "").strip() or None

    return RawProduct(
        url=url,
        product_id=info.get(labels.get("product_id", "")) or None,
        title=_extract(tree, s["title"]),
        brand=_extract(tree, s.get("brand")),
        category=_extract(tree, s.get("category")),
        price=_extract(tree, s["price"]),
        original_price=_extract(tree, s.get("original_price")),
        stock=_extract(tree, s["stock"]),
        rating=rating,
        review_count=info.get(labels.get("review_count", "")) or None,
        scraped_at=scraped_at,
    )
