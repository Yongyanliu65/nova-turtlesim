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
The helper image build, dependency checks, bag inspection, and visual replay have been locally validated.

From the project root (build the original project first if necessary):

```bash
sudo docker build -t nova-turtlesim-bags -f docker/Dockerfile.bags .
mkdir -p results/rosbag_validation/trial_new
sudo docker compose up -d
sudo docker compose ps
```

In a second WSL terminal, enter a helper container on the live domain:

```bash
bash scripts/bag_shell.sh 42
ros2 topic list -t | tee results/rosbag_validation/trial_new/topics_live.txt
ros2 bag record -s sqlite3 \
  -o results/rosbag_validation/trial_new/experiment_A \
  --qos-profile-overrides-path reliable_qos.yaml \
  /turtle1/pose /turtle2/pose /turtle1/cmd_vel /turtle2/cmd_vel
```

Wait for the four subscriptions to be established. Operate Turtlesim for
30–40 seconds, then Ctrl+C to finalize A. Save the bag information:

```bash
ros2 bag info results/rosbag_validation/trial_new/experiment_A \
  | tee results/rosbag_validation/trial_new/info_A.txt
exit
```

Stop the original nodes with `sudo docker compose down` in the host terminal.
Use separate helper terminals on domain 43 for replay and rerecording, so live
simulation publishers cannot contaminate the result.

Player terminal:

```bash
bash scripts/bag_shell.sh 43
ros2 node list
ros2 bag play results/rosbag_validation/trial_new/experiment_A \
  --start-paused --rate 1.0 \
  --qos-profile-overrides-path reliable_qos.yaml
```

Recorder terminal:

```bash
bash scripts/bag_shell.sh 43
ros2 topic list -t | tee results/rosbag_validation/trial_new/topics_replay.txt
ros2 bag record -s sqlite3 \
  -o results/rosbag_validation/trial_new/experiment_B \
  --qos-profile-overrides-path reliable_qos.yaml \
  /turtle1/pose /turtle2/pose /turtle1/cmd_vel /turtle2/cmd_vel
```

Wait for all subscriptions before pressing Space once in the player terminal.
Keep the replay rate at 1.0 during a nominal fidelity trial. When playback
finishes, wait briefly for pending data to drain, Ctrl+C the recorder, then:

```bash
ros2 bag info results/rosbag_validation/trial_new/experiment_B \
  | tee results/rosbag_validation/trial_new/info_B.txt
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
  results/rosbag_validation/trial_new/experiment_A \
  results/rosbag_validation/trial_new/experiment_B \
  --json results/rosbag_validation/trial_new/verification.json \
  > results/rosbag_validation/trial_new/verification.txt
status=$?
cat results/rosbag_validation/trial_new/verification.txt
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

## Investigation and Limitations

The original recording and replay experiment preserved
message counts and serialized payload content but failed
strict message ordering and relative timing validation.

Database analysis identified timestamp regressions of
approximately 2.8–2.9 seconds in the original bags.

Several potential contributing factors were investigated:

- Recorder buffering and asynchronous storage writes.
- WSL2 and Windows system clock synchronization.
- Mixed source-built and binary ROS 2 runtime libraries.
- Fast DDS transport and shared-memory communication.
- QoS configuration and message delivery reliability.

The experimental environment was subsequently improved
through a dedicated binary ROS 2 Humble image, UDP-only
Fast DDS transport, consistent QoS configuration, and
isolated recording and replay domains.

Three independent experiments (Trial 02, Trial 03, and
Trial 04) successfully passed strict validation,
covering a total of 42,556 messages.

All three experiments demonstrated:

- Identical message counts.
- Identical serialized payload content.
- Identical per-topic message sequences.
- Relative timing errors within predefined thresholds.
- Zero recorded timestamp regressions.

The maximum relative timing errors were 1.831 ms,
16.533 ms, and 2.336 ms, respectively.

Additional clock monitoring and sequence-based diagnostic
experiments were performed without detecting timestamp
regressions or sequence gaps in the monitored runs.

The exact root cause of the original historical failures
has not been conclusively established. The successful
results demonstrate that the revised workflow satisfies
the experimental validation criteria under the tested
conditions.

Independent reproduction on a separate clean machine
and further historical root-cause analysis remain
future work.

See [Experimental Summary](../results/rosbag_validation/summary.md)
for detailed results.

## Visual Replay Reproduction

The standardized `nova-turtlesim-bags` helper image provides all required ROS 2 Humble dependencies without mixing separate ROS installations.

From the project root, build the helper image and stop the original simulation:

```bash
cd ~/projects/nova-turtlesim
sudo docker build -t nova-turtlesim-bags -f docker/Dockerfile.bags .
sudo docker compose down
```

### Terminal 1: Start the Replay Viewer

```bash
bash scripts/bag_shell.sh 43
python3 scripts/replay_viewer.py
```

### Terminal 2: Replay Bag A

```bash
bash scripts/bag_shell.sh 43

