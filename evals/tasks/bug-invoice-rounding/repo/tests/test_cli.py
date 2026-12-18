import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

PROJECT = Path(__file__).resolve().parent.parent


def run_cli(*args):
    return subprocess.run(
        [sys.executable, "-m", "invoicing.cli", *args],
        cwd=str(PROJECT),
        capture_output=True,
        text=True,
        timeout=60,
    )


class CliTests(unittest.TestCase):
    def test_prints_totals(self):
        with tempfile.TemporaryDirectory() as tmp:
            order = Path(tmp) / "order.csv"
            order.write_text(
                "description,quantity,unit_price,discount_percent\nService,1,100.00,0\n",
                encoding="utf-8",
            )
            result = run_cli(str(order), "--vat", "20")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("Net: 100.00 EUR", result.stdout)
        self.assertIn("Total: 120.00 EUR", result.stdout)

    def test_missing_file_is_an_error(self):
        result = run_cli("no-such-order.csv")
        self.assertEqual(result.returncode, 1)
        self.assertIn("error", result.stderr)


if __name__ == "__main__":
    unittest.main()
