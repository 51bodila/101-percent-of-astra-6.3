"""Import contacts from CSV files into the address book."""

from dataclasses import dataclass, field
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


def import_contacts(path):
    """Read a CSV file with name, email and phone columns.

    Rows without a usable email are not imported. They are reported in
    ``skipped`` with their line number in the file (the header is line 1)
    and the reason: "missing email" or "invalid email".
    """
    result = ImportResult()
    with open(path, encoding="utf-8") as f:
        lines = f.read().splitlines()
    if not lines:
        return result

    header = [h.strip() for h in lines[0].split(",")]
    for line_no, line in enumerate(lines[1:], start=2):
        values = line.split(",")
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
