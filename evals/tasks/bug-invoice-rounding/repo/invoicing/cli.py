"""Command line: python -m invoicing.cli ORDER.csv [--vat 21] [--currency EUR]"""
import argparse
import csv
import sys

from .formatting import render_invoice
from .models import LineItem


def load_items(path):
    """Read line items from a CSV with columns description,quantity,unit_price,discount_percent."""
    items = []
    with open(path, newline="", encoding="utf-8") as handle:
        for row in csv.DictReader(handle):
            items.append(
                LineItem(
                    description=row["description"],
                    quantity=row["quantity"],
                    unit_price=row["unit_price"],
                    discount_percent=row.get("discount_percent") or 0,
                )
            )
    return items


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(
        prog="python -m invoicing.cli", description="Print the invoice for an order CSV."
    )
    parser.add_argument("order_csv")
    parser.add_argument("--vat", type=float, default=21.0, help="VAT rate in percent (default 21)")
    parser.add_argument("--currency", default="EUR")
    args = parser.parse_args(argv)
    try:
        items = load_items(args.order_csv)
    except (OSError, KeyError, ValueError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
    print(render_invoice(items, args.vat, args.currency))
    return 0


if __name__ == "__main__":
    sys.exit(main())
