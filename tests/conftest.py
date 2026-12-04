from datetime import UTC, datetime
from pathlib import Path

import pytest

from scraper.parsers import load_selectors

FIXTURES = Path(__file__).parent / "fixtures"
NOW = datetime(2026, 12, 4, 6, 17, tzinfo=UTC)


@pytest.fixture
def selectors():
    return load_selectors()


def read_fixture(name: str) -> str:
    return (FIXTURES / name).read_text(encoding="utf-8")
