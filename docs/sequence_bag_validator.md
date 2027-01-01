# ROS 2 Sequence Bag Validator

## 1. Purpose

The sequence bag validator checks deterministic ROS 2
recordings produced during STEP 4.

It validates topic metadata, message counts, sequence
integrity, ordering, and recorded time spans.

The existing validation criteria are preserved during
the refactoring.

## 2. Input

The command-line interface accepts:

- A path to an existing ROS 2 SQLite3 bag.
- An output path for the JSON validation report.

Example:

```bash
python3 scripts/verify_sequence_bag.py \
  results/rosbag_system_validation/trial_01_retry/bag \
  --output results/validator_tooling/valid_bag.json
```

## 3. Validation Contract

| Check | Acceptance criterion |
|---|---|
| Required topics | Exactly /step4/sequence and /turtle1/pose |
| Sequence message type | std_msgs/msg/Int32 |
| Pose message type | turtlesim/msg/Pose |
| Sequence message count | Exactly 100 |
| Pose message count | Greater than zero |
| Sequence content | Exactly the integers 0 through 99 |
| Missing sequence IDs | None |
| Duplicate sequence IDs | None |
| Sequence ordering | Strictly increasing from 0 through 99 |
| Sequence time span | Greater than zero |
| Bag readability | The bag can be opened and read successfully |

A readable bag passes only when all required validation
conditions are satisfied.

The validator must not silently accept missing topics,
incorrect message types, incomplete sequences, duplicated
values, or reordered messages.

## 4. JSON Report

The report preserves the existing fields used by
the STEP 4 summary tool:

- bag
- topics
- message_counts
- total_messages
- bag_duration_s
- sequence_duration_s
- sequence_values
- sequence_timestamps_ns
- missing_ids
- duplicate_count
- strict_sequence_match
- result

Additional diagnostic fields may be introduced:

- missing_topics
- unexpected_topics
- incorrect_topic_types
- out_of_range_ids
- out_of_order_pairs
- diagnostics

The report must provide sufficient information to identify
why a validation failed.

For unreadable input, an error report should be generated
when the output destination is writable.

## 5. Exit Codes

| Exit code | Meaning |
|---|---|
| 0 | Validation passed |
| 1 | Readable bag failed one or more validation checks |
| 2 | Invalid input, bag reading error, or report output error |

Failure cases must provide readable diagnostic information.

## 6. Testing Strategy

Pure validation functions will be tested using in-memory
data without requiring an active ROS 2 network.

Test cases include:

- Valid sequence.
- Missing sequence ID.
- Duplicate sequence ID.
- Reordered sequence.
- Out-of-range sequence value.
- Missing required topic.
- Incorrect topic type.
- Unexpected topic.
- Empty pose topic.
- Invalid sequence time span.

Integration testing will use an existing successful STEP 4
bag and a nonexistent bag path.

Original experimental bags and reports must remain unchanged.

## 7. Scope and Limitations

Bag duration is calculated from stored message timestamps.

Sequence duration measures the recorded time span between
the first and last sequence messages.

Neither measurement represents individual-message latency.

The validator does not establish global cross-topic ordering,
exact per-message replay timing, pose payload correctness,
or universal ROS 2 communication reliability.