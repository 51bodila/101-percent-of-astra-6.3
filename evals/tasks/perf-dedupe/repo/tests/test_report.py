import os
import unittest

from dedupe import find_duplicate_groups
from loader import load_records
from report import format_groups

HERE = os.path.dirname(os.path.abspath(__file__))
SAMPLE = os.path.join(os.path.dirname(HERE), "sample_export.csv")


class ReportTests(unittest.TestCase):
    def test_sample_export(self):
        groups = find_duplicate_groups(load_records(SAMPLE))
        self.assertEqual(
            groups,
            [["C000001", "C000003"], ["C000002", "C000010"], ["C000004", "C000006", "C000008"]],
        )

    def test_format(self):
        text = format_groups([["C1", "C2"], ["C3", "C4", "C5"]])
        self.assertEqual(text, "group 1: C1, C2\ngroup 2: C3, C4, C5\n2 groups, 5 records")


if __name__ == "__main__":
    unittest.main()
