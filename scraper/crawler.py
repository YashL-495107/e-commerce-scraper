"""Crawl listing pages (following 'next' links) then fetch each product's detail page."""

from __future__ import annotations

import asyncio
import logging
from dataclasses import dataclass, field
from datetime import UTC, datetime
from urllib.parse import urljoin

from scraper.config import Settings
from scraper.http import PoliteClient
from scraper.models import RawProduct
from scraper.parsers import Selectors, parse_detail, parse_listing
from scraper.robots import RobotsChecker

log = logging.getLogger(__name__)


@dataclass
class CrawlResult:
    raws: list[RawProduct] = field(default_factory=list)
    pages_fetched: int = 0
    urls_found: int = 0
    skipped_by_robots: list[str] = field(default_factory=list)
    fetch_errors: list[dict[str, str]] = field(default_factory=list)


async def crawl(
    settings: Settings, selectors: Selectors, pages: int, client: PoliteClient
) -> CrawlResult:
    result = CrawlResult()
    robots = await RobotsChecker.load(
        client, settings.site.base_url, settings.crawl.respect_robots_txt
    )

    # 1) Listing pages, one after another: each page tells us where the next one is.
    product_urls: list[str] = []
    url: str | None = urljoin(settings.site.base_url, settings.site.listing_path.format(page=1))
    while url and result.pages_fetched < pages:
        if not robots.allowed(url):
            break
        try:
            listing = parse_listing(await client.get_text(url), url, selectors)
        except Exception as exc:  # one bad page shouldn't hide what we already have
            log.error("Listing page failed: %s (%s)", url, exc)
            result.fetch_errors.append({"url": url, "error": str(exc)})
            break
        result.pages_fetched += 1
        product_urls.extend(listing.product_urls)
        log.info("Listing page %d: %d products", result.pages_fetched, len(listing.product_urls))
        url = listing.next_url

    product_urls = list(dict.fromkeys(product_urls))  # drop repeated links, keep order
    result.urls_found = len(product_urls)

    # 2) Detail pages, concurrently (the client's semaphore keeps this polite).
    async def fetch_detail(u: str) -> RawProduct | None:
        if not robots.allowed(u):
            return None
        try:
            html = await client.get_text(u)
        except Exception as exc:
            log.error("Detail page failed: %s (%s)", u, exc)
            result.fetch_errors.append({"url": u, "error": str(exc)})
            return None
        return parse_detail(html, u, selectors, datetime.now(UTC))

    details = await asyncio.gather(*(fetch_detail(u) for u in product_urls))
    result.raws = [d for d in details if d is not None]
    result.skipped_by_robots = robots.skipped
    log.info(
        "Crawl done: %d pages, %d product URLs, %d parsed, %d errors, %d skipped by robots",
        result.pages_fetched,
        result.urls_found,
        len(result.raws),
        len(result.fetch_errors),
        len(result.skipped_by_robots),
    )
    return result
