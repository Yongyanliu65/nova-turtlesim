# STEP 2: ROS 2 Robotic Bag Data Analysis

## Objective

Analyze recorded Turtlesim data using Python and ROS 2,
including message deserialization, timing statistics,
trajectory visualization, and automated integrity validation.

## Environment

- Ubuntu 22.04 / WSL2
- Docker
- ROS 2 Humble
- Python 3.10.12
- rosbag2_py, rclpy, Matplotlib, PyYAML and SQLite3

The existing `analyze_clock_probe.py` analyzes clock probe
messages. The new `analyze_turtle_bag.py` uses SequentialReader
to analyze the four Turtlesim topics.

## Reproduction

From the project root in WSL:

```bash
sudo docker build -t nova-turtlesim-bags -f docker/Dockerfile.bags .
bash scripts/bag_shell.sh 43
```

Inside the container:

```bash
for bag in A B; do
    python3 scripts/analyze_turtle_bag.py \
      results/rosbag_validation/trial_02/experiment_$bag \
      --output results/bag_analysis/trial_02/statistics_$bag.json \
      --export-dir results/bag_analysis/trial_02/$bag
done
```

Run the automated tests:

```bash
python3 -m unittest discover \
  -s scripts \
  -p 'test_analyze_turtle_bag.py' -v
```

No running simulator is required. Original bag files
are opened in read-only mode.

## Experimental Results

| Metric | Bag A | Bag B |
|---|---:|---:|
| Total messages | 10666 | 10666 |
| Decoded messages | 10666 | 10666 |
| Turtle 1 pose | 4597 | 4597 |
| Turtle 2 pose | 4598 | 4598 |
| Turtle 1 cmd_vel | 735 | 735 |
| Turtle 2 cmd_vel | 736 | 736 |
| Duration (s) | 73.543332065 | 73.543203467 |
| Storage timestamp backsteps | 0 | 0 |

All six automated tests and twelve integrity and
reproducibility checks passed.

The pose topics operated at approximately 62.5 Hz,
while the velocity command topics operated at
approximately 10 Hz.

Repeated analysis produced identical JSON and CSV
outputs. SHA-256 comparisons confirmed that the
original bag files remained unchanged.

## Statistical Method

Message intervals are calculated from timestamp-sorted
messages within each topic. Bag duration is calculated
from the global minimum and maximum recorded timestamps.

Timestamp regressions are separately checked in reader
order and SQLite row-ID order. Message counts and
duration are compared against rosbag metadata and
the official ros2 bag info output.

## Generated Artifacts

- [Environment](../results/bag_analysis/environment.txt)
- [Bag A Statistics](../results/bag_analysis/trial_02/statistics_A.json)
- [Bag B Statistics](../results/bag_analysis/trial_02/statistics_B.json)
- [Bag A Trajectory](../results/bag_analysis/trial_02/A/trajectory.png)
- [Bag B Trajectory](../results/bag_analysis/trial_02/B/trajectory.png)
- [Bag A CSV Data](../results/bag_analysis/trial_02/A/)
- [Bag B CSV Data](../results/bag_analysis/trial_02/B/)
- [Automated Tests](../results/bag_analysis/trial_02/validation.txt)
- [Reproducibility Report](../results/bag_analysis/trial_02/reproducibility.txt)

## Limitations

The analyzer supports the four target Turtlesim topics
and single-file SQLite3 bags.

The timestamps represent recorded bag timestamps.
Successful integrity checks do not independently prove
loss-free capture of all original publications.

Independent reproduction on another machine remains
future work.