#!/usr/bin/env python3

import argparse
import json
import re
from pathlib import Path


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--root",
        default="results/rosbag_system_validation",
    )
    args = parser.parse_args()

    root = Path(args.root)
    expected = list(range(100))
    tolerance = 0.20

    def load(path):
        return json.loads(path.read_text())

    def ids(report):
        return [x["sequence_id"] for x in report["samples"]]

    def exit_ok(directory, name):
        text = (directory / name).read_text().strip()
        return text.endswith(": 0")

    report = {
        "timing_tolerance_percent": tolerance * 100,
        "recording_trials": [],
        "playback_trials": [],
    }

    # 1. Validate three independent recordings.
    print("=== RECORDING VALIDATION ===")

    for name in ("trial_01_retry", "trial_02", "trial_03"):
        path = root / name

        publisher = load(path / "publisher.json")
        monitor = load(path / "monitor.json")
        bag = load(path / "verification.json")

        counts = bag["message_counts"]

        info = (path / "bag_info.txt").read_text()

        info_counts = {
            topic: int(count)
            for topic, count in re.findall(
                r"Topic:\s*(\S+)\s*\|[^\n]*?Count:\s*(\d+)",
                info,
            )
        }

        passed = (
            publisher["result"] == "PASS"
            and monitor["result"] == "PASS"
            and bag["result"] == "PASS"
            and ids(publisher) == expected
            and ids(monitor) == expected
            and bag["sequence_values"] == expected
            and counts["/step4/sequence"] == 100
            and counts["/turtle1/pose"] > 0
            and info_counts == counts
            and 9 <= publisher["actual_frequency_hz"] <= 11
        )

        report["recording_trials"].append({
            "trial": name,
            "published": publisher["message_count"],
            "received": monitor["received_count"],
            "bag_sequence_count": counts["/step4/sequence"],
            "bag_pose_count": counts["/turtle1/pose"],
            "bag_duration_s": bag["bag_duration_s"],
            "sequence_duration_s": bag["sequence_duration_s"],
            "result": "PASS" if passed else "FAIL",
        })

        print(
            f"{name}: "
            f"{publisher['message_count']}/"
            f"{monitor['received_count']}/"
            f"{counts['/step4/sequence']} | "
            f"{'PASS' if passed else 'FAIL'}"
        )

    # 2. Validate playback integrity and timing.
    print("\n=== PLAYBACK VALIDATION ===")

    reference = load(
        root / "trial_01_retry/verification.json"
    )["sequence_duration_s"]

    normal = load(
        root / "replay/rate_1_0/monitor.json"
    )["duration_s"]

    rates = [
        (1.0, "rate_1_0"),
        (0.5, "rate_0_5"),
        (2.0, "rate_2_0"),
    ]

    for rate, name in rates:
        path = root / "replay" / name
        monitor = load(path / "monitor.json")

        theoretical = reference / rate
        actual = monitor["duration_s"]
        error = abs(actual - theoretical) / theoretical

        ratio = actual / normal
        ratio_error = abs(ratio - 1 / rate) / (1 / rate)

        passed = (
            monitor["result"] == "PASS"
            and ids(monitor) == expected
            and monitor["pose_count"] > 0
            and exit_ok(path, "player_exit_code.txt")
            and exit_ok(path, "monitor_exit_code.txt")
            and error <= tolerance
            and ratio_error <= tolerance
        )

        report["playback_trials"].append({
            "rate": rate,
            "received": monitor["received_count"],
            "pose_count": monitor["pose_count"],
            "expected_duration_s": theoretical,
            "actual_duration_s": actual,
            "absolute_error_ms": abs(actual - theoretical) * 1000,
            "relative_error_percent": error * 100,
            "ratio_to_normal": ratio,
            "result": "PASS" if passed else "FAIL",
        })

        print(
            f"{rate}x | "
            f"Expected: {theoretical:.6f}s | "
            f"Actual: {actual:.6f}s | "
            f"Error: {error * 100:.6f}% | "
            f"{'PASS' if passed else 'FAIL'}"
        )

    # 3. Validate topic-filtered playback.
    print("\n=== TOPIC FILTER VALIDATION ===")

    path = root / "replay/filtered"
    monitor = load(path / "monitor.json")
    topic_info = (path / "topic_info.txt").read_text()

    sequence_section, pose_section = topic_info.split(
        "=== Pose topic ===", 1
    )

    filtered_pass = (
        monitor["result"] == "PASS"
        and ids(monitor) == expected
        and monitor["pose_count"] == 0
        and "Publisher count: 1" in sequence_section
        and "rosbag2_player" in sequence_section
        and "Publisher count: 0" in pose_section
        and exit_ok(path, "player_exit_code.txt")
        and exit_ok(path, "monitor_exit_code.txt")
    )

    report["filtered_playback"] = {
        "sequence_count": monitor["received_count"],
        "pose_count": monitor["pose_count"],
        "duration_s": monitor["duration_s"],
        "result": "PASS" if filtered_pass else "FAIL",
    }

    print(f"Sequence messages: {monitor['received_count']}")
    print(f"Pose messages: {monitor['pose_count']}")
    print("PASS" if filtered_pass else "FAIL")

    overall = (
        all(x["result"] == "PASS"
            for x in report["recording_trials"])
        and all(x["result"] == "PASS"
                for x in report["playback_trials"])
        and filtered_pass
    )

    report["overall"] = "PASS" if overall else "FAIL"

    (root / "summary.json").write_text(
        json.dumps(report, indent=2) + "\n"
    )

    print(f"\nOVERALL: {report['overall']}")

    return 0 if overall else 1


if __name__ == "__main__":
    raise SystemExit(main())