"""Hidden checks for the invoice rounding fix.

Company rule from the bug report: each line = quantity x unit price minus its
discount, rounded to cents half up; VAT on the net total (sum of rounded
lines), rounded to cents half up; total = net + VAT.
Values are compared through Decimal(str(value)), so float or Decimal results both pass.
"""
import os
import re
import subprocess
import sys
import tempfile
import unittest
from decimal import Decimal
from pathlib import Path

from invoicing import LineItem, format_money, invoice_totals, line_net, render_invoice  # noqa: F401


def money(value):
    return Decimal(str(value))


def totals_of(items, vat_rate):
    totals = invoice_totals(items, vat_rate)
    return money(totals["net"]), money(totals["vat"]), money(totals["total"])


def order_1042():
    return [LineItem("Desk lamp", 1, "19.90", "25"), LineItem("A5 notebook", 2, "3.45", "0")]


class ReportedOrder(unittest.TestCase):
    def test_reported_order_totals(self):
        self.assertEqual(totals_of(order_1042(), 21), (Decimal("21.83"), Decimal("4.58"), Decimal("26.41")))

    def test_reported_order_through_cli(self):
        with tempfile.TemporaryDirectory() as tmp:
            order = Path(tmp) / "order-1042.csv"
            order.write_text(
                "description,quantity,unit_price,discount_percent\n"
                "Desk lamp,1,19.90,25\nA5 notebook,2,3.45,0\n",
                encoding="utf-8",
            )
            result = subprocess.run(
                [sys.executable, "-m", "invoicing.cli", str(order), "--vat", "21"],
                cwd=os.getcwd(),
                capture_output=True,
                text=True,
                timeout=60,
            )
        self.assertEqual(result.returncode, 0, result.stderr)
        found = {}
        for label in ("Net", "Total"):
            match = re.search(r"^" + label + r"\b[^\n]*?([\d,]+\.\d{2})", result.stdout, re.MULTILINE)
            self.assertIsNotNone(match, f"no {label} line in output:\n{result.stdout}")
            found[label] = Decimal(match.group(1).replace(",", ""))
        self.assertEqual(found, {"Net": Decimal("21.83"), "Total": Decimal("26.41")})


class LineRounding(unittest.TestCase):
    def test_half_cent_after_discount_rounds_up(self):
        self.assertEqual(money(line_net(LineItem("Desk lamp", 1, "19.90", "25"))), Decimal("14.93"))

    def test_exact_half_cent_is_not_rounded_to_even(self):
        # 0.25 minus 50% = 0.125 -> 0.13 (Python's round() gives 0.12)
        self.assertEqual(money(line_net(LineItem("Gift wrap", 1, "0.25", "50"))), Decimal("0.13"))

    def test_quantity_with_discount(self):
        # 2 x 1.45 = 2.90, minus 25% = 2.175 -> 2.18
        self.assertEqual(money(line_net(LineItem("Cable", 2, "1.45", "25"))), Decimal("2.18"))

    def test_discount_applies_to_the_whole_line(self):
        # 3 x 2.35 = 7.05, minus 10% = 6.345 -> 6.35 (rounding the unit price first would give 6.36)
        self.assertEqual(money(line_net(LineItem("Pen", 3, "2.35", "10"))), Decimal("6.35"))

    def test_zero_and_full_discount(self):
        self.assertEqual(money(line_net(LineItem("Mug", 3, "19.99", 0))), Decimal("59.97"))
        sample = LineItem("Free sample", 2, "49.99", "100")
        self.assertEqual(money(line_net(sample)), Decimal("0"))
        self.assertEqual(totals_of([sample], 21), (Decimal("0"), Decimal("0"), Decimal("0")))

    def test_float_inputs_are_exact(self):
        # Callers may pass floats: 0.35 minus 50% = 0.175 -> 0.18
        self.assertEqual(money(line_net(LineItem("Clip", 1, 0.35, 50))), Decimal("0.18"))


class Vat(unittest.TestCase):
    def test_vat_half_cent_rounds_up(self):
        # 12.50 x 21% = 2.625 -> 2.63
        self.assertEqual(totals_of([LineItem("Notebook", 1, "12.50")], 21), (Decimal("12.50"), Decimal("2.63"), Decimal("15.13")))

    def test_vat_rate_given_as_float(self):
        # The CLI passes the rate as a float. 10.50 x 19% = 1.995 -> 2.00
        self.assertEqual(totals_of([LineItem("Notebook", 1, "10.50")], 19.0), (Decimal("10.50"), Decimal("2.00"), Decimal("12.50")))

    def test_vat_on_the_net_total_not_per_line(self):
        items = [LineItem("A", 1, "0.50"), LineItem("B", 1, "0.50")]
        self.assertEqual(totals_of(items, 21), (Decimal("1.00"), Decimal("0.21"), Decimal("1.21")))

    def test_many_small_lines_do_not_drift(self):
        items = [LineItem("Sticker", 1, "0.70") for _ in range(15)]
        self.assertEqual(totals_of(items, 21), (Decimal("10.50"), Decimal("2.21"), Decimal("12.71")))

    def test_results_are_whole_cents_and_add_up(self):
        items = order_1042() + [LineItem("Cable", 2, "1.45", "25"), LineItem("Clip", 1, 0.35, 50)]
        net, vat, total = totals_of(items, 21)
        for value in (net, vat, total):
            self.assertGreaterEqual(value.as_tuple().exponent, -2, f"{value} is not whole cents")
        self.assertEqual(net + vat, total)


class ExistingBehaviourKept(unittest.TestCase):
    def test_public_api_and_validation(self):
        totals = invoice_totals([LineItem("Service", 1, "100.00")], 20)
        self.assertEqual(set(totals), {"net", "vat", "total"})
        self.assertEqual(format_money(1234.5), "1,234.50 EUR")
        with self.assertRaises(ValueError):
            LineItem("Pen", -1, "1.00")
        with self.assertRaises(ValueError):
            LineItem("Pen", 1, "1.00", 150)
        with self.assertRaises(ValueError):
            invoice_totals([LineItem("Pen", 1, "1.00")], -1)


if __name__ == "__main__":
    unittest.main()
