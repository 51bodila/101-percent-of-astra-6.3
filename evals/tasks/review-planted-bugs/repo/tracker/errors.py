"""Errors raised by the tracker client."""


class HttpError(Exception):
    """The API answered with an error status (4xx or 5xx)."""

    def __init__(self, status, body=""):
        super().__init__(f"HTTP {status}: {body}".strip())
        self.status = status
        self.body = body

    @property
    def retryable(self):
        return self.status == 429 or self.status >= 500
