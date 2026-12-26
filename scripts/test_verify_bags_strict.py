"""Synthetic regression tests; no ROS or real bag required."""
import unittest

from verify_bags_strict import Message, compare


def messages(payloads, timestamps=None):
    if timestamps is None:
        timestamps = [i * 100_000_000 for i in range(len(payloads))]
    return [Message(t, bytes([v])) for t, v in zip(timestamps, payloads)]


class VerifyTests(unittest.TestCase):
    def check(self, a, b):
        return compare(a, b, 10, 100, 250)

    def test_absolute_clock_offset_is_ignored(self):
        a = messages([1, 2, 2, 3])
        b = [Message(m.timestamp + 9_000_000_000, m.payload) for m in a]
        self.assertTrue(self.check(a, b)["pass"])

    def test_equal_multiset_does_not_imply_order(self):
        r = self.check(messages([1, 2, 3]), messages([1, 3, 2]))
        self.assertTrue(r["content_ok"])
        self.assertFalse(r["order_ok"])
        self.assertIsNone(r["mean_interval_error_ms"])
        self.assertFalse(r["pass"])

    def test_empty_is_not_pass(self):
        self.assertFalse(self.check([], [])["pass"])

    def test_missing_duplicate(self):
        r = self.check(messages([1, 1, 2]), messages([1, 2, 2]))
        self.assertTrue(r["count_ok"])
        self.assertFalse(r["content_ok"])
        self.assertEqual((r["missing_payloads"], r["extra_payloads"]), (1, 1))

    def test_bad_timing(self):
        r = self.check(messages([1, 2, 3]), messages([1, 2, 3], [0, 100_000_000, 1_000_000_000]))
        self.assertTrue(r["order_ok"])
        self.assertFalse(r["timing_ok"])

    def test_single_message_cannot_validate_timing(self):
        self.assertFalse(self.check(messages([1]), messages([1]))["pass"])


if __name__ == "__main__":
    unittest.main()
