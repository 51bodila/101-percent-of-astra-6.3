"""Small client for the Parcel Tracker HTTP API."""

from .client import Client
from .errors import HttpError
from .ratelimit import SlidingWindowLimiter

__all__ = ["Client", "HttpError", "SlidingWindowLimiter"]
__version__ = "0.4.0"
