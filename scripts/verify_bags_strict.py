#!/usr/bin/env python3
"""Compare uncompressed, single-file ROS 2 Humble sqlite3 bags without ROS."""
import argparse
from collections import Counter
from dataclasses import dataclass
import json
from pathlib import Path
import sqlite3
from statistics import mean
import sys

TOPICS = {
    "/turtle1/pose": "turtlesim/msg/Pose",
    "/turtle2/pose": "turtlesim/msg/Pose",
    "/turtle1/cmd_vel": "geometry_msgs/msg/Twist",
    "/turtle2/cmd_vel": "geometry_msgs/msg/Twist",
}


@dataclass
class Message:
    timestamp: int
    payload: bytes


def max_backstep_ms(messages):
    """Diagnostic: timestamp regression in SQLite row-ID (write) order."""
    return max(
        [0.0] + [
            (a.timestamp - b.timestamp) / 1e6
            for a, b in zip(messages, messages[1:])
        ]
    )


def read_bag(path):
    """Load one bag read-only in database row order; never modify input."""
    path = Path(path)
    files = sorted(path.glob("*.db3"))
    if not (path / "metadata.yaml").is_file() or len(files) != 1:
        raise ValueError(f"{path}: expected metadata.yaml and exactly one .db3")
    conn = sqlite3.connect(files[0].resolve().as_uri() + "?mode=ro", uri=True)
    try:
        if conn.execute("PRAGMA quick_check").fetchall() != [("ok",)]:
            raise ValueError(f"{path}: SQLite integrity check failed")
        entries = conn.execute(
            "SELECT name, type, serialization_format FROM topics"
        ).fetchall()
        for topic, expected_type in TOPICS.items():
            matches = [(kind, fmt) for name, kind, fmt in entries if name == topic]
            if matches != [(expected_type, "cdr")]:
                raise ValueError(f"{path}: missing/invalid topic {topic}: {matches}")
        grouped = {topic: [] for topic in TOPICS}
        writes = []
        for name, stamp, payload in conn.execute(
            "SELECT topics.name, messages.timestamp, messages.data "
            "FROM messages JOIN topics ON messages.topic_id = topics.id "
            "ORDER BY messages.id"
        ):
            if name in grouped:
                msg = Message(stamp, bytes(payload))
                grouped[name].append(msg)
                writes.append(msg)
        return grouped, max_backstep_ms(writes)
    finally:
        conn.close()


