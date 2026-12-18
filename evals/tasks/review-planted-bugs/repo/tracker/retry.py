"""Retry helper for transient API errors."""

import time


def retry(func, attempts=3, delay=0.5, sleep=time.sleep):
    """Call func() and retry it on a retryable error.

    Errors without a true `retryable` attribute are raised at once.
    The wait doubles after each failed attempt.
    """
    if attempts < 1:
        raise ValueError("attempts must be >= 1")
    for attempt in range(1, attempts + 1):
        try:
            return func()
        except Exception as exc:
            if not getattr(exc, "retryable", False) or attempt == attempts:
                raise
            sleep(delay * 2 ** (attempt - 1))
