from conftest import NOW, read_fixture

from scraper.parsers import parse_detail
from scraper.selector_health import check_selectors

URL = "https://books.toscrape.com/catalogue/a-light-in-the-attic_1000/index.html"


def test_healthy_pages_pass(selectors):
    raws = [parse_detail(read_fixture("product_detail.html"), URL, selectors, NOW)] * 10
    r = check_selectors(raws, selectors, pages_fetched=1, urls_found=10, max_empty_ratio=0.5)
    assert r.passed
    assert r.details["empty_ratio"] == {"product_id": 0, "title": 0, "price": 0, "stock": 0}


def test_redesign_names_the_broken_selectors(selectors):
    good = parse_detail(read_fixture("product_detail.html"), URL, selectors, NOW)
    broken = parse_detail(
        read_fixture("product_detail_broken_layout_edited.html"), URL, selectors, NOW
    )
    r = check_selectors(
        [broken] * 8 + [good] * 2, selectors, pages_fetched=1, urls_found=10, max_empty_ratio=0.5
    )
    assert not r.passed
    assert r.details["broken"] == ["price", "stock", "title"]
    assert "site layout probably changed" in r.message
    assert "price (detail.price = 'div.product_main p.price_color') empty in 80% of 10 rows" in (
        r.message
    )
    assert "product_id" not in r.details["broken"]  # the info table still worked


def test_some_empty_rows_below_threshold_pass(selectors):
    good = parse_detail(read_fixture("product_detail.html"), URL, selectors, NOW)
    broken = parse_detail(
        read_fixture("product_detail_broken_layout_edited.html"), URL, selectors, NOW
    )
    r = check_selectors(
        [broken] * 3 + [good] * 7, selectors, pages_fetched=1, urls_found=10, max_empty_ratio=0.5
    )
    assert r.passed


def test_listing_with_no_links_fails(selectors):
    r = check_selectors([], selectors, pages_fetched=3, urls_found=0, max_empty_ratio=0.5)
    assert not r.passed and "listing.product_card = 'article.product_pod'" in r.message
