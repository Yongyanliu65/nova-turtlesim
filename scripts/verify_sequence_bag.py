#!/usr/bin/env python3

import argparse
import json
from collections import Counter
from pathlib import Path

import rosbag2_py
from rclpy.serialization import deserialize_message
from std_msgs.msg import Int32


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("bag")
    parser.add_argument("--output", required=True)
    args = parser.parse_args()

    reader = rosbag2_py.SequentialReader()

    reader.open(
        rosbag2_py.StorageOptions(
            uri=args.bag,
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

        if topic == "/step4/sequence":
            message = deserialize_message(data, Int32)
            values.append(message.data)
            sequence_timestamps.append(timestamp)

    expected = list(range(100))
    value_counts = Counter(values)

    missing = [
        value for value in expected
        if value not in value_counts
    ]

    duplicates = sum(
        count - 1 for count in value_counts.values()
        if count > 1
    )

    bag_duration = (
        (last_timestamp - first_timestamp) / 1e9
        if first_timestamp is not None
        else 0
    )

    sequence_duration = (
        (sequence_timestamps[-1] - sequence_timestamps[0]) / 1e9
        if len(sequence_timestamps) >= 2
        else 0
    )

    topic_check = (
        topics.get("/step4/sequence") == "std_msgs/msg/Int32"
        and topics.get("/turtle1/pose") == "turtlesim/msg/Pose"
        and set(topics) == {"/step4/sequence", "/turtle1/pose"}
        and counts["/turtle1/pose"] > 0
    )

    passed = (
        topic_check
        and values == expected
        and sequence_duration > 0
    )

    report = {
        "bag": args.bag,
        "topics": topics,
        "message_counts": dict(counts),
        "total_messages": sum(counts.values()),
        "bag_duration_s": bag_duration,
        "sequence_duration_s": sequence_duration,
        "sequence_values": values,
        "sequence_timestamps_ns": sequence_timestamps,
        "missing_ids": missing,
        "duplicate_count": duplicates,
        "strict_sequence_match": values == expected,
        "result": "PASS" if passed else "FAIL",
    }

    path = Path(args.output)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(report, indent=2) + "\n")

    print(f"Sequence messages: {len(values)}")
    print(f"Pose messages: {counts['/turtle1/pose']}")
    print(f"Missing IDs: {missing}")
    print(f"Duplicate messages: {duplicates}")
    print(f"Strict sequence match: {values == expected}")
    print(f"Bag duration: {bag_duration:.6f} s")
    print(f"Sequence duration: {sequence_duration:.6f} s")
    print(f"OVERALL: {report['result']}")

    return 0 if passed else 1


if __name__ == "__main__":
    raise SystemExit(main())