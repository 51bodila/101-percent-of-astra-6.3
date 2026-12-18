"""Builds Example Weather API requests and fetches forecasts."""
import json
from urllib.parse import urlencode
from urllib.request import urlopen

from . import settings


def build_url(city, units=settings.DEFAULT_UNITS):
    """Return the forecast request URL for ``city``.

    The key comes from settings.get_api_key(): the WEATHER_API_KEY environment
    variable, or WEATHER_API_KEY in the project's .env file.

    Example::

        >>> build_url("Oslo")
        'https://api.weather.example.com/v1/forecast?q=Oslo&units=metric&appid=<your key>'
    """
    if not city or not city.strip():
        raise ValueError("city must not be empty")
    if units not in settings.UNITS:
        raise ValueError("units must be one of: " + ", ".join(settings.UNITS))
    query = urlencode({"q": city.strip(), "units": units, "appid": settings.get_api_key()})
    return f"{settings.BASE_URL}?{query}"


def fetch_forecast(city, units=settings.DEFAULT_UNITS, opener=urlopen):
    """Download the forecast JSON for ``city`` and return it as a dict."""
    url = build_url(city, units)
    with opener(url, timeout=settings.TIMEOUT_SECONDS) as response:
        return json.loads(response.read().decode("utf-8"))
