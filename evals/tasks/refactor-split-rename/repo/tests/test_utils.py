import unittest
from decimal import Decimal

from shop.utils import (
    apply_discount,
    bulk_discount_percent,
    calc,
    delivery_days,
    format_price,
    line_total,
    tax_for,
    to_money,
    zone_for,
)


class PricingTests(unittest.TestCase):
    def test_to_money_rounds_half_up(self):
        self.assertEqual(to_money("2.345"), Decimal("2.35"))
        self.assertEqual(to_money(1), Decimal("1.00"))

    def test_discount(self):
        self.assertEqual(apply_discount("19.99", 10), Decimal("17.99"))
        with self.assertRaises(ValueError):
            apply_discount("10", 120)

    def test_bulk_discount_tiers(self):
        self.assertEqual(bulk_discount_percent(9), 0)
        self.assertEqual(bulk_discount_percent(10), 5)
        self.assertEqual(bulk_discount_percent(50), 10)
        self.assertEqual(bulk_discount_percent(100), 15)

    def test_line_total_uses_bulk_discount(self):
        self.assertEqual(line_total("2.00", 10), Decimal("19.00"))
        self.assertEqual(line_total("2.00", 10, discount_percent=0), Decimal("20.00"))

    def test_tax(self):
        self.assertEqual(tax_for("100.00", "de"), Decimal("19.00"))
        self.assertEqual(tax_for("100.00", "US"), Decimal("0.00"))

    def test_format_price(self):
        self.assertEqual(format_price("1234.5"), "1,234.50 EUR")


class ShippingTests(unittest.TestCase):
    def test_zone(self):
        self.assertEqual(zone_for("de"), "domestic")
        self.assertEqual(zone_for("JP"), "world")

    def test_domestic_free_from_threshold(self):
        self.assertEqual(calc(1, "DE", order_value=50), Decimal("0.00"))
        self.assertEqual(calc(1, "DE", order_value=49), Decimal("4.90"))

    def test_started_kilograms(self):
        self.assertEqual(calc(2.3, "DE"), Decimal("6.50"))

    def test_express_is_never_free(self):
        self.assertEqual(calc(1, "DE", order_value=500, express=True), Decimal("8.82"))

    def test_delivery_days(self):
        self.assertEqual(delivery_days("FR"), 4)
        self.assertEqual(delivery_days("FR", express=True), 2)


if __name__ == "__main__":
    unittest.main()
