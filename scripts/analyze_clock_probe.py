#!/usr/bin/env python3

import argparse
import json
import sqlite3
from pathlib import Path

from rclpy.serialization import deserialize_message
from std_msgs.msg import String


def analyze(db):
    with sqlite3.connect(
        db.resolve().as_uri() + "?mode=ro",
        uri=True,
    ) as conn:
        rows = conn.execute("""
            SELECT messages.id,
                   messages.timestamp,
                   messages.data
            FROM messages
            JOIN topics
                ON messages.topic_id = topics.id
            WHERE topics.name = '/clock_probe'
            ORDER BY messages.id
        """).fetchall()

    if len(rows) < 2:
        raise ValueError("Insufficient messages")

    samples = []

    for row_id, bag_time, data in rows:
        msg = deserialize_message(data, String)
        sample = json.loads(msg.data)

        sample["row_id"] = row_id
        sample["bag_ns"] = bag_time

        samples.append(sample)

    seq_gaps = 0
    seq_backsteps = 0
    duplicates = 0
    realtime_backsteps = 0
    monotonic_backsteps = 0
    bag_backsteps = 0
    clock_steps = 0

    max_clock_error = 0.0
    max_bag_error = 0.0

    for a, b in zip(samples, samples[1:]):
        ds = b["sequence_id"] - a["sequence_id"]

        dr = (
            b["realtime_ns"] - a["realtime_ns"]
        ) / 1e6

        dm = (
            b["monotonic_ns"] - a["monotonic_ns"]
        ) / 1e6

        dbag = (
            b["bag_ns"] - a["bag_ns"]
        ) / 1e6

        clock_error = dr - dm
        bag_error = dbag - dm

        max_clock_error = max(
            max_clock_error, abs(clock_error)
        )

        max_bag_error = max(
            max_bag_error, abs(bag_error)
        )

        if ds > 1:
            seq_gaps += ds - 1

        if ds < 0:
            seq_backsteps += 1

        if ds == 0:
            duplicates += 1

        if dr < 0:
            realtime_backsteps += 1

        if dm < 0:
            monotonic_backsteps += 1

        if dbag < 0:
            bag_backsteps += 1

        if abs(clock_error) >= 10:
            clock_steps += 1

        if (
            ds != 1
            or dr < 0
            or dm < 0
            or dbag < 0
            or abs(clock_error) >= 10
            or abs(bag_error) >= 100
        ):
            print(
                f"ANOMALY "
                f"seq={a['sequence_id']}"
                f"->{b['sequence_id']} | "
                f"realtime={dr:.3f} ms | "
                f"monotonic={dm:.3f} ms | "
                f"bag={dbag:.3f} ms | "
                f"clock_error={clock_error:.3f} ms"
            )

    first = samples[0]
    last = samples[-1]

    ids = [s["sequence_id"] for s in samples]
    unique_ids = set(ids)

    missing_ids = (
        max(ids) - min(ids) + 1 - len(unique_ids)
    )

    print("\n=== CLOCK PROBE REPORT ===")
    print("Database:", db)
    print("Messages:", len(samples))
    print("First sequence:", first["sequence_id"])
    print("Last sequence:", last["sequence_id"])
    print("Sequence gaps:", seq_gaps)
    print("Missing unique IDs:", missing_ids)
    print("Sequence backsteps:", seq_backsteps)
    print("Adjacent duplicates:", duplicates)
    print("Total duplicate IDs:", len(ids)-len(unique_ids))
    print("Realtime backsteps:", realtime_backsteps)
    print("Monotonic backsteps:", monotonic_backsteps)
    print("Bag timestamp backsteps:", bag_backsteps)
    print("Clock step candidates:", clock_steps)

    print(
        "Maximum clock error:",
        f"{max_clock_error:.3f} ms"
    )

    print(
        "Maximum bag interval error:",
        f"{max_bag_error:.3f} ms"
    )

    for field in (
        "realtime_ns",
        "monotonic_ns",
        "bag_ns",
    ):
        span = (last[field] - first[field]) / 1e9
        print(f"{field} span: {span:.6f} s")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("database", type=Path)
    args = parser.parse_args()

    analyze(args.database)


if __name__ == "__main__":
    main()
