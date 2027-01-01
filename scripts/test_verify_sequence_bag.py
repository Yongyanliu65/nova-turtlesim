#!/usr/bin/env python3

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from verify_sequence_bag import (
    validate_bag_data,
    REQUIRED_TOPICS,
    SEQUENCE_TOPIC,
    POSE_TOPIC,
)


class SequenceBagTests(unittest.TestCase):

    def make_report(self, values=None, topics=None,
                    counts=None, timestamps=None):

        if values is None:
            values = list(range(100))

        if topics is None:
            topics = dict(REQUIRED_TOPICS)

        if counts is None:
            counts = {
                SEQUENCE_TOPIC: len(values),
                POSE_TOPIC: 100,
            }

        if timestamps is None:
            timestamps = [
                i * 100_000_000
                for i in range(len(values))
            ]

        return validate_bag_data(
            bag="test_bag",
            topics=topics,
            counts=counts,
            values=values,
            sequence_timestamps=timestamps,
            first_timestamp=0,
            last_timestamp=max(timestamps, default=0),
        )

    def assert_diagnostic(self, report, code):
        self.assertEqual(report["result"], "FAIL")

        codes = [
            item["code"]
            for item in report["diagnostics"]
        ]

        self.assertIn(code, codes)

    def test_valid_sequence(self):
        report = self.make_report()

        self.assertEqual(report["result"], "PASS")
        self.assertTrue(report["strict_sequence_match"])
        self.assertEqual(report["missing_ids"], [])
        self.assertEqual(report["duplicate_count"], 0)
        self.assertEqual(report["diagnostics"], [])
        self.assertAlmostEqual(
            report["sequence_duration_s"], 9.9
        )

    def test_missing_id(self):
        values = list(range(100))
        values.remove(37)

        report = self.make_report(values=values)

        self.assert_diagnostic(report, "MISSING_IDS")
        self.assertEqual(report["missing_ids"], [37])

    def test_duplicate_id(self):
        values = list(range(100))
        values.append(50)

        report = self.make_report(values=values)

        self.assert_diagnostic(report, "DUPLICATE_IDS")
        self.assertEqual(report["duplicate_count"], 1)

    def test_out_of_order(self):
        values = list(range(100))

        values[37], values[38] = values[38], values[37]

        report = self.make_report(values=values)

        self.assert_diagnostic(report, "OUT_OF_ORDER")
        self.assertFalse(report["strict_sequence_match"])
        self.assertEqual(report["missing_ids"], [])
        self.assertEqual(report["duplicate_count"], 0)

    def test_missing_sequence_topic(self):
        topics = dict(REQUIRED_TOPICS)
        del topics[SEQUENCE_TOPIC]

        report = self.make_report(
            values=[],
            topics=topics,
            counts={POSE_TOPIC: 100},
        )

        self.assert_diagnostic(report, "MISSING_TOPICS")
        self.assertIn(
            SEQUENCE_TOPIC, report["missing_topics"]
        )

    def test_missing_pose_topic(self):
        topics = dict(REQUIRED_TOPICS)
        del topics[POSE_TOPIC]

        report = self.make_report(topics=topics)

        self.assert_diagnostic(report, "MISSING_TOPICS")
        self.assertIn(
            POSE_TOPIC, report["missing_topics"]
        )

    def test_incorrect_topic_type(self):
        topics = dict(REQUIRED_TOPICS)
        topics[SEQUENCE_TOPIC] = "std_msgs/msg/String"

        report = self.make_report(topics=topics)

        self.assert_diagnostic(
            report, "INCORRECT_TOPIC_TYPES"
        )

        self.assertIn(
            SEQUENCE_TOPIC,
            report["incorrect_topic_types"],
        )

    def test_unexpected_topic(self):
        topics = dict(REQUIRED_TOPICS)
        topics["/unexpected"] = "std_msgs/msg/String"

        report = self.make_report(topics=topics)

        self.assert_diagnostic(report, "UNEXPECTED_TOPICS")
        self.assertIn(
            "/unexpected", report["unexpected_topics"]
        )

    def test_empty_pose_topic(self):
        report = self.make_report(
            counts={
                SEQUENCE_TOPIC: 100,
                POSE_TOPIC: 0,
            }
        )

        self.assert_diagnostic(report, "EMPTY_POSE_TOPIC")

    def test_out_of_range_id(self):
        values = list(range(100))
        values[99] = 100

        report = self.make_report(values=values)

        self.assert_diagnostic(report, "OUT_OF_RANGE_IDS")
        self.assertEqual(report["out_of_range_ids"], [100])

    def test_zero_duration(self):
        report = self.make_report(
            timestamps=[0] * 100
        )

        self.assert_diagnostic(
            report, "INVALID_SEQUENCE_DURATION"
        )

        self.assertEqual(report["sequence_duration_s"], 0)

    def test_decoded_count_mismatch(self):
        report = self.make_report(
            counts={
                SEQUENCE_TOPIC: 101,
                POSE_TOPIC: 100,
            }
        )

        self.assert_diagnostic(
            report, "DECODED_COUNT_MISMATCH"
        )

    def test_timestamp_count_mismatch(self):
        timestamps = [
            i * 100_000_000
            for i in range(99)
        ]

        report = self.make_report(
            timestamps=timestamps
        )

        self.assert_diagnostic(
            report, "TIMESTAMP_COUNT_MISMATCH"
        )

    def test_invalid_bag_path(self):
        with tempfile.TemporaryDirectory() as directory:

            root = Path(directory)
            bag = root / "nonexistent_bag"
            output = root / "report.json"

            script = Path(__file__).with_name(
                "verify_sequence_bag.py"
            )

            result = subprocess.run(
                [
                    sys.executable,
                    str(script),
                    str(bag),
                    "--output",
                    str(output),
                ],
                capture_output=True,
                text=True,
            )

            self.assertEqual(result.returncode, 2)
            self.assertTrue(output.exists())

            report = json.loads(output.read_text())

            self.assert_diagnostic(
                report, "BAG_NOT_FOUND"
            )


if __name__ == "__main__":
    unittest.main()