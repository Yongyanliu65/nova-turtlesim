#!/usr/bin/env python3
"""Analyze recorded ROS 2 Turtlesim messages."""

import argparse
import json
import sqlite3
import statistics
from collections import Counter, defaultdict
from pathlib import Path

import rosbag2_py
from rclpy.serialization import deserialize_message
from turtlesim.msg import Pose
from geometry_msgs.msg import Twist


EXPECTED_TYPES = {
    "/turtle1/pose": "turtlesim/msg/Pose",
    "/turtle2/pose": "turtlesim/msg/Pose",
    "/turtle1/cmd_vel": "geometry_msgs/msg/Twist",
    "/turtle2/cmd_vel": "geometry_msgs/msg/Twist",
}


def decode_message(type_name, data):
    """Convert serialized ROS messages into Python dictionaries."""

    if type_name == "turtlesim/msg/Pose":
        msg = deserialize_message(data, Pose)

        return {
            "x": msg.x,
            "y": msg.y,
            "theta": msg.theta,
            "linear_velocity": msg.linear_velocity,
            "angular_velocity": msg.angular_velocity,
        }

    if type_name == "geometry_msgs/msg/Twist":
        msg = deserialize_message(data, Twist)

        return {
            "linear_x": msg.linear.x,
            "linear_y": msg.linear.y,
            "linear_z": msg.linear.z,
            "angular_x": msg.angular.x,
            "angular_y": msg.angular.y,
            "angular_z": msg.angular.z,
        }

    raise ValueError(f"Unsupported message type: {type_name}")


def timing_statistics(timestamps):
    """Calculate timing statistics in nanoseconds and milliseconds."""

    ordered = sorted(timestamps)

    intervals = [
        (b - a) / 1e6
        for a, b in zip(ordered, ordered[1:])
    ]

    return {
        "start_ns": ordered[0],
        "end_ns": ordered[-1],
        "duration_s": (ordered[-1] - ordered[0]) / 1e9,
        "mean_interval_ms": statistics.mean(intervals) if intervals else None,
        "median_interval_ms": statistics.median(intervals) if intervals else None,
        "min_interval_ms": min(intervals) if intervals else None,
        "max_interval_ms": max(intervals) if intervals else None,
        "duplicate_timestamps": len(timestamps) - len(set(timestamps)),
        "reader_timestamp_backsteps": sum(
            b < a for a, b in zip(timestamps, timestamps[1:])
        ),
    }


def storage_backsteps(bag_path):
    """Inspect original SQLite row order without modifying the bag."""

    databases = list(bag_path.glob("*.db3"))

    if len(databases) != 1:
        raise ValueError("Expected a single SQLite3 bag database")

    db = databases[0]

    with sqlite3.connect(
        db.resolve().as_uri() + "?mode=ro",
        uri=True,
    ) as conn:
        rows = conn.execute("""
            SELECT topics.name, messages.timestamp
            FROM messages
            JOIN topics ON messages.topic_id = topics.id
            ORDER BY messages.id
        """).fetchall()

    previous = {}
    counts = Counter()
    global_backsteps = 0

    for topic, timestamp in rows:
        if topic in previous and timestamp < previous[topic]:
            counts[topic] += 1

        previous[topic] = timestamp

    for a, b in zip(rows, rows[1:]):
        if b[1] < a[1]:
            global_backsteps += 1

    return counts, global_backsteps



def export_trajectories(records, output_dir, start_ns):
    """Export decoded messages to CSV and plot turtle trajectories."""
    import csv
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    for topic, rows in records.items():
        filename = topic.strip("/").replace("/", "_") + ".csv"
        fields = ["timestamp_ns", "relative_time_s"]
        fields += [
            key for key in rows[0]
            if key != "timestamp_ns"
        ]

        with (output_dir / filename).open("w", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=fields)
            writer.writeheader()

            for row in rows:
                writer.writerow({
                    **row,
                    "relative_time_s": (
                        row["timestamp_ns"] - start_ns
                    ) / 1e9,
                })

    fig, ax = plt.subplots(figsize=(8, 7))

    for turtle, color in [
        ("turtle1", "#2878B5"),
        ("turtle2", "#E69F00"),
    ]:
        rows = sorted(
            records[f"/{turtle}/pose"],
            key=lambda row: row["timestamp_ns"],
        )

        x = [row["x"] for row in rows]
        y = [row["y"] for row in rows]

        ax.plot(x, y, color=color, linewidth=1.5, label=turtle)
        ax.scatter(x[0], y[0], color=color, marker="o", s=35)
        ax.scatter(x[-1], y[-1], color=color, marker="x", s=50)

    ax.set_title("Recorded Turtlesim Trajectories")
    ax.set_xlabel("X (Turtlesim world units)")
    ax.set_ylabel("Y (Turtlesim world units)")
    ax.set_aspect("equal", adjustable="box")
    ax.grid(alpha=0.3)
    ax.legend()

    fig.tight_layout()
    fig.savefig(output_dir / "trajectory.png", dpi=180)
    plt.close(fig)



