# STEP 4: End-to-End ROS 2 System Validation

## 1. Objective

Validate deterministic message recording, storage, playback,
timing behavior and topic filtering in ROS 2 Humble.

The experiment uses turtlesim and a deterministic Int32
publisher without requiring physical robot hardware.

## 2. Environment

- Ubuntu 22.04 under WSL2
- ROS 2 Humble
- rosbag2 0.15.17
- Python 3.10.12
- Fast DDS with UDP-only configuration
- SQLite3 storage
- Live recording domain: 42
- Isolated playback domain: 43
- Default ROS node clock configuration

## 3. Experimental Method

The sequence publisher publishes 100 Int32 messages,
numbered 0 through 99, at approximately 10 Hz.

Each recording includes:

- /step4/sequence
- /turtle1/pose

The sequence is checked independently at publication,
live reception, bag storage and replay reception.

Recording and playback timing are measured separately.

## 4. Acceptance Criteria

- Exactly 100 sequence messages.
- Sequence values strictly equal 0 through 99.
- No missing, duplicated or reordered sequence messages.
- Publisher frequency within 10% of 10 Hz.
- Three independent successful recordings.
- Playback sequence duration within 20% of the expected
  duration at the selected playback rate.
- Filtered playback receives no pose messages.

Playback duration is measured using the subscriber's
monotonic clock between the first and last sequence
messages, excluding startup delay.

## 5. Reproduction Instructions

Build the existing bag image if needed:

```bash
sudo docker build -t nova-turtlesim-bags \
  -f docker/Dockerfile.bags .
```

Start the turtlesim project according to the main README:

```bash
sudo docker compose up -d
bash scripts/bag_shell.sh 42
```

Confirm pose communication:

```bash
timeout 10s ros2 topic echo /turtle1/pose --once
```

### Recording

Use a fresh result directory to avoid overwriting
previous experimental evidence.

```bash
ROOT=results/rosbag_system_validation_reproduction
TRIAL="$ROOT/trial_01_retry"
mkdir -p "$TRIAL"

python3 -u scripts/sequence_monitor.py \
  --timeout 180 \
  --pose-check present \
  --output "$TRIAL/monitor.json" \
  > "$TRIAL/monitor.log" 2>&1 &

MONITOR_PID=$!

sleep 2

(
    sleep 5

    python3 -u scripts/sequence_publisher.py \
      --expected-subscribers 2 \
      --wait-timeout 30 \
      --output "$TRIAL/publisher.json" \
      | tee "$TRIAL/publisher.log"
) &

ros2 bag record -s sqlite3 \
  --include-unpublished-topics \
  -o "$TRIAL/bag" \
  /step4/sequence \
  /turtle1/pose \
  2>&1 | tee -i "$TRIAL/record.log"
```

After the publisher reports PASS, press Ctrl+C to stop
the foreground recorder and then stop the monitor.

```bash
kill -INT "$MONITOR_PID"
wait "$MONITOR_PID"

ros2 bag info "$TRIAL/bag" \
  | tee "$TRIAL/bag_info.txt"

python3 scripts/verify_sequence_bag.py \
  "$TRIAL/bag" \
  --output "$TRIAL/verification.json"
```

Repeat using fresh directories named trial_02 and trial_03.

### Playback

Exit the recording container and stop the live simulation.

```bash
sudo docker compose down
bash scripts/bag_shell.sh 43
```

Use the same successful input bag for every playback rate.

```bash
ROOT=results/rosbag_system_validation_reproduction
BAG="$ROOT/trial_01_retry/bag"

for RATE in 1.0 0.5 2.0
do
    NAME="${RATE/./_}"
    REPLAY="$ROOT/replay/rate_$NAME"

    mkdir -p "$REPLAY"

    python3 -u scripts/sequence_monitor.py \
      --timeout 180 \
      --pose-check present \
      --output "$REPLAY/monitor.json" \
      > "$REPLAY/monitor.log" 2>&1 &

    MONITOR_PID=$!

    sleep 2

    ros2 bag play "$BAG" \
      -r "$RATE" \
      --delay 5 \
      --disable-keyboard-controls \
      --wait-for-all-acked 5000 \
      2>&1 | tee "$REPLAY/player.log"

    PLAYER_EXIT=${PIPESTATUS[0]}

    echo "Player exit code: $PLAYER_EXIT" \
      | tee "$REPLAY/player_exit_code.txt"

    sleep 1

    kill -INT "$MONITOR_PID"
    wait "$MONITOR_PID"

    MONITOR_EXIT=$?

    echo "Monitor exit code: $MONITOR_EXIT" \
      | tee "$REPLAY/monitor_exit_code.txt"
done
```

