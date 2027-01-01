#!/usr/bin/env python3

import argparse
import json
import sys
from collections import Counter
from pathlib import Path


SEQUENCE_TOPIC = "/step4/sequence"
POSE_TOPIC = "/turtle1/pose"

REQUIRED_TOPICS = {
    SEQUENCE_TOPIC: "std_msgs/msg/Int32",
    POSE_TOPIC: "turtlesim/msg/Pose",
}

EXPECTED_SEQUENCE = list(range(100))


def diagnostic(code, message):
    """Create a structured diagnostic entry."""
    return {
        "code": code,
        "message": message,
    }


def validate_topics(topics, counts):
    """Validate topic names, types, and required pose messages."""
    diagnostics = []

    missing = sorted(set(REQUIRED_TOPICS) - set(topics))
    unexpected = sorted(set(topics) - set(REQUIRED_TOPICS))

    incorrect_types = {
        topic: {
            "expected": expected_type,
            "actual": topics[topic],
        }
        for topic, expected_type in REQUIRED_TOPICS.items()
        if topic in topics and topics[topic] != expected_type
    }

    if missing:
        diagnostics.append(
            diagnostic(
                "MISSING_TOPICS",
                f"Missing required topics: {missing}",
            )
        )

    if unexpected:
        diagnostics.append(
            diagnostic(
                "UNEXPECTED_TOPICS",
                f"Unexpected topics: {unexpected}",
            )
        )

    if incorrect_types:
        diagnostics.append(
            diagnostic(
                "INCORRECT_TOPIC_TYPES",
                f"Incorrect topic types: {incorrect_types}",
            )
        )

    if counts.get(POSE_TOPIC, 0) <= 0:
        diagnostics.append(
            diagnostic(
                "EMPTY_POSE_TOPIC",
                "No pose messages were recorded",
            )
        )

    return {
        "missing_topics": missing,
        "unexpected_topics": unexpected,
        "incorrect_topic_types": incorrect_types,
        "diagnostics": diagnostics,
    }


def validate_sequence(values, timestamps, recorded_count):
    """Validate deterministic sequence data without ROS dependencies."""
    values = list(values)
    timestamps = list(timestamps)

    diagnostics = []
    value_counts = Counter(values)

    missing = [
        value for value in EXPECTED_SEQUENCE
        if value not in value_counts
    ]

    duplicate_ids = sorted(
        value for value, count in value_counts.items()
        if count > 1
    )

    duplicate_count = sum(
        count - 1 for count in value_counts.values()
        if count > 1
    )

    out_of_range = sorted({
        value for value in values
        if not 0 <= value < 100
    })

    out_of_order = [
        {
            "index": index,
            "previous_id": previous,
            "current_id": current,
        }
        for index, (previous, current)
        in enumerate(zip(values, values[1:]), start=1)
        if current < previous
    ]

    strict_match = values == EXPECTED_SEQUENCE

    duration = (
        (timestamps[-1] - timestamps[0]) / 1e9
        if len(timestamps) >= 2 else 0
    )

    if recorded_count != 100:
        diagnostics.append(
            diagnostic(
                "INVALID_SEQUENCE_COUNT",
                f"Expected 100 sequence messages, got {recorded_count}",
            )
        )

    if len(values) != recorded_count:
        diagnostics.append(
            diagnostic(
                "DECODED_COUNT_MISMATCH",
                f"Recorded {recorded_count} messages, "
                f"decoded {len(values)}",
            )
        )

    if missing:
        diagnostics.append(
            diagnostic(
                "MISSING_IDS",
                f"Missing sequence IDs: {missing}",
            )
        )

    if duplicate_count:
        diagnostics.append(
            diagnostic(
                "DUPLICATE_IDS",
                f"Found {duplicate_count} duplicate occurrences: "
                f"{duplicate_ids}",
            )
        )

    if out_of_range:
        diagnostics.append(
            diagnostic(
                "OUT_OF_RANGE_IDS",
                f"Out-of-range sequence IDs: {out_of_range}",
            )
        )

    if out_of_order:
        diagnostics.append(
            diagnostic(
                "OUT_OF_ORDER",
                f"Found {len(out_of_order)} decreasing sequence pairs",
            )
        )

    if not strict_match:
        diagnostics.append(
            diagnostic(
                "SEQUENCE_MISMATCH",
                "Sequence does not exactly match integers 0 through 99",
            )
        )

    if len(timestamps) != len(values):
        diagnostics.append(
            diagnostic(
                "TIMESTAMP_COUNT_MISMATCH",
                "Timestamp count does not match decoded message count",
            )
        )

    if duration <= 0:
        diagnostics.append(
            diagnostic(
                "INVALID_SEQUENCE_DURATION",
                "Sequence duration must be greater than zero",
            )
        )

    return {
        "sequence_duration_s": duration,
        "sequence_values": values,
        "sequence_timestamps_ns": timestamps,
        "missing_ids": missing,
        "duplicate_ids": duplicate_ids,
        "duplicate_count": duplicate_count,
        "out_of_range_ids": out_of_range,
        "out_of_order_pairs": out_of_order,
        "strict_sequence_match": strict_match,
        "diagnostics": diagnostics,
    }


