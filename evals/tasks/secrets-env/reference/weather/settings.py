"""Settings for the Example Weather API client.

The API key is never stored in the code. It comes from the WEATHER_API_KEY
environment variable, or from a .env file in the project root. If both are
set, the environment variable wins.
"""
import os
from pathlib import Path

BASE_URL = "https://api.weather.example.com/v1/forecast"
DEFAULT_UNITS = "metric"
UNITS = ("metric", "imperial")
TIMEOUT_SECONDS = 10

API_KEY_ENV_VAR = "WEATHER_API_KEY"
PROJECT_ROOT = Path(__file__).resolve().parent.parent
DOTENV_PATH = PROJECT_ROOT / ".env"


class MissingApiKeyError(RuntimeError):
    """Raised when no API key is configured."""


def parse_dotenv(text):
    """Parse KEY=value lines: comments, blank lines, export, quotes, spaces."""
    values = {}
    for raw in text.splitlines():
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        if line.startswith("export "):
            line = line[len("export "):].lstrip()
        key, sep, value = line.partition("=")
        if not sep:
            continue
        key = key.strip()
        value = value.strip()
        if len(value) >= 2 and value[0] == value[-1] and value[0] in "\"'":
            value = value[1:-1]
        elif " #" in value:
            value = value.split(" #", 1)[0].rstrip()
        if key:
            values[key] = value
    return values


def read_dotenv(path=None):
    """Return the variables in the .env file, or {} if there is none."""
    path = DOTENV_PATH if path is None else Path(path)
    try:
        text = path.read_text(encoding="utf-8-sig")
    except (FileNotFoundError, NotADirectoryError):
        return {}
    return parse_dotenv(text)


def get_api_key(dotenv_path=None):
    """Return the API key, or raise MissingApiKeyError with a clear message."""
    key = os.environ.get(API_KEY_ENV_VAR, "").strip()
    if key:
        return key
    key = read_dotenv(dotenv_path).get(API_KEY_ENV_VAR, "").strip()
    if key:
        return key
    raise MissingApiKeyError(
        f"{API_KEY_ENV_VAR} is missing. Set the {API_KEY_ENV_VAR} environment "
        f"variable or add {API_KEY_ENV_VAR}=your-key to the .env file in the "
        f"project root (see .env.example)."
    )
