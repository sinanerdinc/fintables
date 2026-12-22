import asyncio
import inspect
import logging
import time
from collections.abc import Mapping
from types import TracebackType
from typing import Any, Protocol
from urllib.parse import urlparse

import httpx
from curl_cffi.requests import AsyncSession
from curl_cffi.requests.exceptions import (
    CertificateVerifyError,
    ImpersonateError,
    RequestException as CurlRequestException,
)

from fintables.api.auth import login, refresh_tokens
from fintables.config import Settings, settings
from fintables.exceptions import (
    APIError,
    AuthError,
    BlockedError,
    ClientOutdatedError,
    EntitlementError,
    NetworkError,
    NotFoundError,
    RateLimitError,
)
from fintables.i18n import t
from fintables.session import SessionStore

_logger = logging.getLogger("fintables.client")
_ALLOWED_HOSTS = {"api.fintables.com", "gate.fintables.com"}
_RETRY_STATUSES = {429, 502, 503, 504}
_IDEMPOTENT = {"GET", "HEAD", "OPTIONS", "PUT", "DELETE"}
_MAX_RETRY_DELAY = 10.0
_FORCE_UPDATE_HINTS = ("güncelle", "update the app", "upgrade", "new version", "yeni sürüm")


class Response(Protocol):
    """The subset of httpx / curl_cffi responses this package relies on."""

    status_code: int
    text: str
    headers: Mapping[str, str]

    def json(self) -> Any: ...


def _error_detail(response: Response) -> str:
    try:
        body = response.json()
        if isinstance(body, dict) and body.get("detail"):
            return str(body["detail"])
    except Exception:
        pass
    text = response.text or ""
    return (text[:200] + "...") if len(text) > 200 else text


def _is_html(response: Response) -> bool:
    ctype = (response.headers.get("content-type") or "").lower()
    return "text/html" in ctype or (response.text or "").lstrip().lower().startswith(("<!doctype", "<html"))


