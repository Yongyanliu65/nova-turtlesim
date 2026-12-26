# ROS 2 Robotic Data Recording and Replay Validation

## Objective and scope

This follow-up to the NOVA Turtlesim Onramp investigates recording and replay
fidelity for ROS 2 topics. It evaluates counts, exact serialized payload
content (including duplicate occurrences), per-topic chronological sequence,
and relative timing. It distinguishes data preservation from deterministic
replay and from proof that every original publication was captured.

## Environment and reproducible procedure

The original Onramp uses ROS 2 Humble built from source, Ubuntu 22.04 in WSL2,
Docker Compose, and two cooperating Turtlesim containers on ROS domain 42.
The following supplemental helper provides a reproducible Humble bag
environment independently of the source-built simulator. It uses the official
Humble binary image; the simulator's source-built Docker images are unchanged.
The helper and GUI commands still require local runtime validation.

From the project root (build the original project first if necessary):

```bash
sudo docker build -t nova-turtlesim-bags -f docker/Dockerfile.bags .
mkdir -p results/rosbag_validation/trial_02
sudo docker compose up -d
sudo docker compose ps
```

In a second WSL terminal, enter a helper container on the live domain:

```bash
bash scripts/bag_shell.sh 42
ros2 topic list -t
ros2 bag record -s sqlite3 \
  -o results/rosbag_validation/trial_02/experiment_A \
  --qos-profile-overrides-path reliable_qos.yaml \
  /turtle1/pose /turtle2/pose /turtle1/cmd_vel /turtle2/cmd_vel
```

Wait for the four subscriptions to be established. Operate Turtlesim for
30–40 seconds, then Ctrl+C to finalize A. Save the bag information:

```bash
ros2 bag info results/rosbag_validation/trial_02/experiment_A \
  | tee results/rosbag_validation/trial_02/info_A.txt
exit
```

Stop the original nodes with `sudo docker compose down` in the host terminal.
Use separate helper terminals on domain 43 for replay and rerecording, so live
simulation publishers cannot contaminate the result.

Player terminal:

```bash
bash scripts/bag_shell.sh 43
ros2 node list
ros2 bag play results/rosbag_validation/trial_02/experiment_A \
  --start-paused --rate 1.0 \
  --qos-profile-overrides-path reliable_qos.yaml
```

Recorder terminal:

```bash
bash scripts/bag_shell.sh 43
ros2 bag record -s sqlite3 \
  -o results/rosbag_validation/trial_02/experiment_B \
  --qos-profile-overrides-path reliable_qos.yaml \
  /turtle1/pose /turtle2/pose /turtle1/cmd_vel /turtle2/cmd_vel
```

Wait for all subscriptions before pressing Space once in the player terminal.
Keep the replay rate at 1.0 during a nominal fidelity trial. When playback
finishes, wait briefly for pending data to drain, Ctrl+C the recorder, then:

```bash
ros2 bag info results/rosbag_validation/trial_02/experiment_B \
  | tee results/rosbag_validation/trial_02/info_B.txt
exit
```

Optionally, use a third domain-43 helper to inspect publisher/subscriber
endpoints or run `python3 scripts/replay_viewer.py` before resuming playback.
The viewer subscribes only to the historical Pose messages and draws both
paths and headings. It does not simulate physics or publish replacement
poses. Record genuine observations, screenshot/video if available, and the
node graph. Do not run a second Turtlesim during four-topic validation: it
publishes its own pose and would contaminate B. A separate command-only replay
into a fresh simulator can be used for behavioral demonstration, not as
evidence of exact historical pose reproduction.

The QoS override requests reliable, volatile, keep-all delivery. It improves
delivery reliability but does not prove loss-free recording, deterministic
scheduling, or timestamp fidelity.

## Validation

From the WSL project root, run the strict independent SQLite audit:

```bash
python3 -m unittest discover -s scripts -p test_verify_bags_strict.py
python3 scripts/verify_bags_strict.py experiment_A experiment_B \
  --json results/rosbag_validation/original_pair/verification.json
```

For a new trial:

```bash
python3 scripts/verify_bags_strict.py \
  results/rosbag_validation/trial_02/experiment_A \
  results/rosbag_validation/trial_02/experiment_B \
  --json results/rosbag_validation/trial_02/verification.json \
  > results/rosbag_validation/trial_02/verification.txt
status=$?
cat results/rosbag_validation/trial_02/verification.txt
echo "Validator exit status: $status"
```

The strict script requires an uncompressed, single-file SQLite bag directory
with metadata.yaml (as in the supplied data). It checks nonzero counts, topic
types, exact CDR-byte multisets and full per-topic sequences in recorded
timestamp order (ties broken by SQLite row ID). Comparison of timing uses
corresponding payload positions only when sequences align. It ignores the
absolute recording start times. Timing criteria are mean absolute interval
error <= 10 ms, max interval error <= 100 ms, and max cumulative relative-time
error <= 250 ms. The cumulative limit is an additional project-level criterion;
these are not official ROS guarantees. A large row-ID timestamp backstep
is also flagged as a diagnostic, not proof of a clock jump.

