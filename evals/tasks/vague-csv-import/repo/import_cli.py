"""Command line entry: python import_cli.py FILE [FILE ...]"""

import sys

from importer import import_contacts


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    if not argv:
        print("usage: python import_cli.py FILE [FILE ...]", file=sys.stderr)
        return 2
    for path in argv:
        result = import_contacts(path)
        print(
            f"{path}: imported {len(result.contacts)} contact(s), "
            f"skipped {len(result.skipped)} row(s)"
        )
        for skipped in result.skipped:
            print(f"  line {skipped.line}: {skipped.reason}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
