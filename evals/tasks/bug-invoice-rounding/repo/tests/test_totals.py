import unittest

from invoicing import LineItem, format_money, invoice_totals, line_net


class TotalsTests(unittest.TestCase):
    def test_line_without_discount(self):
        self.assertAlmostEqual(float(line_net(LineItem("Pen", 3, "19.99"))), 59.97, places=2)

    def test_line_with_discount(self):
        self.assertAlmostEqual(float(line_net(LineItem("Chair", 2, "50.00", "10"))), 90.0, places=2)

    def test_simple_invoice(self):
        totals = invoice_totals([LineItem("Service", 1, "100.00")], 20)
        self.assertAlmostEqual(float(totals["net"]), 100.0, places=2)
        self.assertAlmostEqual(float(totals["vat"]), 20.0, places=2)
        self.assertAlmostEqual(float(totals["total"]), 120.0, places=2)

    def test_empty_invoice(self):
        totals = invoice_totals([], 21)
        self.assertEqual(float(totals["total"]), 0.0)

    def test_negative_vat_rejected(self):
        with self.assertRaises(ValueError):
            invoice_totals([LineItem("Pen", 1, "1.00")], -1)

    def test_format_money(self):
        self.assertEqual(format_money(1234.5), "1,234.50 EUR")
        self.assertEqual(format_money(3, "USD"), "3.00 USD")


if __name__ == "__main__":
    unittest.main()
