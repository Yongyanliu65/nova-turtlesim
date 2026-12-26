## ROS 2 Robotic Data Recording and Replay Validation

This follow-up experiment evaluates the fidelity of recording and replaying
four ROS 2 Turtlesim topics. See the [experiment protocol and analysis](docs/rosbag_validation.md)
for complete recording, playback, rerecording and verification commands.

The original Bag A and Bag B each contain 5,589 messages. Per-topic counts
and exact serialized payload multisets match. However, strict chronological
sequence comparisons fail on all four topics, and timestamp anomalies require
further investigation. Repeated mitigation attempts did not establish a strict
pass; their exact settings and independent trial artifacts still need to be
documented. Disk-write latency is a hypothesis, not an established cause.

- [Experiment results and attempted mitigations](results/rosbag_validation/attempts.md)
- [Original pair's strict validation output](results/rosbag_validation/original_pair/verification.txt)
- [Strict validation script](scripts/verify_bags_strict.py)

**Status:** partial success; full replay order/timing fidelity and three
documented independent repetitions have not yet been established.
