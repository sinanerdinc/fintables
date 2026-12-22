# Changelog

## 0.2.1 — 2026-12-22

### Added
- Docker image on `ghcr.io/sinanerdinc/fintables` (amd64/arm64), published on every release. Runs the MCP
  server over HTTP on port 8000 by default; the session is kept in the `/data` volume.
- `AGENTS.md`: step-by-step guide that lets an AI assistant install fintables and connect it to Claude Desktop,
  Claude Code or Cursor. The user logs in in their own terminal, so the password never reaches the model.

### Fixed
- A Cloudflare challenge during login raises `BlockedError` instead of a misleading
  "check your FINTABLES_EMAIL and FINTABLES_PASSWORD" `AuthError`.

### Changed
- PyPI releases use Trusted Publishing (OIDC); `PYPI_API_TOKEN` is no longer needed.
- GitHub Actions moved to Node 24 versions.

## 0.2.0 — 2026-12-22

### Added
- `src/fintables/mobile_client.json`: single source of truth for the mobile app identity
  (`build_number`, `build_version`, TLS `impersonate` profile). Now `337 (2.29.7)`.
- "Bump mobile client & release" GitHub workflow and `scripts/bump_mobile_client.py` to ship a
  forced app update as a one-click patch release.
- `fintables auth login | logout | status`. Tokens are stored in `~/.config/fintables/session.json`
  (0600) and reused across CLI runs and MCP calls; the password is never stored.
- HTTP client: retries with backoff for 429/5xx/network errors, in-process GET cache, refresh-token rotation.
- Typed errors: `EntitlementError` (Pro/Evo-only data), `BlockedError` (Cloudflare), `ClientOutdatedError`
  (force update), `RateLimitError`, `NetworkError`, `AmbiguousError`.
- `resolve_portfolio()` in the SDK; MCP portfolio tools accept a portfolio title as well as a UUID.
- `fintables mcp --allow-write` / `FINTABLES_MCP_ALLOW_WRITE`, `--transport http`.
- CI on every push/PR (Python 3.11–3.13) and a daily live API drift check (`e2e.yml`).

### Changed
- **MCP server is read-only by default.** Account-modifying tools need `--allow-write` and carry
  `readOnlyHint` / `destructiveHint` annotations.
- MCP tools return compact, LLM-oriented output (statements trimmed to the requested periods,
  EditorJS converted to text, images and empty fields dropped). `get_financial_statements` gained
  `sheet`, `periods`, `quarterly`; `get_news_feed` gained `cursor` and defaults to 10 items.
- `--output json` is now the raw API data regardless of `--lang`.
- `--output` only accepts `table` or `json`.
- `fintables portfolio delete` asks for confirmation (`-y` to skip).
- `FINTABLES_EMAIL` is the documented credential variable (`FINTABLES_USERNAME` still works).
- `.env` is read from `~/.config/fintables/.env` and the current directory (the old path relative to
  the installed package never worked after `pip install`).
- Search no longer silently falls back between three backends.
- Models tolerate missing blocks and unknown feed item types instead of failing the whole response.
- Live tests are marked `e2e`, excluded from the default run and from the release pipeline; they no
  longer modify the user's existing portfolios or mark notifications as read.

### Removed
- Hard-coded `Host` header (made `FINTABLES_BASE_URL` overrides ineffective) and the plain-httpx
  fallback (the API is behind Cloudflare and needs curl_cffi).
