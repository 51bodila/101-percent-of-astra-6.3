import unittest

from invoicing import LineItem


class LineItemTests(unittest.TestCase):
    def test_numbers_from_strings(self):
        item = LineItem("Pen", "3", "1.20", "10")
        self.assertEqual(item.quantity, 3)
        self.assertEqual(float(item.unit_price), 1.2)
        self.assertEqual(float(item.discount_percent), 10.0)

    def test_default_discount_is_zero(self):
        self.assertEqual(float(LineItem("Pen", 1, 2).discount_percent), 0.0)

    def test_negative_quantity_rejected(self):
        with self.assertRaises(ValueError):
            LineItem("Pen", -1, "1.00")

    def test_fractional_quantity_rejected(self):
        with self.assertRaises(ValueError):
            LineItem("Pen", 1.5, "1.00")

    def test_negative_price_rejected(self):
        with self.assertRaises(ValueError):
            LineItem("Pen", 1, "-0.01")

    def test_discount_must_be_0_to_100(self):
        with self.assertRaises(ValueError):
            LineItem("Pen", 1, "1.00", 101)
        with self.assertRaises(ValueError):
            LineItem("Pen", 1, "1.00", -5)

    def test_empty_description_rejected(self):
        with self.assertRaises(ValueError):
            LineItem("  ", 1, "1.00")


if __name__ == "__main__":
    unittest.main()
