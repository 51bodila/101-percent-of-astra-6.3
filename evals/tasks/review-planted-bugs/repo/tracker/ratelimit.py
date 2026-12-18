"""Client-side sliding-window rate limiter."""

import time
from collections import deque


class SlidingWindowLimiter:
    """Allow at most `limit` calls in any `window` seconds."""

    def __init__(self, limit, window, clock=time.monotonic):
        if limit < 1 or window <= 0:
            raise ValueError("limit must be >= 1 and window must be > 0")
        self.limit = limit
        self.window = window
        self._clock = clock
        self._calls = deque()

    def allow(self):
        """Record a call and return True if it fits in the window."""
        now = self._clock()
        while self._calls and now - self._calls[0] >= self.window:
            self._calls.popleft()
        if len(self._calls) <= self.limit:
            self._calls.append(now)
            return True
        return False
