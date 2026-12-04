"""A polite async HTTP client.

- Honest User-Agent naming the project + a contact (from .env).
- Timeouts on every request.
- Concurrency limit: an asyncio.Semaphore lets at most N requests run at once.
- Polite delay (+ random jitter) after every request.
- Retries with exponential backoff for network errors, 429 and 5xx. A 404 is not retried:
  the page really isn't there, and hammering it won't help.
- Optional proxy (off unless SCRAPER_PROXY_URL is set).
"""

from __future__ import annotations

import asyncio
import logging
import random

import httpx
from tenacity import (
    AsyncRetrying,
    RetryCallState,
    retry_if_exception,
    stop_after_attempt,
    wait_exponential,
)

from scraper.config import Settings

log = logging.getLogger(__name__)

RETRYABLE_STATUS = {429, 500, 502, 503, 504}


class RetryableStatus(Exception):
    def __init__(self, status: int, url: str, retry_after: float | None = None):
        super().__init__(f"HTTP {status} for {url}")
        self.status = status
        self.retry_after = retry_after


def _is_retryable(exc: BaseException) -> bool:
    return isinstance(exc, RetryableStatus | httpx.TransportError)


def _log_retry(state: RetryCallState) -> None:
    exc = state.outcome.exception() if state.outcome else None
    log.warning("Attempt %d failed (%s); retrying", state.attempt_number, exc)


class PoliteClient:
    def __init__(self, settings: Settings, transport: httpx.AsyncBaseTransport | None = None):
        self.cfg = settings.crawl
        self.user_agent = settings.user_agent
        self._sem = asyncio.Semaphore(self.cfg.concurrency)
        self._client = httpx.AsyncClient(
            headers={"User-Agent": self.user_agent},
            timeout=self.cfg.timeout_seconds,
            follow_redirects=True,
            # The site sends no charset in its header; without this '£' can decode as 'Â£'.
            default_encoding="utf-8",
            proxy=settings.proxy_url if transport is None else None,
            transport=transport,
        )
        self.requests_made = 0
        if settings.proxy_url:
            log.info("Using proxy from SCRAPER_PROXY_URL")

    async def __aenter__(self) -> PoliteClient:
        return self

    async def __aexit__(self, *exc: object) -> None:
        await self._client.aclose()

    async def _pause(self) -> None:
        delay = self.cfg.delay_seconds + random.uniform(0, self.cfg.jitter_seconds)
        if delay > 0:
            await asyncio.sleep(delay)

    async def get(self, url: str) -> httpx.Response:
        """GET with retries. Returns the final response (2xx or a non-retryable 4xx)."""
        async with self._sem:
            retrying = AsyncRetrying(
                stop=stop_after_attempt(self.cfg.max_attempts),
                wait=wait_exponential(multiplier=self.cfg.backoff_base_seconds, max=60),
                retry=retry_if_exception(_is_retryable),
                before_sleep=_log_retry,
                reraise=True,
            )
            async for attempt in retrying:
                with attempt:
                    resp = await self._client.get(url)
                    self.requests_made += 1
                    await self._pause()
                    if resp.status_code in RETRYABLE_STATUS:
                        retry_after = resp.headers.get("Retry-After", "")
                        if retry_after.isdigit():
                            # The server told us how long to wait; respect it (capped).
                            await asyncio.sleep(min(int(retry_after), 60))
                        raise RetryableStatus(resp.status_code, url)
            return resp

    async def get_text(self, url: str) -> str:
        resp = await self.get(url)
        resp.raise_for_status()
        return resp.text
