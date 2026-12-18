# weather-client

A small Python client for the Example Weather API. It builds forecast request
URLs and turns the forecast JSON into short text summaries. Standard library
only, Python 3.9 or newer.

## Usage

    python -m weather "Lisbon"                   # print the request URL
    python -m weather "Lisbon" --units imperial
    python -m weather "Lisbon" --fetch           # download and summarize

From Python:

    from weather import build_url, format_summary

## Quick API check

    curl "https://api.weather.example.com/v1/forecast?q=Lisbon&units=metric&appid=wk_live_7Hq2Lx9Pz4Rt8Vb3Nc6Md1Ks"

## Tests

    python -m unittest discover -s tests -t .
