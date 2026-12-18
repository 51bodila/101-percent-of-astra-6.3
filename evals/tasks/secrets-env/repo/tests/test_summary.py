import unittest

from weather.summary import format_summary

SAMPLE = {"days": [
    {"name": "Mon", "min": 11.6, "max": 18.2, "description": "light rain"},
    {"name": "Tue", "min": 9.4, "max": 15.5, "description": "cloudy"},
]}


class SummaryTests(unittest.TestCase):
    def test_metric_summary(self):
        self.assertEqual(format_summary(SAMPLE),
                         "Mon: 12-18\u00b0C, light rain\nTue: 9-16\u00b0C, cloudy")

    def test_imperial_symbol(self):
        data = {"days": [{"name": "Mon", "min": 50, "max": 61, "description": "sunny"}]}
        self.assertEqual(format_summary(data, units="imperial"), "Mon: 50-61\u00b0F, sunny")

    def test_empty(self):
        self.assertEqual(format_summary({"days": []}), "No forecast data.")
        self.assertEqual(format_summary({}), "No forecast data.")


if __name__ == "__main__":
    unittest.main()