### Filtered Playback

```bash
REPLAY="$ROOT/replay/filtered"
mkdir -p "$REPLAY"

python3 -u scripts/sequence_monitor.py \
  --timeout 180 \
  --pose-check absent \
  --output "$REPLAY/monitor.json" \
  > "$REPLAY/monitor.log" 2>&1 &

MONITOR_PID=$!

sleep 2

(
    sleep 7

    {
        echo "=== Sequence topic ==="
        ros2 topic info /step4/sequence --verbose

        echo "=== Pose topic ==="
        ros2 topic info /turtle1/pose --verbose
    } | tee "$REPLAY/topic_info.txt"
) &

ros2 bag play "$BAG" \
  -r 1.0 \
  --delay 5 \
  --disable-keyboard-controls \
  --wait-for-all-acked 5000 \
  --topics /step4/sequence \
  2>&1 | tee "$REPLAY/player.log"

echo "Player exit code: ${PIPESTATUS[0]}" \
  | tee "$REPLAY/player_exit_code.txt"

sleep 1

kill -INT "$MONITOR_PID"
wait "$MONITOR_PID"

echo "Monitor exit code: $?" \
  | tee "$REPLAY/monitor_exit_code.txt"
```

Generate the consolidated result:

```bash
python3 scripts/summarize_step4.py --root "$ROOT"
```

## 6. Recording Results

| Trial | Published | Received | Bag sequence | Bag pose | Result |
|---|---:|---:|---:|---:|---|
| 01 retry | 100 | 100 | 100 | 2067 | PASS |
| 02 | 100 | 100 | 100 | 1693 | PASS |
| 03 | 100 | 100 | 100 | 1450 | PASS |

All three successful recordings contained a complete,
ordered sequence from 0 to 99.

## 7. Playback Results

The reference sequence duration was 9.920205 seconds.

| Rate | Expected duration (s) | Measured duration (s) | Received | Result |
|---|---:|---:|---:|---|
| 0.5x | 19.840410 | 19.840320 | 100 | PASS |
| 1.0x | 9.920205 | 9.920337 | 100 | PASS |
| 2.0x | 4.960103 | 4.960110 | 100 | PASS |

All rates satisfied the predefined 20% timing tolerance.

These results measure the overall sequence time span,
not individual message latency or scheduling jitter.

## 8. Topic Filtering Results

- Sequence messages received: 100
- Pose messages received: 0
- Sequence publisher count: 1
- Pose publisher count: 0
- Strict sequence validation: PASS

## 9. Troubleshooting and Failure Analysis

### Initial subscriber discovery failure

The publisher did not observe the required subscriber
match and therefore transmitted zero messages.

This was a startup discovery failure, not evidence of
message loss after publication.

### Initial message loss

In the initial same-container test, the publisher sent
100 messages, but the monitor received only 71.

Sequence IDs 0 through 28 were missing.

After requiring a stable subscription match for five
seconds, all 100 messages were received.

This mitigation was successful in subsequent experiments.
The precise underlying discovery or communication
mechanism was not conclusively established.

### Background recorder failure

An initial recorder process was stopped by the shell
while running in the background.

Changing the recorder to foreground execution resolved
the observed problem. Terminal input or job-control
behavior is the likely explanation.

The unsuccessful experiments were retained as diagnostic
evidence rather than overwritten.

## 10. Limitations

- Validation applies to the tested topics, environment
  and recording/playback configuration.
- Sequence numbers verify ordering within the
  deterministic test topic.
- The results do not establish a universal cross-topic
  message order.
- Sequence duration does not measure individual
  message latency or real-time scheduling guarantees.
- The experiment does not establish the root cause of
  the earlier STEP 1 timestamp regressions.

## 11. Evidence

See the [experimental results](../results/rosbag_system_validation/).

The directory includes raw bags, publisher reports,
subscriber reports, bag information, playback reports,
diagnostic evidence and the consolidated summary.

## 12. Conclusion

Three independent recordings, three playback rates,
and filtered playback were successfully validated.

The complete sequence of 100 messages was preserved
in every accepted experiment.

STEP 4: PASS within the defined experimental scope.