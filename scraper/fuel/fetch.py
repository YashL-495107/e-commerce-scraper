"""Download the official daily file for one date and check it really is that day's file.

Gotcha found during research: asking for a date that isn't published yet does NOT give a 404.
The server answers HTTP 200 with an HTML page. So we verify the bytes ourselves: it must be a
ZIP holding exactly one PrixCarburants_quotidien_<YYYYMMDD>.xml for the date we asked for.
"""

from __future__ import annotations

import asyncio
import io
import logging
import zipfile
from dataclasses import dataclass
from datetime import UTC, date, datetime

import httpx

from scraper.config import Settings
from scraper.http import PoliteClient, RetryableStatus
from scraper.robots import RobotsChecker

log = logging.getLogger(__name__)


class SourceUnavailable(Exception):
    """The file for that date isn't (yet) published, or isn't what we expected."""


class SourceBlocked(SourceUnavailable):
    """robots.txt disallows the file: not a late file, so it is never just 'skipped'."""


@dataclass
class DailyFile:
    url: str
    xml_name: str
    xml_bytes: bytes
    zip_bytes: int
    last_modified: str | None  # HTTP Last-Modified: the publisher's last-update date
    fetched_at: datetime


def expected_name(day: date) -> str:
    return f"PrixCarburants_quotidien_{day:%Y%m%d}.xml"


def unpack(content: bytes, day: date) -> tuple[str, bytes]:
    """ZIP bytes -> (xml name, xml bytes), or SourceUnavailable with a clear reason."""
    if not content.startswith(b"PK"):
        raise SourceUnavailable(
            f"no daily file for {day}: the server sent a page, not a ZIP (not published yet?)"
        )
    try:
        with zipfile.ZipFile(io.BytesIO(content)) as zf:
            names = zf.namelist()
            if names != [expected_name(day)]:
                raise SourceUnavailable(f"expected {expected_name(day)} in the ZIP, got {names}")
            return names[0], zf.read(names[0])
    except zipfile.BadZipFile as exc:
        raise SourceUnavailable(f"corrupt ZIP for {day}: {exc}") from exc


async def _download(settings: Settings, url: str, transport) -> httpx.Response:
    async with PoliteClient(settings, transport=transport) as client:
        robots = await RobotsChecker.load(client, url, settings.crawl.respect_robots_txt)
        if not robots.allowed(url):
            raise SourceBlocked(f"robots.txt disallows {url}")
        return await client.get(url)


def fetch_daily(
    settings: Settings, day: date, transport: httpx.AsyncBaseTransport | None = None
) -> DailyFile:
    url = settings.fuel.daily_url.format(date=f"{day:%Y%m%d}")
    log.info("Downloading %s", url)
    try:
        resp = asyncio.run(_download(settings, url, transport))
    except (httpx.HTTPError, RetryableStatus) as exc:
        raise SourceUnavailable(f"download failed for {url}: {exc}") from exc
    if resp.status_code != 200:
        raise SourceUnavailable(f"HTTP {resp.status_code} for {url}")
    name, xml = unpack(resp.content, day)
    log.info("Got %s (%d KB zipped, %d KB XML)", name, len(resp.content) // 1000, len(xml) // 1000)
    return DailyFile(
        url=url,
        xml_name=name,
        xml_bytes=xml,
        zip_bytes=len(resp.content),
        last_modified=resp.headers.get("Last-Modified"),
        fetched_at=datetime.now(UTC),
    )
