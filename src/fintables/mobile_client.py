"""Mobile client identity (build number / version) the API sees.

The single source of truth is ``mobile_client.json`` shipped inside the package.
When Fintables forces an app update, bump that file (see
``scripts/bump_mobile_client.py`` or the "Bump mobile client" GitHub workflow)
and cut a new release.

Users can hot-fix without waiting for a release via environment variables:
``FINTABLES_MOBILE_BUILD``, ``FINTABLES_MOBILE_VERSION`` and
``FINTABLES_IMPERSONATE`` (these override the JSON file, see ``config.Settings``).
"""

import json
from dataclasses import dataclass
from functools import lru_cache
from importlib import resources

_FILE_NAME = "mobile_client.json"


@dataclass(frozen=True)
class MobileClient:
    build_number: str
    build_version: str
    impersonate: str

    @property
    def user_agent(self) -> str:
        return f"fintables-mobile/{self.build_number} ({self.build_version})"


@lru_cache(maxsize=1)
def load_mobile_client() -> MobileClient:
    raw = json.loads(resources.files("fintables").joinpath(_FILE_NAME).read_text(encoding="utf-8"))
    return MobileClient(
        build_number=str(raw["build_number"]),
        build_version=str(raw["build_version"]),
        impersonate=str(raw.get("impersonate", "chrome")),
    )
