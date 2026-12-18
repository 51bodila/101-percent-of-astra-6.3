import tempfile
import unittest
from pathlib import Path

from importer import Contact, Skipped, import_contacts

SAMPLES = Path(__file__).resolve().parent.parent / "samples"


class TemplateFileTest(unittest.TestCase):
    def setUp(self):
        self.result = import_contacts(SAMPLES / "good.csv")

    def test_imports_valid_rows(self):
        self.assertEqual(
            self.result.contacts,
            [
                Contact("Alice Johnson", "alice.johnson@example.com", "+1 555 0100"),
                Contact("Bob Smith", "bob.smith@example.com", "+1 555 0101"),
                Contact("Eve Davis", "eve.davis@example.com", ""),
            ],
        )

    def test_reports_skipped_rows_with_line_and_reason(self):
        self.assertEqual(
            self.result.skipped,
            [Skipped(4, "missing email"), Skipped(5, "invalid email")],
        )


class ColumnOrderTest(unittest.TestCase):
    def test_columns_can_come_in_any_order(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "reordered.csv"
            path.write_bytes(
                b"email,phone,name\nzoe.turner@example.com,+1 555 0120,Zoe Turner\n"
            )
            result = import_contacts(path)
        self.assertEqual(
            result.contacts,
            [Contact("Zoe Turner", "zoe.turner@example.com", "+1 555 0120")],
        )
        self.assertEqual(result.skipped, [])


if __name__ == "__main__":
    unittest.main()