ros2 bag play experiment_A \
  --start-paused \
  --rate 1.0 \
  --qos-profile-overrides-path reliable_qos.yaml
```

Press SPACE in Terminal 2 to resume playback.

ROS Domain ID 43 isolates the replay from the original simulation. The visualization node subscribes to historical pose messages without publishing replacement poses or control commands.

### Runtime Validation

On December 26, 2026, the standardized helper image was successfully built from the supplied Dockerfile.

The following checks were completed:

- ROS 2 bag CLI availability.
- Availability of geometry_msgs, turtlesim, rclpy, and Tkinter.
- Successful reading of both original bags, each containing 5,589 messages.
- Visual replay of historical pose data.
- Reproduction of the strict validation failure using the original bag pair.

The original visual replay received 2,454 pose messages for each turtle, totaling 4,908 messages.

Successful visualization and matching message counts do not establish strict ordering or timing fidelity.

See the [visual replay observation report](../results/rosbag_validation/original_pair/replay_observation.md) for recorded evidence.

The standardized helper image, visual replay procedure,
and complete recording and rerecording workflow have
been successfully validated locally.

Three independent recording and replay experiments
passed strict message count, content, ordering, and
relative timing validation.

Independent reproduction on a separate clean machine
remains future work.

### Observed Results

- Turtle 1: 2454 pose messages received.
- Turtle 2: 2454 pose messages received.
- Total: 4908 pose messages received.
- Both historical trajectories were successfully visualized.

Successful visualization and matching message counts do not establish strict ordering or timing fidelity.

See the [visual replay observation report](../results/rosbag_validation/original_pair/replay_observation.md) for additional evidence and limitations.

## Final Validation Results

Three independent recording and replay trials have
successfully passed strict validation.

- [Experimental Summary](../results/rosbag_validation/summary.md)
- [Trial 02](../results/rosbag_validation/trial_02/verification.txt)
- [Trial 03](../results/rosbag_validation/trial_03/verification.txt)
- [Trial 04](../results/rosbag_validation/trial_04/verification.txt)

The original failed experiments are retained for
diagnostic transparency and future investigation.

## Local Reproduction Validation

The standardized Docker image was successfully rebuilt
using the documented Dockerfile.

A new recording containing 9,744 messages across all
four target topics was successfully captured.

The recorded trajectories were successfully replayed
and visualized using the standardized helper container.

Evidence:

- [Docker build log](../results/rosbag_validation/trial_new/build.log)
- [Topic list](../results/rosbag_validation/trial_new/topics_live.txt)
- [Bag information](../results/rosbag_validation/trial_new/info_A.txt)
- [Replay screenshot](../results/rosbag_validation/trial_new/replay.png)

This run validates the local build-to-replay workflow.
Strict recording and rerecording fidelity was separately
demonstrated in Trials 02, 03, and 04.