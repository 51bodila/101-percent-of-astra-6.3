"""HTTP client for the Parcel Tracker API.

The transport is injected so the client can be tested without a network:
transport(method, url, headers) must return (status, body_text).
"""

import json
import time

from .errors import HttpError
from .ratelimit import SlidingWindowLimiter
from .retry import retry

USER_AGENT = "parcel-tracker-client/0.4"


class Client:
    def __init__(self, base_url, transport, api_key=None, limiter=None,
                 retries=3, history=[], sleep=time.sleep):
        self.base_url = base_url.rstrip("/")
        self.transport = transport
        self.api_key = api_key
        # The API allows 10 requests per second per key.
        self.limiter = limiter or SlidingWindowLimiter(limit=10, window=1.0)
        self.retries = retries
        self.history = history
        self._sleep = sleep

    def _headers(self):
        headers = {"Accept": "application/json", "User-Agent": USER_AGENT}
        if self.api_key:
            headers["Authorization"] = f"Bearer {self.api_key}"
        return headers

    def _wait_for_slot(self):
        while not self.limiter.allow():
            self._sleep(self.limiter.window / 10)

    def _send(self, method, path):
        self._wait_for_slot()
        url = f"{self.base_url}{path}"
        self.history.append((method, url))
        status, body = self.transport(method, url, self._headers())
        if status >= 400:
            raise HttpError(status, body)
        return json.loads(body) if body else {}

    def get_status(self, tracking_id):
        """Return the latest status of a parcel as a dict."""
        try:
            return retry(lambda: self._send("GET", f"/v1/parcels/{tracking_id}"),
                         attempts=self.retries, sleep=self._sleep)
        except Exception:
            return None

    def list_events(self, tracking_id):
        """Return the list of scan events for a parcel."""
        data = retry(lambda: self._send("GET", f"/v1/parcels/{tracking_id}/events"),
                     attempts=self.retries, sleep=self._sleep)
        return data.get("events", [])
