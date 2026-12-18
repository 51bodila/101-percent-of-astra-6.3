"""Import contacts from CSV files into the address book."""

import csv
import io
from dataclasses import dataclass, field
from pathlib import Path
from typing import List


@dataclass(frozen=True)
class Contact:
    name: str
    email: str
    phone: str


@dataclass(frozen=True)
class Skipped:
    line: int
    reason: str


@dataclass
class ImportResult:
    contacts: List[Contact] = field(default_factory=list)
    skipped: List[Skipped] = field(default_factory=list)


# Header spellings seen in customer files, after trimming and lowercasing.
HEADER_ALIASES = {"e-mail": "email"}


def _column_key(header):
    key = header.strip().lower()
    return HEADER_ALIASES.get(key, key)


def _guess_delimiter(text):
    # Excel in many European locales exports with semicolons. Decide from the
    # header line, because data values may contain commas.
    for line in text.splitlines():
        if line.strip():
            return ";" if line.count(";") > line.count(",") else ","
    return ","


def import_contacts(path):
    """Read a CSV file with name, email and phone columns.

    Handles a UTF-8 byte order mark, comma or semicolon delimiters, quoted
    values with commas or line breaks, blank lines, and header names that
    differ in case or spacing ("E-mail" counts as email).

    Rows without a usable email are not imported. They are reported in
    ``skipped`` with their line number in the file (the header is line 1)
    and the reason: "missing email" or "invalid email".
    """
    result = ImportResult()
    text = Path(path).read_text(encoding="utf-8-sig")
    if not text.strip():
        return result

    reader = csv.reader(io.StringIO(text, newline=""), delimiter=_guess_delimiter(text))
    header = None
    for values in reader:
        if not any(v.strip() for v in values):
            continue  # blank line
        if header is None:
            header = [_column_key(h) for h in values]
            continue
        line_no = reader.line_num
        row = dict(zip(header, values))
        name = row.get("name", "").strip()
        email = row.get("email", "").strip()
        phone = row.get("phone", "").strip()
        if not email:
            result.skipped.append(Skipped(line_no, "missing email"))
            continue
        if "@" not in email:
            result.skipped.append(Skipped(line_no, "invalid email"))
            continue
        result.contacts.append(Contact(name, email, phone))
    return result