def validate_integrity(report, bag_path):
    """Cross-check decoded data against rosbag metadata."""
    import yaml

    metadata = yaml.safe_load(
        (Path(bag_path) / "metadata.yaml").read_text()
    )["rosbag2_bagfile_information"]

    expected_total = metadata["message_count"]
    expected_duration_ns = metadata["duration"]["nanoseconds"]

    expected_counts = {
        item["topic_metadata"]["name"]: item["message_count"]
        for item in metadata["topics_with_message_count"]
    }

    actual_counts = {
        topic: info["message_count"]
        for topic, info in report["topics"].items()
    }

    duration_error_ns = abs(
        round(report["duration_s"] * 1e9) - expected_duration_ns
    )

    checks = {
        "required_topics_present":
            set(EXPECTED_TYPES) == set(actual_counts),

        "no_unknown_topics":
            not report["unknown_topics"],

        "total_count_matches":
            report["total_messages"] == expected_total,

        "per_topic_counts_match":
            actual_counts == expected_counts,

        "all_messages_decoded":
            report["decoded_messages"] == expected_total,

        "positive_duration":
            report["duration_s"] > 0,

        "positive_topic_durations":
            all(
                info["duration_s"] > 0
                for info in report["topics"].values()
            ),

        "duration_matches_within_1ms":
            duration_error_ns <= 1_000_000,
    }

    failed = [name for name, passed in checks.items() if not passed]

    if failed:
        raise ValueError(
            "Integrity validation failed: " + ", ".join(failed)
        )

    return {
        "status": "PASS",
        "checks": checks,
        "metadata_total_messages": expected_total,
        "duration_error_ns": duration_error_ns,
    }


def read_bag(bag_path, export_dir=None):
    bag_path = Path(bag_path)

    if not bag_path.is_dir():
        raise FileNotFoundError(f"Bag not found: {bag_path}")

    if not (bag_path / "metadata.yaml").is_file():
        raise FileNotFoundError("Missing metadata.yaml")

    reader = rosbag2_py.SequentialReader()

    reader.open(
        rosbag2_py.StorageOptions(
            uri=str(bag_path),
            storage_id="sqlite3",
        ),
        rosbag2_py.ConverterOptions("", ""),
    )

    topic_types = {
        topic.name: topic.type
        for topic in reader.get_all_topics_and_types()
    }

    counts = Counter()
    records = defaultdict(list)
    all_timestamps = []

    for topic, expected_type in EXPECTED_TYPES.items():
        if topic not in topic_types:
            raise ValueError(f"Missing required topic: {topic}")

        if topic_types[topic] != expected_type:
            raise ValueError(f"Incorrect message type: {topic}")

    while reader.has_next():
        topic, data, timestamp_ns = reader.read_next()

        counts[topic] += 1
        all_timestamps.append(timestamp_ns)

        if topic not in EXPECTED_TYPES:
            continue

        fields = decode_message(topic_types[topic], data)

        records[topic].append({
            "timestamp_ns": timestamp_ns,
            **fields,
        })

    if not all_timestamps:
        raise ValueError("Empty bag")

    row_backsteps, global_backsteps = storage_backsteps(bag_path)

    report = {
        "bag": str(bag_path),
        "total_messages": sum(counts.values()),
        "decoded_messages": sum(len(rows) for rows in records.values()),
        "unknown_topics": {
            topic: count
            for topic, count in counts.items()
            if topic not in EXPECTED_TYPES
        },
        "duration_s": (
            max(all_timestamps) - min(all_timestamps)
        ) / 1e9,
        "global_storage_backsteps": global_backsteps,
        "topics": {},
    }

    for topic in sorted(EXPECTED_TYPES):
        rows = records[topic]

        if not rows:
            raise ValueError(f"No messages for required topic: {topic}")

        timestamps = [row["timestamp_ns"] for row in rows]

        report["topics"][topic] = {
            "type": topic_types[topic],
            "message_count": counts[topic],
            "decoded_count": len(rows),
            "storage_timestamp_backsteps": row_backsteps[topic],
            **timing_statistics(timestamps),
            "first_message": rows[0],
        }

    report["integrity"] = validate_integrity(report, bag_path)

    if export_dir is not None:
        export_trajectories(records, export_dir, min(all_timestamps))

    return report


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("bag")
    parser.add_argument("--output", type=Path)
    parser.add_argument("--export-dir", type=Path)
    args = parser.parse_args()

    try:
        report = read_bag(args.bag, args.export_dir)

        result = json.dumps(report, indent=2, sort_keys=True)

        print(result)

        if args.output:
            args.output.parent.mkdir(parents=True, exist_ok=True)
            args.output.write_text(result + "\n")

    except (FileNotFoundError, RuntimeError, ValueError) as exc:
        parser.exit(1, f"ERROR: {exc}\n")


if __name__ == "__main__":
    main()
