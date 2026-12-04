"""Crawler tests against a fake site built from fixtures (httpx.MockTransport): no network."""

import asyncio
import hashlib
from collections import Counter

import httpx
from conftest import read_fixture

from scraper.config import DEFAULT_CONFIG, load_settings
from scraper.crawler import crawl
from scraper.http import PoliteClient

CAT = "https://books.toscrape.com/catalogue/"
FAIL_URL = CAT + "tipping-the-velvet_999/index.html"
FLAKY_URL = CAT + "soumission_998/index.html"


def fast_settings(tmp_path, **crawl_overrides):
    s = load_settings(DEFAULT_CONFIG, env_path=tmp_path / "none.env")
    s.quality = s.quality.model_copy(update={"min_rows_first_run": 10})
    s.crawl = s.crawl.model_copy(
        update={
            "delay_seconds": 0,
            "jitter_seconds": 0,
            "backoff_base_seconds": 0,
            **crawl_overrides,
        }
    )
    return s


def unique_detail(url: str, fixture: str = "product_detail.html") -> str:
    """The saved detail page, with a UPC derived from the URL so every product is distinct."""
    upc = hashlib.sha1(url.encode()).hexdigest()[:16]
    return read_fixture(fixture).replace("a897fe39b1053632", upc)


def fake_site(robots: str | None = None, detail_fixture: str = "product_detail.html"):
    calls: Counter[str] = Counter()

    def handler(request: httpx.Request) -> httpx.Response:
        url = str(request.url)
        calls[url] += 1
        assert "ecommerce-scraper-portfolio" in request.headers["User-Agent"]
        if url.endswith("/robots.txt"):
            return httpx.Response(200, text=robots) if robots else httpx.Response(404)
        if url == CAT + "page-1.html":
            return httpx.Response(200, text=read_fixture("listing_page1.html"))
        if url == CAT + "page-2.html":  # last page: has no 'next' link
            return httpx.Response(200, text=read_fixture("listing_page50.html"))
        if url == FAIL_URL:
            return httpx.Response(500)
        if url == FLAKY_URL and calls[url] == 1:
            return httpx.Response(503)
        if url.endswith("/index.html"):
            return httpx.Response(200, text=unique_detail(url, detail_fixture))
        return httpx.Response(404)

    return httpx.MockTransport(handler), calls


def run(settings, transport, pages, selectors):
    async def go():
        async with PoliteClient(settings, transport=transport) as client:
            return await crawl(settings, selectors, pages, client)

    return asyncio.run(go())


def test_pagination_retries_and_errors(tmp_path, selectors):
    transport, calls = fake_site()
    res = run(fast_settings(tmp_path), transport, pages=10, selectors=selectors)
    assert res.pages_fetched == 2  # stopped because page 2 has no 'next' link
    assert res.urls_found == 40
    assert calls[FLAKY_URL] == 2  # 503 retried, then succeeded
    assert calls[FAIL_URL] == 4  # max_attempts, then gave up
    assert res.fetch_errors == [{"url": FAIL_URL, "error": f"HTTP 500 for {FAIL_URL}"}]
    assert len(res.raws) == 39


def test_pages_limit(tmp_path, selectors):
    transport, _ = fake_site()
    res = run(fast_settings(tmp_path), transport, pages=1, selectors=selectors)
    assert res.pages_fetched == 1 and res.urls_found == 20


def test_404_is_not_retried(tmp_path, selectors):
    transport, calls = fake_site()

    async def go():
        async with PoliteClient(fast_settings(tmp_path), transport=transport) as c:
            return await c.get("https://books.toscrape.com/nope")

    assert asyncio.run(go()).status_code == 404
    assert calls["https://books.toscrape.com/nope"] == 1


def test_robots_disallowed_paths_are_skipped(tmp_path, selectors):
    robots = "User-agent: *\nDisallow: /catalogue/tipping-the-velvet_999/\n"
    transport, calls = fake_site(robots)
    res = run(fast_settings(tmp_path), transport, pages=1, selectors=selectors)
    assert res.skipped_by_robots == [FAIL_URL]
    assert calls[FAIL_URL] == 0  # never requested
    assert len(res.raws) == 19


def test_robots_disallow_all_blocks_everything(tmp_path, selectors):
    transport, _ = fake_site("User-agent: *\nDisallow: /\n")
    res = run(fast_settings(tmp_path), transport, pages=3, selectors=selectors)
    assert res.pages_fetched == 0 and res.raws == []


def test_concurrency_limit_is_respected(tmp_path, selectors):
    inflight = {"now": 0, "max": 0}
    base, _ = fake_site()

    class Tracking(httpx.AsyncBaseTransport):
        async def handle_async_request(self, request):
            inflight["now"] += 1
            inflight["max"] = max(inflight["max"], inflight["now"])
            await asyncio.sleep(0.001)
            inflight["now"] -= 1
            return base.handle_request(request)

    run(fast_settings(tmp_path, concurrency=2), Tracking(), pages=1, selectors=selectors)
    assert inflight["max"] == 2
