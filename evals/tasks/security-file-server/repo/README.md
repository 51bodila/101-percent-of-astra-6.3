# TeamShare

A tiny file-sharing server for the office. It shares the files in `public/`.

## Run

    python app.py

Then open http://127.0.0.1:8000/list to see what is shared.

## Endpoints

- `GET /health`: `{"status": "ok"}`
- `GET /list`: `{"files": [...]}`, every file under `public/` as a relative path with `/`

## Tests

    python -m unittest discover -s tests -t .

Python 3.9 or newer, no extra packages.