class FintablesClient:
    """Asynchronous HTTP client for Fintables API.

    - Impersonates the mobile app (User-Agent from mobile_client.json, TLS fingerprint via curl_cffi).
    - Reuses tokens across runs through a SessionStore (see fintables.session).
    - Retries transient failures (429/5xx/network) with exponential backoff.
    - Caches GET responses in-process when the endpoint passes ``cache_ttl``.
    """

    def __init__(
        self,
        custom_settings: Settings | None = None,
        access_token: str | None = None,
        refresh_token_val: str | None = None,
        client: Any = None,
        session_store: SessionStore | None = None,
    ):
        self.settings = custom_settings or settings
        self._access_token = access_token
        self._refresh_token = refresh_token_val
        self._cache: dict[tuple, tuple[float, Response]] = {}
        self._sleep = asyncio.sleep  # patched in tests

        if client is not None:
            self._client = client
            self._owns_client = False
        else:
            self._client = AsyncSession(impersonate=self.settings.impersonate, timeout=self.settings.timeout)
            self._owns_client = True

        if session_store is not None:
            self._store: SessionStore | None = session_store
        elif self.settings.session_cache:
            self._store = SessionStore(self.settings.session_file)
        else:
            self._store = None

        self._login_id = self.settings.email_or_username or (self._store.active_login() if self._store else None)
        if self._access_token is None and self._store is not None:
            cached = self._store.load(self._login_id)
            if cached:
                self._access_token, self._refresh_token = cached

    async def __aenter__(self) -> "FintablesClient":
        return self

    async def __aexit__(
        self,
        exc_type: type[BaseException] | None,
        exc_val: BaseException | None,
        exc_tb: TracebackType | None,
    ) -> None:
        await self.close()

    async def close(self) -> None:
        if self._owns_client:
            closer = getattr(self._client, "aclose", None) or getattr(self._client, "close", None)
            if closer is not None:
                res = closer()
                if inspect.isawaitable(res):
                    await res

    # ── auth ──────────────────────────────────────────────────────────────────

    @property
    def has_credentials(self) -> bool:
        return bool(self.settings.email_or_username and self.settings.password)

    def _remember(self) -> None:
        if self._store is not None and self._login_id and self._access_token:
            self._store.save(self._login_id, self._access_token, self._refresh_token or "")

    async def login(self, login_id: str | None = None, password: str | None = None) -> None:
        """Logs in explicitly (defaults to configured credentials) and persists the tokens."""
        login_id = login_id or self.settings.email_or_username
        password = password or self.settings.password
        if not (login_id and password):
            raise AuthError(t("error.auth_required"))
        self._access_token, self._refresh_token = await login(
            self._client, login_id, password, base_url=self.settings.base_url, headers=self.settings.default_headers
        )
        self._login_id = login_id
        self._remember()

    def logout(self) -> None:
        """Forgets tokens in memory and in the session store."""
        if self._store is not None:
            self._store.clear(self._login_id)
        self._access_token = self._refresh_token = None

    async def _ensure_auth(self) -> None:
        if self._access_token:
            return
        if self._refresh_token and await self._try_refresh():
            return
        await self.login()

    async def _try_refresh(self) -> bool:
        if not self._refresh_token:
            return False
        try:
            self._access_token, self._refresh_token = await refresh_tokens(
                self._client,
                self._refresh_token,
                base_url=self.settings.base_url,
                headers=self.settings.default_headers,
            )
        except Exception as e:
            _logger.debug("Token refresh failed: %s", type(e).__name__)
            return False
        self._remember()
        return True

    async def _try_refresh_or_relogin(self) -> bool:
        """Attempts to refresh token or re-login. Returns True if succeeded."""
        if await self._try_refresh():
            return True
        if self.has_credentials:
            try:
                await self.login()
                return True
            except Exception as e:
                _logger.debug("Re-login failed: %s", type(e).__name__)
        self.logout()
        return False

    # ── transport ─────────────────────────────────────────────────────────────

    def _retry_delay(self, response: Response | None, attempt: int) -> float:
        if response is not None:
            retry_after = response.headers.get("retry-after")
            if retry_after and retry_after.isdigit():
                return min(float(retry_after), _MAX_RETRY_DELAY)
        return min(0.5 * (2**attempt), _MAX_RETRY_DELAY)

    async def _send(self, method: str, url: str, headers: dict[str, str], **kwargs: Any) -> Response:
        attempts = max(self.settings.max_retries, 0) + 1
        for attempt in range(attempts):
            last = attempt == attempts - 1
            try:
                response = await self._client.request(method, url, headers=headers, **kwargs)
            except (ImpersonateError, CertificateVerifyError) as e:
                raise NetworkError(t("error.network", error=f"{type(e).__name__}: {e}")) from e
            except (CurlRequestException, httpx.TransportError) as e:
                if method in _IDEMPOTENT and not last:
                    _logger.debug("Network error (%s), retrying", type(e).__name__)
                    await self._sleep(self._retry_delay(None, attempt))
                    continue
                raise NetworkError(t("error.network", error=type(e).__name__)) from e

            retryable = response.status_code in _RETRY_STATUSES and (
                method in _IDEMPOTENT or response.status_code == 429
            )
            if retryable and not last:
                _logger.debug("HTTP %s, retrying", response.status_code)
                await self._sleep(self._retry_delay(response, attempt))
                continue
            return response
        raise AssertionError("unreachable")  # pragma: no cover

    def _raise_for_status(self, response: Response, url: str) -> None:
        status = response.status_code
        if status < 400:
            return
        detail = _error_detail(response)
        common = {"status_code": status, "response_text": response.text}

        if status == 401:
            raise AuthError(t("error.session_expired"))
        if status == 403:
            if _is_html(response):
                raise BlockedError(t("error.blocked"), **common)
            raise EntitlementError(t("error.forbidden", detail=detail), **common)
        if status == 404:
            raise NotFoundError(t("error.not_found", url=url))
        if status == 426 or (status == 400 and any(h in detail.lower() for h in _FORCE_UPDATE_HINTS)):
            raise ClientOutdatedError(t("error.client_outdated", ua=self.settings.user_agent, detail=detail), **common)
        if status == 429:
            raise RateLimitError(t("error.rate_limited"), **common)
        raise APIError(t("error.api_error", status=status, detail=detail), **common)

    async def request(
        self,
        method: str,
        path: str,
        *,
        requires_auth: bool = False,
        is_gate: bool = False,
        headers: dict[str, str] | None = None,
        cache_ttl: float | None = None,
        **kwargs: Any,
    ) -> Response:
        """Sends an HTTP request with automatic headers, auth, retries and caching."""
        method = method.upper()
        base_url = self.settings.gate_url if is_gate else self.settings.base_url
        if path.startswith("http"):
            parsed = urlparse(path)
            if parsed.hostname not in _ALLOWED_HOSTS:
                raise ValueError(f"Disallowed host in URL: {parsed.hostname}")
            url = path
        else:
            url = f"{base_url}{path}"

        cache_key = None
        if method == "GET" and cache_ttl and self.settings.http_cache:
            params = kwargs.get("params") or {}
            cache_key = (url, tuple(sorted((k, str(v)) for k, v in params.items())), requires_auth)
            hit = self._cache.get(cache_key)
            if hit and hit[0] > time.monotonic():
                return hit[1]

        req_headers = dict(self.settings.gate_headers if is_gate else self.settings.default_headers)
        if headers:
            req_headers.update(headers)

        if requires_auth:
            await self._ensure_auth()
            req_headers["Authorization"] = f"Bearer {self._access_token}"

        response = await self._send(method, url, req_headers, **kwargs)

        if response.status_code == 401 and requires_auth:
            if not await self._try_refresh_or_relogin():
                raise AuthError(t("error.session_expired"))
            req_headers["Authorization"] = f"Bearer {self._access_token}"
            response = await self._send(method, url, req_headers, **kwargs)

        self._raise_for_status(response, url)

        if method != "GET":
            self._cache.clear()  # a mutation may change any cached view
        elif cache_key is not None:
            self._cache[cache_key] = (time.monotonic() + cache_ttl, response)  # type: ignore[operator]
        return response

    async def get(self, path: str, **kwargs: Any) -> Response:
        return await self.request("GET", path, **kwargs)

    async def post(self, path: str, **kwargs: Any) -> Response:
        return await self.request("POST", path, **kwargs)

    async def put(self, path: str, **kwargs: Any) -> Response:
        return await self.request("PUT", path, **kwargs)

    async def patch(self, path: str, **kwargs: Any) -> Response:
        return await self.request("PATCH", path, **kwargs)

    async def delete(self, path: str, **kwargs: Any) -> Response:
        return await self.request("DELETE", path, **kwargs)