Exit codes: 0 strict pass, 1 validation failure, 2 invalid input/read error.
Do not silently treat a content multiset match as a sequence match. Duplicate
identical payloads cannot establish distinct source identities or order.

## Verified original result

| Topic | Count A | Count B | Exact CDR multiset | Timestamp-ordered sequence | Different positions |
|---|---:|---:|---|---|---:|
| /turtle1/pose | 2454 | 2454 | PASS | FAIL | 450 |
| /turtle2/pose | 2454 | 2454 | PASS | FAIL | 450 |
| /turtle1/cmd_vel | 340 | 340 | PASS | FAIL | 58 |
| /turtle2/cmd_vel | 341 | 341 | PASS | FAIL | 58 |
| Total | 5589 | 5589 | PASS | FAIL | — |

The original metadata reports durations of 34.007931740 s for A and
30.972939571 s for B, differing by 3.034992169 s. In database row-ID order,
the maximum timestamp regressions are 2.853 s in A and 2.923 s in B.
The velocity sequences in row-ID order match but the pose sequences do not.
Different positions are not a direct count of distinct reordered source
messages: a single shift can produce multiple positional mismatches.
Timing cannot be strictly validated when message sequences fail to align.

The count and payload evidence establishes that B contains the exact multiset
of the four target topics' recorded A messages. It cannot establish
zero packet loss during original capture or deterministic replay.

See [original evidence](../results/rosbag_validation/original_pair/verification.txt)
and [method/attempt records](../results/rosbag_validation/attempts.md).

## Investigation and limitations

The experimenter reports trying repeated runs, slower recording/playback
conditions, reliable QoS and forced ordering, without achieving a strict
sequence pass. Exact commands, settings, run IDs, output counts and timings
for these extra attempts have not been supplied for this audit. The original
pair is independently verified; additional trials should be documented from
actual artifacts, not inferred from this narrative.

One working hypothesis is that recorder buffering, asynchronous write
scheduling, timestamp assignment and neighboring-message ordering differences
influence the stored chronology. The current evidence does not isolate disk
write latency as the cause. Storage row order, reception timestamps and
source publication order are different observations, and the recorded Pose
and Twist messages do not provide a unique source sequence number.

A follow-up controlled diagnostic could publish messages with explicit
monotonically increasing sequence IDs and source timestamps, track observed
arrival order at the subscriber, and compare those IDs in each bag. This
would distinguish loss, duplication, reordering and clock effects more
precisely. A wall-clock vs monotonic-clock monitor is also supplied
(`python3 scripts/watch_clock.py`); neither diagnostic has been run on the
experimenter's PC as part of this offline review.

**Conclusion: partial success.** Recording and replay payload preservation
are demonstrated by the original pair; strict order and timing fidelity are
not demonstrated. Independent documented repetitions (three) and actual
replay observations remain required for full sign-off. A reproducibility
procedure is now provided, but no clean-environment runtime pass is claimed.

## Visual Replay Reproduction

The existing `nova-with-bag` Docker image contains two ROS 2 Humble environments. Both must be sourced to make rosbag2, geometry_msgs, and turtlesim available.

Stop the original simulation before replay:

```bash
cd ~/projects/nova-turtlesim
sudo docker compose down
```

### Terminal 1: Start the Read-Only Replay Viewer

```bash
sudo docker run --rm -it \
  --network host --ipc host \
  -e ROS_DOMAIN_ID=43 \
  -e ROS_LOCALHOST_ONLY=0 \
  -e DISPLAY="$DISPLAY" \
  -v /tmp/.X11-unix:/tmp/.X11-unix \
  -v "$PWD:/data:ro" \
  -w /data \
  nova-with-bag bash -c '
    source /opt/ros/humble/setup.bash
    source /opt/ros2_humble/install/local_setup.bash
    python3 scripts/replay_viewer.py
  '
```

### Terminal 2: Replay Bag A

```bash
sudo docker run --rm -it \
  --network host --ipc host \
  -e ROS_DOMAIN_ID=43 \
  -e ROS_LOCALHOST_ONLY=0 \
  -v "$PWD:/data:ro" \
  -w /data \
  nova-with-bag bash -c '
    source /opt/ros/humble/setup.bash
    source /opt/ros2_humble/install/local_setup.bash
    ros2 bag play experiment_A \
      --start-paused \
      --qos-profile-overrides-path reliable_qos.yaml
  '
```

Press SPACE in Terminal 2 to resume playback.

The replay uses ROS Domain ID 43 to isolate historical data from the original simulation. The project directory is mounted as read-only to protect the recorded data.

### Observed Results

- Turtle 1: 2454 pose messages received.
- Turtle 2: 2454 pose messages received.
- Total: 4908 pose messages received.
- Both historical trajectories were successfully visualized.

Successful visualization and matching message counts do not establish strict ordering or timing fidelity.

See the [visual replay observation report](../results/rosbag_validation/original_pair/replay_observation.md) for additional evidence and limitations.