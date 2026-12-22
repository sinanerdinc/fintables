import os
import sys
from pathlib import Path

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict

from fintables.mobile_client import load_mobile_client


def default_config_dir() -> Path:
    """User-level config directory (~/.config/fintables, %APPDATA%\\fintables on Windows)."""
    override = os.environ.get("FINTABLES_CONFIG_DIR")
    if override:
        return Path(override).expanduser()
    if sys.platform == "win32" and os.environ.get("APPDATA"):
        return Path(os.environ["APPDATA"]) / "fintables"
    base = os.environ.get("XDG_CONFIG_HOME") or Path.home() / ".config"
    return Path(base) / "fintables"


_MOBILE = load_mobile_client()


class Settings(BaseSettings):
    base_url: str = "https://api.fintables.com"
    gate_url: str = "https://gate.fintables.com"

    # Mobile client identity. Defaults come from the packaged mobile_client.json;
    # FINTABLES_MOBILE_BUILD / FINTABLES_MOBILE_VERSION / FINTABLES_IMPERSONATE override them.
    mobile_build: str = _MOBILE.build_number
    mobile_version: str = _MOBILE.build_version
    impersonate: str = _MOBILE.impersonate

    # Credentials. FINTABLES_EMAIL is the canonical name; FINTABLES_USERNAME is a legacy alias.
    email: str | None = None
    username: str | None = None
    password: str | None = Field(default=None, repr=False)
    typesense_api_key: str | None = Field(default=None, repr=False)

    lang: str | None = None

    # Behaviour
    config_dir: Path = Field(default_factory=default_config_dir)
    session_cache: bool = True   # persist access/refresh tokens between runs
    http_cache: bool = True      # in-process TTL cache for GET responses
    timeout: float = 30.0
    max_retries: int = 2

    model_config = SettingsConfigDict(
        env_prefix="FINTABLES_",
        # Later files win: user-level config first, then the current directory.
        env_file=(default_config_dir() / ".env", ".env"),
        extra="ignore",
        coerce_numbers_to_str=True,
    )

    @property
    def email_or_username(self) -> str | None:
        return self.email or self.username

    @property
    def user_agent(self) -> str:
        return f"fintables-mobile/{self.mobile_build} ({self.mobile_version})"

    @property
    def default_headers(self) -> dict[str, str]:
        return {"User-Agent": self.user_agent, "Accept": "application/json"}

    @property
    def gate_headers(self) -> dict[str, str]:
        headers = self.default_headers
        if self.typesense_api_key:
            headers["x-typesense-api-key"] = self.typesense_api_key
        return headers

    @property
    def session_file(self) -> Path:
        return self.config_dir / "session.json"


settings = Settings()
