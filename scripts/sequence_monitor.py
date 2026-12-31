#!/usr/bin/env python3

import argparse
import json
import time
from collections import Counter
from pathlib import Path

import rclpy
from rclpy.executors import ExternalShutdownException
from rclpy.qos import QoSProfile, ReliabilityPolicy, DurabilityPolicy
from std_msgs.msg import Int32
from turtlesim.msg import Pose


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True)
    parser.add_argument("--timeout", type=float, default=180)

    parser.add_argument(
        "--pose-check",
        choices=["ignore", "present", "absent"],
        default="ignore",
    )

    args = parser.parse_args()

    rclpy.init(args=[])
    node = rclpy.create_node("step4_sequence_monitor")

    samples = []
    pose_count = 0

    sequence_qos = QoSProfile(
        depth=100,
        reliability=ReliabilityPolicy.RELIABLE,
        durability=DurabilityPolicy.VOLATILE,
    )

    pose_qos = QoSProfile(
        depth=100,
        reliability=ReliabilityPolicy.BEST_EFFORT,
        durability=DurabilityPolicy.VOLATILE,
    )

    def sequence_callback(message):
        samples.append({
            "sequence_id": message.data,
            "monotonic_ns": time.monotonic_ns(),
        })

        if len(samples) % 10 == 0:
            print(
                f"Received: {len(samples)}, "
                f"last ID: {message.data}",
                flush=True,
            )

    def pose_callback(message):
        nonlocal pose_count
        pose_count += 1

    node.create_subscription(
        Int32,
        "/step4/sequence",
        sequence_callback,
        sequence_qos,
    )

    node.create_subscription(
        Pose,
        "/turtle1/pose",
        pose_callback,
        pose_qos,
    )

    print("Monitor ready. Press Ctrl+C after the experiment.", flush=True)

    deadline = time.monotonic() + args.timeout
    timed_out = False

    try:
        while rclpy.ok():
            if time.monotonic() >= deadline:
                timed_out = True
                break

            rclpy.spin_once(node, timeout_sec=0.1)

    except (KeyboardInterrupt, ExternalShutdownException):
        pass

    finally:
        node.destroy_node()

        if rclpy.ok():
            rclpy.shutdown()

    values = [sample["sequence_id"] for sample in samples]
    counts = Counter(values)
    expected = list(range(100))

    missing = [x for x in expected if x not in counts]

    duplicates = sum(
        count - 1 for count in counts.values()
        if count > 1
    )

    invalid = [x for x in values if not 0 <= x < 100]

    non_increasing_pairs = sum(
        b <= a for a, b in zip(values, values[1:])
    )

    duration = (
        (samples[-1]["monotonic_ns"] - samples[0]["monotonic_ns"]) / 1e9
        if len(samples) >= 2
        else 0
    )

    sequence_pass = values == expected

    pose_pass = (
        args.pose_check == "ignore"
        or (args.pose_check == "present" and pose_count > 0)
        or (args.pose_check == "absent" and pose_count == 0)
    )

    passed = sequence_pass and pose_pass and not timed_out

    report = {
        "received_count": len(samples),
        "expected_count": 100,
        "missing_ids": missing,
        "duplicate_count": duplicates,
        "out_of_range_ids": invalid,
        "non_increasing_pairs": non_increasing_pairs,
        "strict_sequence_match": sequence_pass,
        "duration_s": duration,
        "pose_count": pose_count,
        "pose_check": args.pose_check,
        "pose_check_pass": pose_pass,
        "timed_out": timed_out,
        "samples": samples,
        "result": "PASS" if passed else "FAIL",
    }

    path = Path(args.output)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(report, indent=2) + "\n")

    print(f"Received messages: {len(samples)}")
    print(f"Missing IDs: {missing}")
    print(f"Duplicate messages: {duplicates}")
    print(f"Non-increasing pairs: {non_increasing_pairs}")
    print(f"Strict sequence match: {sequence_pass}")
    print(f"Duration: {duration:.6f} s")
    print(f"Pose messages: {pose_count}")
    print(f"Report: {path}")
    print(f"OVERALL: {report['result']}")

    return 0 if passed else 1


if __name__ == "__main__":
    raise SystemExit(main())