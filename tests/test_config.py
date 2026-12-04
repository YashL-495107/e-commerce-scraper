from pathlib import Path

from scraper.config import DEFAULT_CONFIG, load_settings


def test_default_config_loads(monkeypatch, tmp_path: Path):
    monkeypatch.delenv("SCRAPER_PROXY_URL", raising=False)
    monkeypatch.setenv("SCRAPER_CONTACT", "me@example.com")
    s = load_settings(DEFAULT_CONFIG, env_path=tmp_path / "missing.env")
    assert s.crawl.concurrency == 2
    assert s.proxy_url is None  # proxy is off by default
    assert "me@example.com" in s.user_agent
    assert s.site.currency_map["£"] == "GBP"


def test_proxy_hook_reads_env(monkeypatch, tmp_path: Path):
    monkeypatch.setenv("SCRAPER_PROXY_URL", "http://proxy.local:8080")
    s = load_settings(DEFAULT_CONFIG, env_path=tmp_path / "missing.env")
    assert s.proxy_url == "http://proxy.local:8080"
