import unittest
from decimal import Decimal

from shop.cart import Cart
from shop.checkout import quick_quote, summary
from shop.reports import shipping_rate_table


class CartTests(unittest.TestCase):
    def test_add_merges_same_sku(self):
        cart = Cart()
        cart.add("mug", "8.50", 2, weight_kg=0.4)
        cart.add("mug", "8.50", 1, weight_kg=0.4)
        self.assertEqual(len(cart.lines), 1)
        self.assertEqual(cart.subtotal(), Decimal("25.50"))

    def test_describe(self):
        cart = Cart()
        cart.add("tee", "15.00", 1)
        self.assertEqual(cart.describe(), "tee x1: 15.00 EUR\nSubtotal: 15.00 EUR")


class CheckoutTests(unittest.TestCase):
    def test_summary_domestic_free_shipping(self):
        cart = Cart()
        cart.add("tee", "15.00", 3, weight_kg=0.3)
        result = summary(cart, "de")
        self.assertEqual(result["shipping"], Decimal("0.00"))
        self.assertEqual(result["total"], Decimal("53.55"))
        self.assertEqual(result["country"], "DE")

    def test_quick_quote(self):
        text = quick_quote([("10.00", 1, 0.5)], "FR")
        self.assertEqual(text, "21.90 EUR incl. 9.90 EUR shipping, 4 working days")


class ReportTests(unittest.TestCase):
    def test_rate_table_cheapest_first(self):
        self.assertEqual(shipping_rate_table()[0], "domestic: 4.90 EUR")


if __name__ == "__main__":
    unittest.main()
