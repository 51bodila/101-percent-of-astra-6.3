"""Command line entry point: python -m weather CITY [--units metric|imperial] [--fetch]."""
import argparse
import sys

from . import settings
from .client import build_url, fetch_forecast
from .summary import format_summary


def main(argv=None):
    parser = argparse.ArgumentParser(prog="weather", description="Example Weather API client")
    parser.add_argument("city")
    parser.add_argument("--units", choices=settings.UNITS, default=settings.DEFAULT_UNITS)
    parser.add_argument("--fetch", action="store_true",
                        help="download the forecast instead of printing the URL")
    args = parser.parse_args(argv)
    try:
        if args.fetch:
            print(format_summary(fetch_forecast(args.city, args.units), args.units))
        else:
            print(build_url(args.city, args.units))
    except settings.MissingApiKeyError as exc:
        print(f"weather: {exc}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
