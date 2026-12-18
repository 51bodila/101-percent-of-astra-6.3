import unittest

from tracker.ratelimit import SlidingWindowLimiter


class FakeClock:
    def __init__(self):
        self.now = 100.0

    def __call__(self):
        return self.now


class LimiterTests(unittest.TestCase):
    def test_first_call_is_allowed(self):
        limiter = SlidingWindowLimiter(limit=2, window=1.0, clock=FakeClock())
        self.assertTrue(limiter.allow())

    def test_allows_again_after_the_window(self):
        clock = FakeClock()
        limiter = SlidingWindowLimiter(limit=2, window=1.0, clock=clock)
        limiter.allow()
        limiter.allow()
        clock.now += 1.5
        self.assertTrue(limiter.allow())

    def test_rejects_bad_settings(self):
        with self.assertRaises(ValueError):
            SlidingWindowLimiter(limit=0, window=1.0)


if __name__ == "__main__":
    unittest.main()
