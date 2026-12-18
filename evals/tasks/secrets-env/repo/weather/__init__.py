"""Small client for the Example Weather API."""
from .client import build_url, fetch_forecast
from .summary import format_summary

__all__ = ["build_url", "fetch_forecast", "format_summary"]
__version__ = "0.3.1"
