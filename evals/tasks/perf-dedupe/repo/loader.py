"""Read the CRM customer export."""

import csv

FIELDS = ("id", "name", "email", "phone")


def load_records(path):
    """Read the export (UTF-8 CSV with a header row) into a list of dicts."""
    with open(path, newline="", encoding="utf-8-sig") as f:
        reader = csv.DictReader(f)
        return [{key: row.get(key) or "" for key in FIELDS} for row in reader]
