#!/usr/bin/env python3

import argparse
import json
import statistics
import time
from pathlib import Path

import rclpy
from rclpy.qos import QoSProfile, ReliabilityPolicy, DurabilityPolicy
from std_msgs.msg import Int32


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True)
    parser.add_argument("--expected-subscribers", type=int, default=1)
    parser.add_argument("--wait-timeout", type=float, default=60)
    args = parser.parse_args()

    rclpy.init(args=[])
    node = rclpy.create_node("step4_sequence_publisher")

    qos = QoSProfile(
        depth=100,
        reliability=ReliabilityPolicy.RELIABLE,
        durability=DurabilityPolicy.VOLATILE,
    )

    publisher = node.create_publisher(
        Int32, "/step4/sequence", qos
    )

    samples = []
    error = None

    try:
        print("Waiting for subscribers...", flush=True)
        deadline = time.monotonic() + args.wait_timeout

        while publisher.get_subscription_count() < args.expected_subscribers:
            if not rclpy.ok():
                raise RuntimeError("ROS shutdown")

            if time.monotonic() >= deadline:
                raise RuntimeError("Subscriber discovery timed out")

            rclpy.spin_once(node, timeout_sec=0.1)

        print(
            f"Matched subscribers: {publisher.get_subscription_count()}",
            flush=True,
        )

        # Require a stable subscription match before publishing.
        print("Waiting for stable subscriber discovery...", flush=True)

        stable_since = time.monotonic()
        settle_deadline = stable_since + 30

        while time.monotonic() - stable_since < 5:
            if not rclpy.ok():
                raise RuntimeError("ROS shutdown")

            if time.monotonic() >= settle_deadline:
                raise RuntimeError("Subscriber matching did not stabilize")

            if publisher.get_subscription_count() < args.expected_subscribers:
                stable_since = time.monotonic()

            rclpy.spin_once(node, timeout_sec=0.1)

        print("Subscription matching stable for 5 seconds.", flush=True)

        next_publish = time.monotonic_ns()

        for sequence_id in range(100):
            if not rclpy.ok():
                raise RuntimeError("ROS shutdown")

            remaining = next_publish - time.monotonic_ns()

            if remaining > 0:
                time.sleep(remaining / 1e9)

            message = Int32()
            message.data = sequence_id

            timestamp = time.monotonic_ns()
            publisher.publish(message)

            samples.append({
                "sequence_id": sequence_id,
                "monotonic_ns": timestamp,
            })

            next_publish = timestamp + 100_000_000

            if sequence_id % 10 == 0:
                print(f"Published: {sequence_id}", flush=True)

        # Keep the publisher alive briefly after the last message.
        time.sleep(1)

    except KeyboardInterrupt:
        error = "Interrupted"

    except Exception as exc:
        error = str(exc)

    finally:
        node.destroy_node()

        if rclpy.ok():
            rclpy.shutdown()

    intervals = [
        (b["monotonic_ns"] - a["monotonic_ns"]) / 1e6
        for a, b in zip(samples, samples[1:])
    ]

    duration = sum(intervals) / 1000
    frequency = (len(samples) - 1) / duration if duration > 0 else None

    passed = (
        error is None
        and len(samples) == 100
        and frequency is not None
        and 9 <= frequency <= 11
    )

    report = {
        "message_count": len(samples),
        "target_frequency_hz": 10,
        "actual_frequency_hz": frequency,
        "duration_s": duration,
        "mean_interval_ms": statistics.mean(intervals) if intervals else None,
        "min_interval_ms": min(intervals) if intervals else None,
        "max_interval_ms": max(intervals) if intervals else None,
        "samples": samples,
        "error": error,
        "result": "PASS" if passed else "FAIL",
    }

    path = Path(args.output)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(report, indent=2) + "\n")

    print(f"Published messages: {len(samples)}")
    print(f"Duration: {duration:.6f} s")

    if frequency is not None:
        print(f"Actual frequency: {frequency:.3f} Hz")

    print(f"Report: {path}")
    print(f"OVERALL: {report['result']}")

    return 0 if passed else 1


if __name__ == "__main__":
    raise SystemExit(main())