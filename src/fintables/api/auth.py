from typing import Any

from fintables.config import settings
from fintables.exceptions import AuthError, BlockedError
from fintables.i18n import t


def _headers(extra: dict[str, str] | None) -> dict[str, str]:
    headers = {**settings.default_headers, "Content-Type": "application/json"}
    if extra:
        headers.update(extra)
    return headers


def _extract_tokens(resp: Any) -> tuple[str, str] | None:
    if resp.status_code != 200:
        return None
    data = resp.json()
    access = data.get("access") or data.get("access_token")
    if not access:
        return None
    return access, data.get("refresh") or data.get("refresh_token") or ""


def _is_challenge(resp: Any) -> bool:
    """True when Cloudflare answered with an HTML challenge page instead of the API."""
    if resp.status_code != 403:
        return False
    ctype = (getattr(resp, "headers", {}).get("content-type") or "").lower()
    text = (getattr(resp, "text", "") or "").lstrip().lower()
    return "text/html" in ctype or text.startswith(("<!doctype", "<html"))


def _detail(resp: Any) -> str:
    try:
        body = resp.json()
        if isinstance(body, dict) and body.get("detail"):
            return str(body["detail"])
    except Exception:
        pass
    return (getattr(resp, "text", "") or "")[:200] or f"HTTP {resp.status_code}"


async def login(
    client: Any,
    email: str,
    password: str,
    base_url: str | None = None,
    headers: dict[str, str] | None = None,
) -> tuple[str, str]:
    """Logs in using email/password and returns (access_token, refresh_token)."""
    url = f"{base_url or settings.base_url}/auth/token/"
    req_headers = _headers(headers)
    try:
        resp = await client.post(url, json={"email": email, "password": password}, headers=req_headers)
        tokens = _extract_tokens(resp)
        # Older accounts authenticate with "username" instead of "email".
        if tokens is None and resp.status_code == 400 and "username" in (getattr(resp, "text", "") or ""):
            resp = await client.post(url, json={"username": email, "password": password}, headers=req_headers)
            tokens = _extract_tokens(resp)
    except Exception as e:
        raise AuthError(t("error.login_request_failed", error=type(e).__name__)) from e

    if tokens is None:
        if _is_challenge(resp):
            raise BlockedError(t("error.blocked"), status_code=resp.status_code, response_text=resp.text)
        raise AuthError(t("error.login_failed", detail=_detail(resp)))
    return tokens


async def refresh_token(
    client: Any,
    refresh: str,
    base_url: str | None = None,
    headers: dict[str, str] | None = None,
) -> str:
    """Refreshes access_token using refresh_token."""
    access, _ = await refresh_tokens(client, refresh, base_url=base_url, headers=headers)
    return access


async def refresh_tokens(
    client: Any,
    refresh: str,
    base_url: str | None = None,
    headers: dict[str, str] | None = None,
) -> tuple[str, str]:
    """Like refresh_token, but returns (access, refresh); refresh is rotated if the API sends a new one."""
    try:
        resp = await client.post(
            f"{base_url or settings.base_url}/auth/token/refresh/",
            json={"refresh": refresh},
            headers=_headers(headers),
        )
    except Exception as e:
        raise AuthError(t("error.refresh_failed", error=type(e).__name__)) from e

    tokens = _extract_tokens(resp)
    if tokens is None:
        raise AuthError(t("error.refresh_unsuccessful"))
    access, new_refresh = tokens
    return access, new_refresh or refresh
