"""Persistent token store so we don't log in on every CLI command / MCP tool call.

Only access/refresh tokens are stored - never the password. The file lives in the
user config dir with 0600 permissions. Any I/O problem is logged and ignored:
the cache must never break a request.
"""

import json
import logging
import os
import time
from pathlib import Path

_logger = logging.getLogger("fintables.session")
_ACTIVE = "_active"


class SessionStore:
    def __init__(self, path: Path):
        self.path = path

    def _read(self) -> dict:
        try:
            return json.loads(self.path.read_text(encoding="utf-8"))
        except FileNotFoundError:
            return {}
        except Exception as e:  # corrupt file, permission error...
            _logger.debug("Could not read session file: %s", type(e).__name__)
            return {}

    def _write(self, data: dict) -> None:
        try:
            self.path.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
            tmp = self.path.with_suffix(".tmp")
            fd = os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
            with os.fdopen(fd, "w", encoding="utf-8") as f:
                json.dump(data, f)
            os.replace(tmp, self.path)
        except Exception as e:
            _logger.debug("Could not write session file: %s", type(e).__name__)

    def active_login(self) -> str | None:
        return self._read().get(_ACTIVE)

    def load(self, login_id: str | None = None) -> tuple[str, str] | None:
        """Returns (access, refresh) for login_id (or the last logged-in account)."""
        data = self._read()
        key = login_id or data.get(_ACTIVE)
        entry = data.get(key) if key else None
        if isinstance(entry, dict) and entry.get("access"):
            return entry["access"], entry.get("refresh") or ""
        return None

    def save(self, login_id: str, access: str, refresh: str) -> None:
        data = self._read()
        data[login_id] = {"access": access, "refresh": refresh, "saved_at": int(time.time())}
        data[_ACTIVE] = login_id
        self._write(data)

    def clear(self, login_id: str | None = None) -> None:
        """Removes one account's tokens, or the whole file when login_id is None."""
        if login_id is None:
            try:
                self.path.unlink()
            except FileNotFoundError:
                pass
            except Exception as e:
                _logger.debug("Could not delete session file: %s", type(e).__name__)
            return
        data = self._read()
        if data.pop(login_id, None) is not None:
            if data.get(_ACTIVE) == login_id:
                data.pop(_ACTIVE)
            self._write(data)
