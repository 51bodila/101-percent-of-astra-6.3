import os
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from weather import settings


class ApiKeyTests(unittest.TestCase):
    def write_env(self, text):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        path = Path(tmp.name) / ".env"
        path.write_text(text, encoding="utf-8")
        return path

    def test_env_var_wins_over_dotenv(self):
        path = self.write_env("WEATHER_API_KEY=from-file\n")
        with mock.patch.dict(os.environ, {"WEATHER_API_KEY": "from-env"}):
            self.assertEqual(settings.get_api_key(dotenv_path=path), "from-env")

    def test_dotenv_comments_quotes_and_spaces(self):
        path = self.write_env('# comment\n\nOTHER=1\nWEATHER_API_KEY = "from-file"\n')
        with mock.patch.dict(os.environ):
            os.environ.pop("WEATHER_API_KEY", None)
            self.assertEqual(settings.get_api_key(dotenv_path=path), "from-file")

    def test_missing_key_names_the_variable(self):
        path = Path(tempfile.gettempdir()) / "weather-client-no-such-dir" / ".env"
        with mock.patch.dict(os.environ):
            os.environ.pop("WEATHER_API_KEY", None)
            with self.assertRaises(settings.MissingApiKeyError) as ctx:
                settings.get_api_key(dotenv_path=path)
        self.assertIn("WEATHER_API_KEY", str(ctx.exception))


if __name__ == "__main__":
    unittest.main()
