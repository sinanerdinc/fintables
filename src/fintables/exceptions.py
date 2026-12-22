class FintablesError(Exception):
    """Base exception for fintables."""


class AuthError(FintablesError):
    """Raised when authentication fails or token is missing/expired."""


class NotFoundError(FintablesError):
    """Raised when the requested resource (e.g. company, symbol) is not found."""


class AmbiguousError(FintablesError):
    """Raised when a name matches more than one resource (e.g. two portfolios with the same title)."""


class NetworkError(FintablesError):
    """Raised when the API could not be reached (DNS, timeout, connection reset...)."""


class APIError(FintablesError):
    """Raised when API returns an unexpected error."""

    def __init__(self, message: str, status_code: int | None = None, response_text: str | None = None):
        super().__init__(message)
        self.status_code = status_code
        self.response_text = response_text


class EntitlementError(APIError):
    """Raised when the account's membership plan does not include the requested data (HTTP 403)."""


class RateLimitError(APIError):
    """Raised when the API keeps answering 429 after retries."""


class BlockedError(APIError):
    """Raised when the request is blocked before reaching the API (e.g. Cloudflare challenge page)."""


class ClientOutdatedError(APIError):
    """Raised when the API demands a newer mobile app (force update, HTTP 426)."""
