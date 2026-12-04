# Test fixtures

| File | Origin |
|---|---|
| `listing_page1.html`, `listing_page50.html`, `product_detail.html` | Real pages saved once from books.toscrape.com on 2026-12-04. |
| `product_detail_out_of_stock_edited.html` | **Hand-edited** copy of `product_detail.html`: stock set to "Out of stock" and the main price to £0.00, to test those code paths (the sandbox never shows them). |
| `product_detail_broken_layout_edited.html` | **Hand-edited** copy with CSS classes renamed, to simulate a site redesign for the selector health check. |
| `snapshot_day1.csv`, `snapshot_day2.csv` | **Hand-made** two-day snapshots in the `latest.csv` format. They cover every change type: normal price rise (p1), >50% jump (p2), sells out (p3), back in stock + cheaper (p4), removed (p5), new (p6), unchanged (p7), price to 0 (p8), low stock runs out (p9). Used to prove change detection, because the live sandbox never changes. |

Tests never touch the live site.
