"""Print the duplicate customer groups found in a CRM export.

Usage: python report.py EXPORT.csv
"""

import sys

from dedupe import find_duplicate_groups
from loader import load_records


def format_groups(groups):
    lines = [f"group {number}: {', '.join(ids)}" for number, ids in enumerate(groups, start=1)]
    lines.append(f"{len(groups)} groups, {sum(len(ids) for ids in groups)} records")
    return "\n".join(lines)


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    if len(argv) != 1:
        print("usage: python report.py EXPORT.csv", file=sys.stderr)
        return 2
    records = load_records(argv[0])
    print(format_groups(find_duplicate_groups(records)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
