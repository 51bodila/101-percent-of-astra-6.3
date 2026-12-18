import unittest

from tracker.errors import HttpError
from tracker.retry import retry


class RetryTests(unittest.TestCase):
    def test_returns_first_success(self):
        self.assertEqual(retry(lambda: 42, sleep=lambda seconds: None), 42)

    def test_retries_retryable_errors_with_backoff(self):
        calls = []

        def flaky():
            calls.append(1)
            if len(calls) < 3:
                raise HttpError(500, "oops")
            return "ok"

        waits = []
        self.assertEqual(retry(flaky, attempts=3, delay=0.5, sleep=waits.append), "ok")
        self.assertEqual(waits, [0.5, 1.0])

    def test_does_not_retry_client_errors(self):
        calls = []

        def missing():
            calls.append(1)
            raise HttpError(404, "missing")

        with self.assertRaises(HttpError):
            retry(missing, attempts=3, sleep=lambda seconds: None)
        self.assertEqual(len(calls), 1)


if __name__ == "__main__":
    unittest.main()
