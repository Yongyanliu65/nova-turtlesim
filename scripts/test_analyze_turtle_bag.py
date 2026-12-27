#!/usr/bin/env python3
"""Automated tests for the Turtlesim bag analyzer."""

import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from analyze_turtle_bag import read_bag, timing_statistics

ROOT = Path(__file__).resolve().parents[1]
TRIAL = ROOT / "results/rosbag_validation/trial_02"


class BagAnalysisTests(unittest.TestCase):

    def check_bag(self, bag):
        report = read_bag(bag)

        info = subprocess.check_output(
            ["ros2", "bag", "info", str(bag)],
            text=True,
        )

        expected_total = int(
            re.search(r"Messages:\s+(\d+)", info).group(1)
        )

        expected_duration = float(
            re.search(r"Duration:\s+([\d.]+)s", info).group(1)
        )

        expected_counts = {
            topic: int(count)
            for topic, count in re.findall(
                r"Topic:\s+(\S+)\s+\|\s+Type:\s+\S+"
                r"\s+\|\s+Count:\s+(\d+)",
                info,
            )
        }

        actual_counts = {
            topic: data["message_count"]
            for topic, data in report["topics"].items()
        }

        self.assertEqual(report["total_messages"], expected_total)
        self.assertEqual(report["decoded_messages"], expected_total)
        self.assertEqual(actual_counts, expected_counts)
        self.assertLessEqual(
            abs(report["duration_s"] - expected_duration),
            0.001,
        )
        self.assertEqual(report["integrity"]["status"], "PASS")

    def test_bag_A(self):
        self.check_bag(TRIAL / "experiment_A")

    def test_bag_B(self):
        self.check_bag(TRIAL / "experiment_B")

    def test_repeatability(self):
        bag = TRIAL / "experiment_A"
        self.assertEqual(read_bag(bag), read_bag(bag))

    def test_invalid_path(self):
        with tempfile.TemporaryDirectory() as tmp:
            missing = Path(tmp) / "missing_bag"

            result = subprocess.run(
                [
                    sys.executable,
                    str(ROOT / "scripts/analyze_turtle_bag.py"),
                    str(missing),
                ],
                capture_output=True,
                text=True,
            )

            self.assertNotEqual(result.returncode, 0)
            self.assertIn("Bag not found", result.stderr)

    def test_timing_statistics(self):
        result = timing_statistics([0, 10_000_000, 20_000_000])

        self.assertEqual(result["mean_interval_ms"], 10)
        self.assertEqual(result["median_interval_ms"], 10)
        self.assertEqual(result["duration_s"], 0.02)

    def test_timestamp_anomalies(self):
        result = timing_statistics(
            [0, 20_000_000, 10_000_000, 10_000_000]
        )

        self.assertEqual(result["reader_timestamp_backsteps"], 1)
        self.assertEqual(result["duplicate_timestamps"], 1)


if __name__ == "__main__":
    unittest.main()
