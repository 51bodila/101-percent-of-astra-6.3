import os
import unittest
from unittest import mock
from urllib.parse import parse_qs, urlsplit

from weather.client import build_url


class BuildUrlTests(unittest.TestCase):
    def setUp(self):
        patcher = mock.patch.dict(os.environ, {"WEATHER_API_KEY": "test-key"})
        patcher.start()
        self.addCleanup(patcher.stop)

    def query(self, url):
        return {k: v[0] for k, v in parse_qs(urlsplit(url).query).items()}

    def test_url_has_city_units_and_key(self):
        url = build_url("Oslo")
        self.assertTrue(url.startswith("https://api.weather.example.com/v1/forecast?"))
        q = self.query(url)
        self.assertEqual(q["q"], "Oslo")
        self.assertEqual(q["units"], "metric")
        self.assertTrue(q["appid"])

    def test_imperial_units(self):
        self.assertEqual(self.query(build_url("Austin", units="imperial"))["units"], "imperial")

    def test_bad_units_rejected(self):
        with self.assertRaises(ValueError):
            build_url("Oslo", units="kelvin")

    def test_empty_city_rejected(self):
        with self.assertRaises(ValueError):
            build_url("  ")


if __name__ == "__main__":
    unittest.main()
