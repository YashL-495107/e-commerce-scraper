from conftest import NOW, read_fixture

from scraper.parsers import parse_detail, parse_listing

BASE = "https://books.toscrape.com/catalogue/"
DETAIL_URL = BASE + "a-light-in-the-attic_1000/index.html"


def test_listing_page_has_20_products_and_next_link(selectors):
    page = parse_listing(read_fixture("listing_page1.html"), BASE + "page-1.html", selectors)
    assert len(page.product_urls) == 20
    assert page.product_urls[0] == DETAIL_URL  # relative href resolved to absolute URL
    assert page.next_url == BASE + "page-2.html"


def test_last_listing_page_has_no_next_link(selectors):
    page = parse_listing(read_fixture("listing_page50.html"), BASE + "page-50.html", selectors)
    assert len(page.product_urls) == 20
    assert page.next_url is None


def test_detail_page_fields(selectors):
    raw = parse_detail(read_fixture("product_detail.html"), DETAIL_URL, selectors, NOW)
    assert raw.product_id == "a897fe39b1053632"
    assert raw.title == "A Light in the Attic"
    assert raw.category == "Poetry"
    assert raw.price == "£51.77"
    assert raw.stock == "In stock (22 available)"
    assert raw.rating == "Three"
    assert raw.review_count == "0"
    # The site doesn't show these, so they must stay None (never invented).
    assert raw.brand is None
    assert raw.original_price is None


def test_out_of_stock_detail(selectors):
    raw = parse_detail(
        read_fixture("product_detail_out_of_stock_edited.html"), DETAIL_URL, selectors, NOW
    )
    assert raw.stock == "Out of stock"
    assert raw.price == "£0.00"


def test_broken_layout_returns_none_not_crash(selectors):
    raw = parse_detail(
        read_fixture("product_detail_broken_layout_edited.html"), DETAIL_URL, selectors, NOW
    )
    assert raw.title is None and raw.price is None and raw.stock is None
    assert raw.product_id == "a897fe39b1053632"  # the info table didn't change