def compare(a, b, mean_limit, interval_limit, drift_limit):
    # Stable sort: recorded timestamp, then database row ID for ties.
    ac = sorted(a, key=lambda m: m.timestamp)
    bc = sorted(b, key=lambda m: m.timestamp)
    pa, pb = [m.payload for m in ac], [m.payload for m in bc]
    count_ok = len(pa) == len(pb) and len(pa) > 0
    ca, cb = Counter(pa), Counter(pb)
    missing = sum((ca - cb).values())
    extra = sum((cb - ca).values())
    content_ok = count_ok and missing == 0 and extra == 0
    order_ok = count_ok and pa == pb
    mismatches = sum(x != y for x, y in zip(pa, pb)) + abs(len(pa) - len(pb))
    write_order_equal = (
        count_ok and [m.payload for m in a] == [m.payload for m in b]
    )
    back_a, back_b = max_backstep_ms(a), max_backstep_ms(b)
    # Compare timing only when corresponding payloads are aligned.
    mae = peak = drift = None
    timing_ok = False
    span_a = (ac[-1].timestamp - ac[0].timestamp) / 1e9 if ac else None
    span_b = (bc[-1].timestamp - bc[0].timestamp) / 1e9 if bc else None
    if order_ok and len(ac) >= 2:
        delta = [
            abs((ac[i].timestamp - ac[i-1].timestamp)
                - (bc[i].timestamp - bc[i-1].timestamp)) / 1e6
            for i in range(1, len(ac))
        ]
        mae, peak = mean(delta), max(delta)
        drift = max(
            abs((x.timestamp - ac[0].timestamp)
                - (y.timestamp - bc[0].timestamp)) / 1e6
            for x, y in zip(ac, bc)
        )
        timing_ok = mae <= mean_limit and peak <= interval_limit and drift <= drift_limit
    return {
        "count_a": len(pa), "count_b": len(pb), "count_ok": count_ok,
        "content_ok": content_ok, "missing_payloads": missing,
        "extra_payloads": extra, "order_ok": order_ok,
        "ordered_position_mismatches": mismatches,
        "row_id_payload_order_equal": write_order_equal,
        "max_row_id_timestamp_backstep_a_ms": back_a,
        "max_row_id_timestamp_backstep_b_ms": back_b,
        "span_a_s": span_a, "span_b_s": span_b,
        "mean_interval_error_ms": mae, "max_interval_error_ms": peak,
        "max_relative_time_error_ms": drift,
        "timing_ok": timing_ok,
        "pass": count_ok and content_ok and order_ok and timing_ok,
    }


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("bag_a", nargs="?", default="experiment_A")
    p.add_argument("bag_b", nargs="?", default="experiment_B")
    p.add_argument("--mean-limit-ms", type=float, default=10)
    p.add_argument("--interval-limit-ms", type=float, default=100)
    p.add_argument("--drift-limit-ms", type=float, default=250)
    p.add_argument("--json", type=Path, help="Save structured report")
    args = p.parse_args()
    if min(args.mean_limit_ms, args.interval_limit_ms, args.drift_limit_ms) < 0:
        p.error("Timing limits must be nonnegative.")
    if Path(args.bag_a).resolve() == Path(args.bag_b).resolve():
        p.error("A and B must be different bag directories.")
    try:
        a, back_a = read_bag(args.bag_a)
        b, back_b = read_bag(args.bag_b)
    except (OSError, sqlite3.Error, ValueError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2
    thresholds = {
        "mean_interval_ms": args.mean_limit_ms,
        "max_interval_ms": args.interval_limit_ms,
        "max_relative_time_ms": args.drift_limit_ms,
    }
    reports = {
        t: compare(a[t], b[t], *thresholds.values()) for t in TOPICS
    }
    # Large regressions in row order warrant investigation even if the
    # timestamp-sorted timelines happen to match. Not proof of clock jumps.
    backstep_ok = max(back_a, back_b) <= args.interval_limit_ms
    passed = all(r["pass"] for r in reports.values()) and backstep_ok
    report = {
        "bag_a": args.bag_a, "bag_b": args.bag_b,
        "method": "CDR byte multiset; whole per-topic timestamp-ordered sequence; row-ID tie break",
        "thresholds": thresholds,
        "total_a": sum(r["count_a"] for r in reports.values()),
        "total_b": sum(r["count_b"] for r in reports.values()),
        "max_global_row_id_timestamp_backstep_a_ms": back_a,
        "max_global_row_id_timestamp_backstep_b_ms": back_b,
        "row_id_timestamp_backstep_ok": backstep_ok,
        "topics": reports, "pass": passed,
    }
    print("A:", args.bag_a, "| B:", args.bag_b)
    print("Thresholds (ms):", thresholds)
    print("Topic                 Count A/B    Count  Content Order  Misordered  Timing        Result")
    for t, r in reports.items():
        status = lambda value: "PASS" if value else "FAIL"
        timing = status(r["timing_ok"]) if r["mean_interval_error_ms"] is not None else "NOT ALIGNED"
        print(f"{t:21} {r['count_a']:5}/{r['count_b']:<5} "
              f"{status(r['count_ok']):6} {status(r['content_ok']):7} "
              f"{status(r['order_ok']):6} {r['ordered_position_mismatches']:10} "
              f"{timing:13} {status(r['pass'])}")
        print(f"  Span A/B: {r['span_a_s']} / {r['span_b_s']} s; "
              f"missing/extra payload occurrences: {r['missing_payloads']}/{r['extra_payloads']}")
        print(f"  Row-ID payload order equal: {r['row_id_payload_order_equal']}; "
              f"row-ID timestamp backsteps A/B: "
              f"{r['max_row_id_timestamp_backstep_a_ms']:.3f}/"
              f"{r['max_row_id_timestamp_backstep_b_ms']:.3f} ms")
        if r["mean_interval_error_ms"] is not None:
            print(f"  Mean/max interval error, maximum relative-time error: "
                  f"{r['mean_interval_error_ms']:.3f}/"
                  f"{r['max_interval_error_ms']:.3f}/"
                  f"{r['max_relative_time_error_ms']:.3f} ms")
    print(f"Total: {report['total_a']} / {report['total_b']}")
    print(f"Max global row-ID timestamp backstep A/B: {back_a:.3f}/{back_b:.3f} ms")
    print("Timestamp backstep diagnostic:", "PASS" if backstep_ok else "FAIL")
    print("OVERALL:", "PASS" if passed else "FAIL")
    if args.json:
        args.json.parent.mkdir(parents=True, exist_ok=True)
        args.json.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    return 0 if passed else 1


if __name__ == "__main__":
    sys.exit(main())
