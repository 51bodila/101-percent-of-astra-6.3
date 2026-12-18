import unittest

from textstats import count_words, tokenize, top_words


class TokenizeTest(unittest.TestCase):
    def test_keeps_inner_apostrophes(self):
        self.assertEqual(tokenize("It's 'quoted' text"), ["It's", "quoted", "text"])

    def test_skips_numbers_and_punctuation(self):
        self.assertEqual(tokenize("a1, b2; c3!"), ["a", "b", "c"])


class CountWordsTest(unittest.TestCase):
    def test_case_sensitive_by_default(self):
        counts = count_words(["The the THE"])
        self.assertEqual(counts["the"], 1)
        self.assertEqual(counts["The"], 1)

    def test_ignore_case(self):
        counts = count_words(["The the THE"], ignore_case=True)
        self.assertEqual(counts["the"], 3)

    def test_min_length_and_exclude(self):
        counts = count_words(["a cat and a dog and an owl"], min_length=3, exclude=["AND"])
        self.assertEqual(dict(counts), {"cat": 1, "dog": 1, "owl": 1})

    def test_counts_across_texts(self):
        counts = count_words(["fox", "fox dog"])
        self.assertEqual(counts["fox"], 2)


class TopWordsTest(unittest.TestCase):
    def test_ties_sorted_alphabetically(self):
        counts = count_words(["b a c b a"])
        self.assertEqual(top_words(counts, 2), [("a", 2), ("b", 2)])

    def test_zero_means_all(self):
        counts = count_words(["x y z"])
        self.assertEqual(len(top_words(counts, 0)), 3)


if __name__ == "__main__":
    unittest.main()
