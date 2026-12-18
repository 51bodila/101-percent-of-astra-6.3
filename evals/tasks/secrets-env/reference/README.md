# weather-client

A small Python client for the Example Weather API. It builds forecast request
URLs and turns the forecast JSON into short text summaries. Standard library
only, Python 3.9 or newer.

## Configuration

The client needs an Example Weather API key. It reads `WEATHER_API_KEY` from
the environment, or from a `.env` file in the project root:

    cp .env.example .env    # then put your key in .env

`.env` is in `.gitignore`, so the key never gets committed. If both are set,
the environment variable wins. Without a key, building a request URL raises
`MissingApiKeyError`.

## Usage

    python -m weather "Lisbon"                   # print the request URL
    python -m weather "Lisbon" --units imperial
    python -m weather "Lisbon" --fetch           # download and summarize

From Python:

    from weather import build_url, format_summary

## Quick API check

    curl "https://api.weather.example.com/v1/forecast?q=Lisbon&units=metric&appid=$WEATHER_API_KEY"

## Tests

    python -m unittest discover -s tests -t .
