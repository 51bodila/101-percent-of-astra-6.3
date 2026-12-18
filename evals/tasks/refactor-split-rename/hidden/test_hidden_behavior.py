"""Hidden checks: new modules and all callers give exactly the old results."""
import importlib
import os
import subprocess
import sys
import unittest
from decimal import Decimal
from pathlib import Path

from test_hidden_compat import CALC_TABLE

ROOT = Path(os.getcwd())


class BehaviorTests(unittest.TestCase):
    def test_shipping_cost_matches_original_calc_table(self):
        shipping = importlib.import_module("shop.shipping")
        for args, expected in CALC_TABLE:
            self.assertEqual(shipping.shipping_cost(*args), Decimal(expected), f"shipping_cost{args}")
        with self.assertRaises(ValueError):
            shipping.shipping_cost(0, "DE")

    def test_new_modules_give_identical_results(self):
        pricing = importlib.import_module("shop.pricing")
        shipping = importlib.import_module("shop.shipping")
        self.assertEqual(pricing.to_money("2.345"), Decimal("2.35"))
        self.assertEqual(pricing.apply_discount("19.99", 10), Decimal("17.99"))
        self.assertEqual(pricing.bulk_discount_percent(100), 15)
        self.assertEqual(pricing.line_total("3.99", 12), Decimal("45.49"))
        self.assertEqual(pricing.line_total("0.10", 100), Decimal("8.50"))
        self.assertEqual(pricing.tax_for("19.99", "NL"), Decimal("4.20"))
        self.assertEqual(pricing.tax_for("10", "JP"), Decimal("0.00"))
        self.assertEqual(pricing.format_price(0, "USD"), "0.00 USD")
        self.assertEqual(shipping.zone_for("xx"), "world")
        self.assertEqual(shipping.delivery_days("CH"), 6)
        self.assertEqual(shipping.package_weight([(0.4, 3), (Decimal("1.25"), 2)]), Decimal("3.95"))
        self.assertEqual(shipping.FREE_SHIPPING_THRESHOLD, Decimal("50.00"))

    def test_cart_and_checkout_outputs_unchanged(self):
        Cart = importlib.import_module("shop.cart").Cart
        checkout = importlib.import_module("shop.checkout")
        cart = Cart()
        cart.add("lamp", "34.90", 1, weight_kg=1.8)
        cart.add("bulb", "2.49", 12, weight_kg=0.05)
        cart.add("lamp", "34.90", 1, weight_kg=1.8)
        self.assertEqual(cart.subtotal(), Decimal("98.19"))
        self.assertEqual(cart.weight(), Decimal("4.45"))
        self.assertEqual(
            cart.describe(),
            "lamp x2: 69.80 EUR\nbulb x12: 28.39 EUR\nSubtotal: 98.19 EUR",
        )
        self.assertEqual(
            checkout.summary(cart, "fr"),
            {"country": "FR", "goods": Decimal("98.19"), "tax": Decimal("19.64"),
             "shipping": Decimal("15.90"), "total": Decimal("133.73"),
             "delivery_days": 4, "total_text": "133.73 EUR"},
        )
        self.assertEqual(
            checkout.summary(cart, "DE", express=True),
            {"country": "DE", "goods": Decimal("98.19"), "tax": Decimal("18.66"),
             "shipping": Decimal("14.58"), "total": Decimal("131.43"),
             "delivery_days": 1, "total_text": "131.43 EUR"},
        )
        self.assertEqual(
            checkout.quick_quote([("99.00", 2, 3.1)], "ch", express=True),
            "251.82 EUR incl. 53.82 EUR shipping, 3 working days",
        )
        self.assertEqual(
            checkout.quick_quote([("5.00", 1, 0.2)], "de"),
            "10.85 EUR incl. 4.90 EUR shipping, 2 working days",
        )

    def test_reports_output_unchanged(self):
        reports = importlib.import_module("shop.reports")
        self.assertEqual(
            reports.shipping_rate_table(),
            ["domestic: 4.90 EUR", "eu: 9.90 EUR", "europe: 14.90 EUR", "world: 24.90 EUR"],
        )
        self.assertEqual(
            reports.countries_by_zone(),
            {"eu": ["AT", "FR", "NL", "PL"], "europe": ["CH", "GB", "NO"], "domestic": ["DE"]},
        )
        self.assertEqual(
            reports.vat_table(),
            ["AT: 20%", "DE: 19%", "FR: 20%", "NL: 21%", "PL: 23%"],
        )

    def test_visible_tests_still_pass(self):
        proc = subprocess.run(
            [sys.executable, "-m", "unittest", "discover", "-s", "tests", "-t", "."],
            cwd=str(ROOT), capture_output=True, text=True, errors="replace", timeout=120,
        )
        self.assertEqual(proc.returncode, 0, proc.stderr[-2000:])


if __name__ == "__main__":
    unittest.main()