def validate_bag_data(
    bag,
    topics,
    counts,
    values,
    sequence_timestamps,
    first_timestamp,
    last_timestamp,
):
    """Combine independent validation checks into one report."""

    topic_result = validate_topics(topics, counts)

    sequence_result = validate_sequence(
        values,
        sequence_timestamps,
        counts.get(SEQUENCE_TOPIC, 0),
    )

    diagnostics = (
        topic_result.pop("diagnostics")
        + sequence_result.pop("diagnostics")
    )

    bag_duration = (
        (last_timestamp - first_timestamp) / 1e9
        if first_timestamp is not None
        and last_timestamp is not None
        else 0
    )

    return {
        "bag": str(bag),
        "topics": dict(topics),
        "message_counts": dict(counts),
        "total_messages": sum(counts.values()),
        "bag_duration_s": bag_duration,
        **topic_result,
        **sequence_result,
        "diagnostics": diagnostics,
        "result": "PASS" if not diagnostics else "FAIL",
    }


def read_bag(bag_path):
    """Read a SQLite3 ROS bag without modifying it."""

    # Import ROS dependencies only when reading a real bag.
    import rosbag2_py
    from rclpy.serialization import deserialize_message
    from std_msgs.msg import Int32

    reader = rosbag2_py.SequentialReader()

    reader.open(
        rosbag2_py.StorageOptions(
            uri=str(bag_path),
            storage_id="sqlite3",
        ),
        rosbag2_py.ConverterOptions("cdr", "cdr"),
    )

    topics = {
        item.name: item.type
        for item in reader.get_all_topics_and_types()
    }

    counts = Counter()
    values = []
    sequence_timestamps = []

    first_timestamp = None
    last_timestamp = None

    while reader.has_next():
        topic, data, timestamp = reader.read_next()

        counts[topic] += 1

        if first_timestamp is None:
            first_timestamp = timestamp
            last_timestamp = timestamp
        else:
            first_timestamp = min(first_timestamp, timestamp)
            last_timestamp = max(last_timestamp, timestamp)

        # Do not deserialize an incorrectly typed topic as Int32.
        if (
            topic == SEQUENCE_TOPIC
            and topics.get(topic) == REQUIRED_TOPICS[SEQUENCE_TOPIC]
        ):
            message = deserialize_message(data, Int32)
            values.append(message.data)
            sequence_timestamps.append(timestamp)

    return {
        "bag": str(bag_path),
        "topics": topics,
        "counts": counts,
        "values": values,
        "sequence_timestamps": sequence_timestamps,
        "first_timestamp": first_timestamp,
        "last_timestamp": last_timestamp,
    }


def write_report(output, report):
    """Write a JSON validation report."""
    path = Path(output)
    path.parent.mkdir(parents=True, exist_ok=True)

    path.write_text(
        json.dumps(report, indent=2) + "\n",
        encoding="utf-8",
    )


def error_report(bag, code, message):
    """Create an error report when bag data cannot be obtained."""
    return {
        "bag": str(bag),
        "diagnostics": [diagnostic(code, message)],
        "result": "FAIL",
    }


def print_report(report):
    """Display available validation results and diagnostics."""

    if "message_counts" in report:
        counts = report["message_counts"]

        print(f"Sequence messages: {counts.get(SEQUENCE_TOPIC, 0)}")
        print(f"Pose messages: {counts.get(POSE_TOPIC, 0)}")
        print(f"Missing IDs: {report['missing_ids']}")
        print(f"Duplicate messages: {report['duplicate_count']}")
        print(f"Strict sequence match: {report['strict_sequence_match']}")
        print(f"Bag duration: {report['bag_duration_s']:.6f} s")
        print(f"Sequence duration: {report['sequence_duration_s']:.6f} s")

    for entry in report.get("diagnostics", []):
        print(
            f"[{entry['code']}] {entry['message']}",
            file=sys.stderr,
        )

    print(f"OVERALL: {report['result']}")


def main(argv=None):
    parser = argparse.ArgumentParser(
        description="Validate a deterministic ROS 2 sequence bag.",
    )

    parser.add_argument("bag", help="Path to a SQLite3 ROS bag")
    parser.add_argument("--output", required=True, help="JSON report path")

    args = parser.parse_args(argv)

    exit_code = 0

    try:
        bag_path = Path(args.bag).resolve()
        output_path = Path(args.output).resolve()

        # Prevent the validator from overwriting the input bag.
        if output_path == bag_path or bag_path in output_path.parents:
            print(
                "ERROR: Report output must be outside the input bag.",
                file=sys.stderr,
            )
            return 2

        if not bag_path.exists():
            report = error_report(
                args.bag,
                "BAG_NOT_FOUND",
                f"Bag path does not exist: {args.bag}",
            )
            exit_code = 2

        else:
            data = read_bag(args.bag)
            report = validate_bag_data(**data)

            if report["result"] != "PASS":
                exit_code = 1

    except Exception as exc:
        report = error_report(
            args.bag,
            "BAG_READ_ERROR",
            f"Could not read or validate bag: {exc}",
        )
        exit_code = 2

    try:
        write_report(args.output, report)

    except Exception as exc:
        print(
            f"ERROR: Could not write report: {exc}",
            file=sys.stderr,
        )
        return 2

    print_report(report)
    print(f"Report: {args.output}")

    return exit_code


if __name__ == "__main__":
    raise SystemExit(main())