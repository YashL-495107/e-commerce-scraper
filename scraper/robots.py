"""robots.txt check at runtime, using the standard library's urllib.robotparser.

Rules (the common convention, also what Google documents):
- 404 / other 4xx  -> no rules published -> everything allowed.
- 401 / 403        -> treat the whole site as disallowed.
- 5xx / network    -> can't know the rules -> be safe, disallow everything (run will fail loudly).
"""

from __future__ import annotations

import logging
from urllib.parse import urljoin
from urllib.robotparser import RobotFileParser

import httpx

from scraper.http import PoliteClient, RetryableStatus

log = logging.getLogger(__name__)


class RobotsChecker:
    def __init__(self, parser: RobotFileParser, agent: str, enabled: bool = True):
        self._parser = parser
        self.agent = agent
        self.enabled = enabled
        self.skipped: list[str] = []

    @classmethod
    async def load(cls, client: PoliteClient, base_url: str, enabled: bool = True):
        agent = client.user_agent.split("/")[0]  # product token, e.g. "ecommerce-scraper-portfolio"
        parser = RobotFileParser()
        if not enabled:
            parser.allow_all = True
            return cls(parser, agent, enabled=False)
        url = urljoin(base_url, "/robots.txt")
        try:
            resp = await client.get(url)
        except (httpx.HTTPError, RetryableStatus) as exc:
            log.error("Could not fetch %s (%s): disallowing everything to be safe", url, exc)
            parser.disallow_all = True
            return cls(parser, agent)
        if resp.status_code in (401, 403):
            log.warning("robots.txt returned %s: treating site as disallowed", resp.status_code)
            parser.disallow_all = True
        elif resp.status_code >= 400:
            log.info("No robots.txt at %s (HTTP %s): no rules published", url, resp.status_code)
            parser.allow_all = True
        else:
            parser.parse(resp.text.splitlines())
            log.info("Loaded robots.txt rules from %s", url)
        return cls(parser, agent)

    def allowed(self, url: str) -> bool:
        if not self.enabled:
            return True
        ok = self._parser.can_fetch(self.agent, url)
        if not ok:
            log.warning("Skipping (disallowed by robots.txt): %s", url)
            self.skipped.append(url)
        return ok
