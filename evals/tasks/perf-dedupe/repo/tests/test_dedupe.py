import unittest

from dedupe import find_duplicate_groups, normalize_email, normalize_phone


def rec(id_, email=None, phone=None):
    return {"id": id_, "name": id_, "email": email, "phone": phone}


class NormalizeTests(unittest.TestCase):
    def test_email(self):
        self.assertEqual(normalize_email("  Anna.Kovac@Example.COM "), "anna.kovac@example.com")
        self.assertEqual(normalize_email(None), "")
        self.assertEqual(normalize_email("   "), "")

    def test_phone(self):
        self.assertEqual(normalize_phone("+1 (415) 555-0101"), "4155550101")
        self.assertEqual(normalize_phone("415.555.0101"), "4155550101")
        self.assertEqual(normalize_phone("n/a"), "")
        self.assertEqual(normalize_phone(None), "")


class FindDuplicateGroupsTests(unittest.TestCase):
    def test_same_email_ignoring_case_and_spaces(self):
        records = [rec("A", "x@y.com"), rec("B", "z@y.com"), rec("C", " X@Y.COM ")]
        self.assertEqual(find_duplicate_groups(records), [["A", "C"]])

    def test_same_phone_in_different_formats(self):
        records = [rec("A", phone="+1 (415) 555-0101"), rec("B", phone="415.555.0101")]
        self.assertEqual(find_duplicate_groups(records), [["A", "B"]])

    def test_matching_is_transitive(self):
        records = [
            rec("A", "a@x.com", "111-222-3333"),
            rec("B", "b@x.com"),
            rec("C", "a@x.com", "999-888-7777"),
            rec("D", phone="(999) 888 7777"),
        ]
        self.assertEqual(find_duplicate_groups(records), [["A", "C", "D"]])

    def test_empty_values_never_match(self):
        records = [rec("A", "", None), rec("B", "  ", "n/a"), rec("C"), rec("D", None, "")]
        self.assertEqual(find_duplicate_groups(records), [])

    def test_groups_are_ordered_by_first_record(self):
        records = [
            rec("A", "a@x.com"),
            rec("B", "b@x.com"),
            rec("C", "b@x.com"),
            rec("D", "a@x.com"),
        ]
        self.assertEqual(find_duplicate_groups(records), [["A", "D"], ["B", "C"]])

    def test_empty_input(self):
        self.assertEqual(find_duplicate_groups([]), [])


if __name__ == "__main__":
    unittest.main()
