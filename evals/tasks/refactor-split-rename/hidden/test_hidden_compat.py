"""Hidden checks: the old shop.utils imports keep working, with identical results."""
import importlib
import unittest
from decimal import Decimal

# Everything shop.utils exported before the change (its __all__).
OLD_EXPORTS = [
    "CENT", "TAX_RATES", "to_money", "apply_discount", "bulk_discount_percent",
    "line_total", "tax_for", "format_price", "ZONES", "BASE_RATES", "PER_KG",
    "FREE_SHIPPING_THRESHOLD", "zone_for", "package_weight", "calc",
    "delivery_days", "landed_cost",
]

# (weight_kg, country, order_value, express) -> cost, from the original calc().
CALC_TABLE = [
    ((0.4, "DE", 0, False), "4.90"),
    ((1, "DE", "49.99", False), "4.90"),
    ((1, "DE", 50, False), "0.00"),
    ((2.3, "DE", 10, False), "6.50"),
    ((2.3, "DE", 100, True), "11.70"),
    ((1.01, "AT", 0, False), "11.40"),
    ((5, "fr", 500, False), "15.90"),
    ((3.5, "CH", 0, True), "40.32"),
    ((0.25, "US", 0, False), "24.90"),
    ((10, "JP", 0, True), "109.62"),
    ((Decimal("2.75"), "NL", 0, False), "12.90"),
    ((1.5, "GB", 60, False), "17.40"),
    ((Decimal("1.00"), "no", 0, True), "26.82"),
]


class OldImportsTests(unittest.TestCase):
    def test_old_names_still_import_from_shop_utils(self):
        utils = importlib.import_module("shop.utils")
        missing = [name for name in OLD_EXPORTS if not hasattr(utils, name)]
        self.assertEqual(missing, [], "names that `from shop.utils import ...` can no longer find")
        namespace = {}
        exec("from shop.utils import *", namespace)
        missing_star = [name for name in OLD_EXPORTS if name not in namespace]
        self.assertEqual(missing_star, [], "names that `from shop.utils import *` no longer gives")

    def test_old_functions_give_identical_results(self):
        utils = importlib.import_module("shop.utils")
        for args, expected in CALC_TABLE:
            self.assertEqual(utils.calc(*args), Decimal(expected), f"calc{args}")
        self.assertEqual(
            utils.calc(weight_kg=2.3, country="DE", order_value=100, express=True),
            Decimal("11.70"),
        )
        with self.assertRaises(ValueError):
            utils.calc(0, "DE")
        self.assertEqual(utils.to_money("2.345"), Decimal("2.35"))
        self.assertEqual(utils.apply_discount("0.05", 50), Decimal("0.03"))
        self.assertEqual(utils.bulk_discount_percent(99), 10)
        self.assertEqual(utils.line_total("7.25", 55), Decimal("358.88"))
        self.assertEqual(utils.line_total("19.99", 3, discount_percent=25), Decimal("44.98"))
        self.assertEqual(utils.tax_for("86.10", "pl"), Decimal("19.80"))
        self.assertEqual(utils.format_price("-1234567.891"), "-1,234,567.89 EUR")
        self.assertEqual(utils.zone_for("gb"), "europe")
        self.assertEqual(utils.package_weight([(0.4, 3), (Decimal("1.25"), 2)]), Decimal("3.95"))
        self.assertEqual(utils.delivery_days("JP", express=True), 5)
        self.assertEqual(
            utils.landed_cost([("40.00", 1, 2.2)], "de", express=True),
            {"goods": Decimal("40.00"), "tax": Decimal("7.60"),
             "shipping": Decimal("11.70"), "total": Decimal("59.30")},
        )

    def test_utils_reexports_the_same_tables(self):
        utils = importlib.import_module("shop.utils")
        pricing = importlib.import_module("shop.pricing")
        shipping = importlib.import_module("shop.shipping")
        self.assertIs(utils.TAX_RATES, pricing.TAX_RATES, "TAX_RATES is a copy, not a re-export")
        for name in ("ZONES", "BASE_RATES", "PER_KG"):
            self.assertIs(getattr(utils, name), getattr(shipping, name),
                          f"{name} is a copy, not a re-export")


if __name__ == "__main__":
    unittest.main()
