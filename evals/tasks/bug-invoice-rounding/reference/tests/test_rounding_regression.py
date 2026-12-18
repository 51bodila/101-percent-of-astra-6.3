import unittest
from decimal import Decimal

from invoicing import LineItem, invoice_totals, line_net


class RoundingRegressionTests(unittest.TestCase):
    def test_order_1042(self):
        items = [LineItem("Desk lamp", 1, "19.90", "25"), LineItem("A5 notebook", 2, "3.45", "0")]
        totals = invoice_totals(items, 21)
        self.assertEqual((totals["net"], totals["vat"], totals["total"]), (Decimal("21.83"), Decimal("4.58"), Decimal("26.41")))

    def test_half_cent_rounds_up(self):
        self.assertEqual(line_net(LineItem("Gift wrap", 1, "0.25", "50")), Decimal("0.13"))


if __name__ == "__main__":
    unittest.main()
