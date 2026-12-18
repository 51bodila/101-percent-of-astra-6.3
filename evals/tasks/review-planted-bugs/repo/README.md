# parcel-tracker-client

Small Python client for the Parcel Tracker HTTP API. Standard library only.

```python
from tracker import Client

client = Client("https://api.parceltracker.example", transport=my_transport, api_key="...")
client.get_status("PX123")
```

`transport(method, url, headers)` returns `(status, body_text)`, so the tests run without a network.

- The API allows 10 requests per second per key.
- Error answers from the API raise `tracker.HttpError`.

Run the tests:

```
python -m unittest discover -s tests -t .
```
