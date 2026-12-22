import json
import os
import tempfile
from pathlib import Path
from typing import Any

# Keep tests away from the user's real ~/.config/fintables (session tokens, .env).
# Must run before fintables is imported.
os.environ.setdefault("FINTABLES_CONFIG_DIR", tempfile.mkdtemp(prefix="fintables-test-"))

import httpx  # noqa: E402
import pytest  # noqa: E402

from fintables.api.client import FintablesClient  # noqa: E402
from fintables.config import Settings  # noqa: E402

FIXTURES_DIR = Path(__file__).parent / "fixtures"


def load_fixture(filename: str) -> Any:
    with open(FIXTURES_DIR / filename, "r", encoding="utf-8") as f:
        return json.load(f)


@pytest.fixture
def mock_settings(tmp_path) -> Settings:
    return Settings(
        base_url="https://api.fintables.com",
        gate_url="https://gate.fintables.com",
        mobile_build="323",
        mobile_version="2.28.2",
        email="testuser",
        password="testpassword",
        config_dir=tmp_path,
        session_cache=False,
    )


class MockTransport(httpx.AsyncBaseTransport):
    def __init__(self, handler):
        self.handler = handler

    async def handle_async_request(self, request: httpx.Request) -> httpx.Response:
        return await self.handler(request)


@pytest.fixture
def create_mock_client(mock_settings):
    def _maker(handler, **kwargs):
        transport = MockTransport(handler)
        async_http_client = httpx.AsyncClient(transport=transport)
        client = FintablesClient(
            custom_settings=mock_settings,
            access_token=kwargs.pop("access_token", "test_access_token"),
            refresh_token_val=kwargs.pop("refresh_token_val", "test_refresh_token"),
            client=async_http_client,
            **kwargs,
        )

        async def _no_sleep(_):
            return None

        client._sleep = _no_sleep
        return client

    return _maker
