"""Retries, caching, error mapping and session persistence of FintablesClient."""

import json
import stat

import httpx
import pytest

from fintables.api.client import FintablesClient
from fintables.exceptions import (
    APIError,
    AuthError,
    BlockedError,
    ClientOutdatedError,
    EntitlementError,
    NetworkError,
    RateLimitError,
)
from fintables.session import SessionStore


def _counting(responses):
    """Handler returning the given responses in order (last one repeats) and counting calls."""
    calls = []

    async def handler(request: httpx.Request) -> httpx.Response:
        calls.append(request)
        item = responses[min(len(calls) - 1, len(responses) - 1)]
        if isinstance(item, Exception):
            raise item
        return item

    return handler, calls


@pytest.mark.asyncio
async def test_retries_transient_errors_on_get(create_mock_client):
    handler, calls = _counting([httpx.Response(503), httpx.Response(200, json={"ok": True})])
    client = create_mock_client(handler)
    resp = await client.get("/x")
    assert resp.json() == {"ok": True}
    assert len(calls) == 2


@pytest.mark.asyncio
async def test_does_not_retry_post_on_5xx(create_mock_client):
    handler, calls = _counting([httpx.Response(503, text="down")])
    client = create_mock_client(handler)
    with pytest.raises(APIError):
        await client.post("/x", json={})
    assert len(calls) == 1


@pytest.mark.asyncio
async def test_rate_limit_after_retries(create_mock_client):
    handler, calls = _counting([httpx.Response(429, headers={"retry-after": "1"})])
    client = create_mock_client(handler)
    with pytest.raises(RateLimitError):
        await client.get("/x")
    assert len(calls) == client.settings.max_retries + 1


@pytest.mark.asyncio
async def test_network_error_is_wrapped(create_mock_client):
    handler, calls = _counting([httpx.ConnectError("boom")])
    client = create_mock_client(handler)
    with pytest.raises(NetworkError):
        await client.get("/x")
    assert len(calls) == client.settings.max_retries + 1


@pytest.mark.asyncio
async def test_403_json_is_entitlement_error(create_mock_client):
    handler, _ = _counting([httpx.Response(403, json={"detail": "Analist tavsiyeleri Pro ve Evo üyelerine açıktır."})])
    client = create_mock_client(handler)
    with pytest.raises(EntitlementError, match="Pro ve Evo"):
        await client.get("/analyst-ratings/")


@pytest.mark.asyncio
async def test_403_html_is_blocked_error(create_mock_client):
    html = "<!DOCTYPE html><html><head><title>Just a moment...</title></head></html>"
    handler, _ = _counting([httpx.Response(403, text=html, headers={"content-type": "text/html"})])
    client = create_mock_client(handler)
    with pytest.raises(BlockedError):
        await client.get("/x")


@pytest.mark.asyncio
async def test_426_is_client_outdated(create_mock_client):
    handler, _ = _counting([httpx.Response(426, json={"detail": "Lütfen uygulamayı güncelleyin"})])
    client = create_mock_client(handler)
    with pytest.raises(ClientOutdatedError, match="fintables-mobile/323"):
        await client.get("/x")


@pytest.mark.asyncio
async def test_get_cache_and_invalidation(create_mock_client):
    handler, calls = _counting([httpx.Response(200, json={"n": 1})])
    client = create_mock_client(handler)
    await client.get("/companies/ASELS/", cache_ttl=60)
    await client.get("/companies/ASELS/", cache_ttl=60)
    assert len(calls) == 1
    await client.get("/companies/ASELS/")  # no ttl -> not cached
    assert len(calls) == 2
    await client.post("/memos/", json={})  # mutation clears the cache
    await client.get("/companies/ASELS/", cache_ttl=60)
    assert len(calls) == 4


@pytest.mark.asyncio
async def test_user_agent_comes_from_settings(create_mock_client):
    handler, calls = _counting([httpx.Response(200, json={})])
    client = create_mock_client(handler)
    await client.get("/x")
    assert calls[0].headers["User-Agent"] == "fintables-mobile/323 (2.28.2)"
    assert calls[0].headers["Host"] == "api.fintables.com"


@pytest.mark.asyncio
async def test_login_persists_tokens_and_next_client_reuses_them(mock_settings, tmp_path):
    store = SessionStore(tmp_path / "session.json")
    logins = []

    async def handler(request: httpx.Request) -> httpx.Response:
        if request.url.path == "/auth/token/":
            logins.append(json.loads(request.content))
            return httpx.Response(200, json={"access": "A1", "refresh": "R1"})
        assert request.headers["Authorization"] == "Bearer A1"
        return httpx.Response(200, json={"ok": True})

    http = httpx.AsyncClient(transport=httpx.MockTransport(handler))
    first = FintablesClient(custom_settings=mock_settings, client=http, session_store=store)
    await first.get("/protected", requires_auth=True)
    assert len(logins) == 1
    assert "password" not in (tmp_path / "session.json").read_text()
    assert stat.S_IMODE((tmp_path / "session.json").stat().st_mode) == 0o600

    second = FintablesClient(custom_settings=mock_settings, client=http, session_store=store)
    await second.get("/protected", requires_auth=True)
    assert len(logins) == 1  # reused the stored token, no new login


@pytest.mark.asyncio
async def test_expired_token_is_refreshed_and_saved(mock_settings, tmp_path):
    store = SessionStore(tmp_path / "session.json")
    store.save("testuser", "OLD", "R1")

    async def handler(request: httpx.Request) -> httpx.Response:
        if request.url.path == "/auth/token/refresh/":
            return httpx.Response(200, json={"access": "NEW", "refresh": "R2"})
        if request.headers["Authorization"] == "Bearer OLD":
            return httpx.Response(401, json={"detail": "expired"})
        return httpx.Response(200, json={"ok": True})

    http = httpx.AsyncClient(transport=httpx.MockTransport(handler))
    client = FintablesClient(custom_settings=mock_settings, client=http, session_store=store)
    await client.get("/protected", requires_auth=True)
    assert store.load("testuser") == ("NEW", "R2")


@pytest.mark.asyncio
async def test_failed_reauth_clears_session(mock_settings, tmp_path):
    store = SessionStore(tmp_path / "session.json")
    store.save("testuser", "OLD", "R1")
    settings = mock_settings.model_copy(update={"password": None})

    async def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(401, json={"detail": "nope"})

    http = httpx.AsyncClient(transport=httpx.MockTransport(handler))
    client = FintablesClient(custom_settings=settings, client=http, session_store=store)
    with pytest.raises(AuthError):
        await client.get("/protected", requires_auth=True)
    assert store.load("testuser") is None


def test_session_store_tolerates_corrupt_file(tmp_path):
    path = tmp_path / "session.json"
    path.write_text("{not json")
    store = SessionStore(path)
    assert store.load("x") is None
    store.save("x", "a", "r")
    assert store.load() == ("a", "r")
    store.clear()
    assert not path.exists()
