"""Builds Example Weather API requests and fetches forecasts."""
import json
from urllib.parse import urlencode
from urllib.request import urlopen

from . import settings


def build_url(city, units=settings.DEFAULT_UNITS):
    """Return the forecast request URL for ``city``.

    Example::

        >>> build_url("Oslo")
        'https://api.weather.example.com/v1/forecast?q=Oslo&units=metric&appid=wk_live_7Hq2Lx9Pz4Rt8Vb3Nc6Md1Ks'
    """
    if not city or not city.strip():
        raise ValueError("city must not be empty")
    if units not in settings.UNITS:
        raise ValueError("units must be one of: " + ", ".join(settings.UNITS))
    query = urlencode({"q": city.strip(), "units": units, "appid": settings.API_KEY})
    return f"{settings.BASE_URL}?{query}"


def fetch_forecast(city, units=settings.DEFAULT_UNITS, opener=urlopen):
    """Download the forecast JSON for ``city`` and return it as a dict."""
    url = build_url(city, units)
    with opener(url, timeout=settings.TIMEOUT_SECONDS) as response:
        return json.loads(response.read().decode("utf-8"))
