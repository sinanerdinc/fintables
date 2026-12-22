import json
from importlib import resources

from fintables.config import Settings
from fintables.mobile_client import load_mobile_client


def test_packaged_config_is_valid():
    raw = json.loads(resources.files("fintables").joinpath("mobile_client.json").read_text())
    assert raw["build_number"].isdigit()
    assert len(raw["build_version"].split(".")) == 3
    assert raw["impersonate"]


def test_settings_default_to_packaged_values(monkeypatch):
    for var in ("FINTABLES_MOBILE_BUILD", "FINTABLES_MOBILE_VERSION", "FINTABLES_IMPERSONATE"):
        monkeypatch.delenv(var, raising=False)
    mc = load_mobile_client()
    s = Settings(_env_file=None)
    assert s.mobile_build == mc.build_number
    assert s.mobile_version == mc.build_version
    assert s.user_agent == mc.user_agent


def test_env_overrides_packaged_values(monkeypatch):
    monkeypatch.setenv("FINTABLES_MOBILE_BUILD", "999")
    monkeypatch.setenv("FINTABLES_MOBILE_VERSION", "9.9.9")
    s = Settings(_env_file=None)
    assert s.user_agent == "fintables-mobile/999 (9.9.9)"


def test_headers_do_not_pin_host():
    s = Settings(_env_file=None, base_url="https://staging.example")
    assert "Host" not in s.default_headers
