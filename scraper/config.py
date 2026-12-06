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


class FuelConfig(BaseModel):
    """v2 Source A: French fuel prices (official open data, Licence Ouverte / Etalab 2.0)."""

    # {date} = YYYYMMDD. The official daily file covers one whole day (Paris time).
    daily_url: str = "https://donnees.roulez-eco.fr/opendata/jour/{date}"
    # Detailed rows are committed only for these departments (keeps the repo small);
    # all of France is still downloaded, cleaned and validated every run.
    departments: list[str] = Field(default_factory=lambda: ["13", "31", "33", "59", "69"])
    price_min_eur: float = Field(0.3, gt=0)  # plausible price per litre range
    price_max_eur: float = Field(5.0, gt=0)
    max_invalid_price_share: float = Field(0.01, ge=0, le=1)  # more = feed format changed
    max_missing_required_share: float = Field(0.05, ge=0, le=1)
    price_change_anomaly_pct: float = Field(20, gt=0)  # fuel moves less than 50% a day
    stale_price_days: int = Field(7, ge=1)  # informational stale_price_share metric
    min_updated_share: float = Field(0.05, ge=0, le=1)  # stale-feed check
    min_rows_first_run: int = Field(20000, ge=0)
    max_drop_pct: float = Field(30, gt=0, lt=100)
    trailing_runs: int = Field(7, ge=1)
    initial_backfill_days: int = Field(30, ge=1)  # first ever daily run fills this many days
    catch_up_days: int = Field(3, ge=1)  # later daily runs retry missing recent days
    # A day the source didn't publish is SKIPPED (warning, job stays green) because the next
    # runs retry it. The job fails only when the newest data we hold is older than this.
    max_data_age_days: int = Field(2, ge=1)
    data_dir: Path = Path("out/data/fuel")
    reports_dir: Path = Path("out/reports/fuel")
    # Attribution required by the Licence Ouverte: source + date of last update.
    source_name: str = (
        "Ministère de l'Économie (DGCCRF) – Prix des carburants en France, flux quotidien"
    )
    source_url: str = "https://www.prix-carburants.gouv.fr/rubrique/opendata/"
    licence: str = "Licence Ouverte / Open Licence v2.0 (Etalab)"
    # The licence link the publisher itself gives on its open-data page.
    licence_url: str = (
        "https://www.etalab.gouv.fr/wp-content/uploads/2017/04/ETALAB-Licence-Ouverte-v2.0.pdf"
    )


class Settings(BaseModel):
    site: SiteConfig
    crawl: CrawlConfig = CrawlConfig()
    cleaning: CleaningConfig = CleaningConfig()
    quality: QualityConfig = QualityConfig()
    output: OutputConfig = OutputConfig()
    fuel: FuelConfig = FuelConfig()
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
