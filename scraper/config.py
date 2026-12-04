"""Load settings from config.yaml (non-secret) and .env (secrets / per-machine values).

Everything is validated by pydantic, so a typo in config.yaml fails fast with a clear
message instead of causing a confusing error halfway through a crawl.
"""

from __future__ import annotations

import os
from pathlib import Path

import yaml
from dotenv import load_dotenv
from pydantic import BaseModel, Field

# The repo root = the folder that contains this package. Using it (instead of the current
# working directory) means `python -m scraper` works no matter where you launch it from.
PROJECT_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_CONFIG = PROJECT_ROOT / "config.yaml"
DEFAULT_SELECTORS = PROJECT_ROOT / "selectors.yaml"


class SiteConfig(BaseModel):
    base_url: str
    listing_path: str = "catalogue/page-{page}.html"
    currency_map: dict[str, str] = Field(default_factory=lambda: {"£": "GBP"})


class CrawlConfig(BaseModel):
    pages: int = Field(15, ge=1)
    concurrency: int = Field(2, ge=1, le=10)
    delay_seconds: float = Field(1.0, ge=0)
    jitter_seconds: float = Field(0.5, ge=0)
    timeout_seconds: float = Field(20, gt=0)
    max_attempts: int = Field(4, ge=1)
    backoff_base_seconds: float = Field(1.0, ge=0)
    respect_robots_txt: bool = True
    user_agent: str = "ecommerce-scraper-portfolio/0.1 (+contact: {contact})"


class CleaningConfig(BaseModel):
    low_stock_threshold: int = Field(5, ge=0)
    price_change_anomaly_pct: float = Field(50, gt=0)


class QualityConfig(BaseModel):
    min_rows_first_run: int = Field(50, ge=0)
    max_drop_pct: float = Field(30, gt=0, lt=100)
    trailing_runs: int = Field(7, ge=1)
    selector_empty_ratio: float = Field(0.5, gt=0, le=1)


class OutputConfig(BaseModel):
    data_dir: Path = Path("out/data")
    reports_dir: Path = Path("out/reports")


class Settings(BaseModel):
    site: SiteConfig
    crawl: CrawlConfig = CrawlConfig()
    cleaning: CleaningConfig = CleaningConfig()
    quality: QualityConfig = QualityConfig()
    output: OutputConfig = OutputConfig()
    # From .env, never from config.yaml:
    contact: str = "contact-not-set"
    proxy_url: str | None = None
    log_level: str = "INFO"

    @property
    def user_agent(self) -> str:
        return self.crawl.user_agent.format(contact=self.contact)


def load_settings(config_path: Path | None = None, env_path: Path | None = None) -> Settings:
    """Read config.yaml + .env and return validated Settings."""
    load_dotenv(env_path or PROJECT_ROOT / ".env", override=False)
    path = Path(config_path) if config_path else DEFAULT_CONFIG
    raw = yaml.safe_load(path.read_text(encoding="utf-8")) or {}

    raw["contact"] = os.getenv("SCRAPER_CONTACT") or "contact-not-set"
    # Proxy is an optional hook: empty/unset means "connect directly".
    raw["proxy_url"] = os.getenv("SCRAPER_PROXY_URL") or None
    raw["log_level"] = os.getenv("LOG_LEVEL", "INFO").upper()
    return Settings.model_validate(raw)
