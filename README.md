# NOVA Turtlesim Onramp Project

A ROS 2 Humble project built for the University of Texas at Dallas NOVA Onramp Task, extended through robotic data recording, analysis, source-code study, and end-to-end system validation.

This project demonstrates ROS 2 communication, custom messages, autonomous turtle control, Docker containerization, graphical applications running inside Docker, and reproducible rosbag2 experiments.

## Features

- ROS 2 Humble compiled from source on Ubuntu 22.04
- Mouse-controlled navigation for Turtle 1
- Autonomous chasing and fleeing for Turtle 2
- Automatic mode switching every 10 seconds
- Custom ROS 2 message (`ChaseMode.msg`)
- Three custom ROS 2 nodes
- Two ROS 2 launch files
- Cross-container communication using DDS
- Automated build and launch workflow
- ROS 2 data recording and replay validation
- Python-based robotic data analysis and trajectory visualization
- Targeted rosbag2 source compilation and upstream testing
- Deterministic end-to-end system validation

## Architecture

### Container A

Runs `container_a.launch.py`:

- Turtlesim graphical simulator
- Turtle 2 spawning through the `/spawn` service
- `mouse_controller` node

### Container B

Runs `container_b.launch.py`:

- `turtle_chaser` node
- `mode_switcher` node

Both containers share ROS_DOMAIN_ID 42 and communicate using ROS 2 DDS.

## ROS 2 Topics

| Topic | Message Type | Purpose |
|---|---|---|
| `/turtle1/pose` | turtlesim/msg/Pose | Turtle 1 position |
| `/turtle2/pose` | turtlesim/msg/Pose | Turtle 2 position |
| `/turtle1/cmd_vel` | geometry_msgs/msg/Twist | Mouse navigation commands |
| `/turtle2/cmd_vel` | geometry_msgs/msg/Twist | Chase/flee commands |
| `/turtle2/chase_mode` | nova_turtlesim_interfaces/msg/ChaseMode | Behavior mode |

The custom ChaseMode message defines:

- `CHASE = 0`
- `FLEE = 1`

## Development Environment

This project was developed and tested with:

- Windows 11
- WSL2 with Ubuntu 22.04
- Docker Engine and Docker Compose
- ROS 2 Humble
- Python 3.10
- VS Code with WSL integration
- WSLg for Linux GUI display
- Fast DDS
- SQLite3 for rosbag2 storage

Approximately 10 GB of WSL memory and 6 GB of swap were allocated during development.

The Onramp implementation uses a source-built ROS 2 Humble environment. The rosbag2 experiments use a separate Humble binary-based Docker environment. Targeted rosbag2 source compilation is performed in an isolated development workspace.

The provided Docker Compose setup is intended for a Linux environment with an accessible X11 display. It was tested under WSLg.

## Build Instructions

First, install Docker Engine and the Docker Compose plugin.

Clone the repository and enter the project directory:

```bash
git clone https://github.com/Yongyanliu65/nova-turtlesim.git
cd nova-turtlesim
```

Build all required Onramp components:

```bash
./scripts/build.sh
```

The build script:

1. Builds the ROS 2 Humble image from Ubuntu Jammy.
2. Compiles the required ROS 2 packages from source.
3. Builds the Docker runtime image.
4. Compiles the custom ROS 2 workspace.

The first build requires internet access and may use substantial disk space and memory. Later builds can reuse Docker's cache.

Additional rosbag2 experiment environments and build procedures are documented in the individual study guides below.

## Run the Project

Start both containers:

```bash
sudo docker compose up -d
```

Check container status:

```bash
sudo docker compose ps
```

Both `nova-container-a` and `nova-container-b` should be running.

Move the mouse pointer inside the Turtlesim window to control Turtle 1.

Turtle 2 automatically switches between chasing and fleeing every 10 seconds.

## Verify ROS 2 Communication

List available nodes from Container B:

```bash
sudo docker exec nova-container-b bash -lc \
  'source /opt/ros2_humble/install/local_setup.bash && source /workspace/install/local_setup.bash && ros2 node list'
```

The expected nodes are:

- `/turtlesim`
- `/mouse_controller`
- `/turtle_chaser`
- `/mode_switcher`

Verify cross-container message delivery:

```bash
sudo docker exec nova-container-b bash -lc \
  'source /opt/ros2_humble/install/local_setup.bash && source /workspace/install/local_setup.bash && ros2 topic echo --once /turtle1/pose'
```

## Stop the Project

```bash
sudo docker compose down
```

This stops the containers without deleting the source code or built Docker images.

## Troubleshooting

**GUI does not appear**

Check the DISPLAY environment variable and confirm that WSLg/X11 is working.

```bash
echo "$DISPLAY"
ls -ld /tmp/.X11-unix
```

**ROS 2 nodes cannot discover each other**

Check that both containers are running and use the same ROS_DOMAIN_ID.

**Turtle 1 does not follow the mouse**

Move the pointer inside the Turtlesim window. Mouse input depends on X11 window access.

**Check application logs**

```bash
sudo docker compose logs --tail=100
```

## Known Limitations

- Mouse control currently depends on X11/WSLg behavior.
- The Compose configuration uses host networking and host IPC for local development.
- The proportional controller uses basic boundary avoidance rather than a full path-planning algorithm.
- A clean-machine build has not yet been independently verified.

## ROS 2 Rosbag2 Study and System Validation

This study extends the NOVA Onramp implementation through four stages of ROS 2 data engineering, source-code investigation, and experimental system validation.

All experiments use ROS 2 Humble and simulated robots. No physical robot hardware is required.

### Study Roadmap

| Step | Scope | Documentation | Evidence |
|---|---|---|---|
| 1. Recording and Replay | Topic recording, bag inspection, playback, and message integrity validation | [Recording and replay guide](docs/rosbag_validation.md) | [Experiment results](results/rosbag_validation/) |
| 2. Data Analysis | rosbag2_py reading, deserialization, timing statistics, trajectory visualization, and integrity checks | [Data analysis guide](docs/bag_data_analysis.md) | [Analysis script](scripts/analyze_turtle_bag.py) · [Analysis results](results/bag_analysis/trial_02/) |
| 3. Source Study | Humble source-code tracing, targeted storage-layer compilation, and upstream SQLite testing | [Source study](docs/rosbag_source_study.md) | [Build and test evidence](results/rosbag_source_study/) |
| 4. System Validation | Deterministic sequence recording, multi-rate playback, topic filtering, and failure diagnostics | [System validation report](docs/rosbag_system_validation.md) | [Experiment results](results/rosbag_system_validation/) |

### Validated Results

#### STEP 1 — Recording and Replay Validation

Three subsequent independent recording and replay trials
passed the configured message-count, serialized-content,
per-topic ordering, and relative timing checks.

These successful trials covered 42,556 recorded messages,
with matching replay recordings.

The earlier recording and replay pair failed the strict
ordering and timing checks. The cause of its timestamp
regressions remains unresolved.

- [Experimental summary](results/rosbag_validation/summary.md)
- [Experiment results and attempt log](results/rosbag_validation/attempts.md)
- [Original failed strict validation report](results/rosbag_validation/original_pair/verification.txt)
- [Strict validation script](scripts/verify_bags_strict.py)

#### STEP 2 — ROS 2 Bag Data Analysis

Python-based robotic data analysis was implemented using rosbag2_py, message deserialization, timing statistics, trajectory visualization, and automated integrity validation.

Results:

- Automated tests: 6/6 passed
- Reproducibility and integrity checks: 12/12 passed
- Original bag integrity preserved
- Machine-readable statistics, CSV files, and trajectory plots generated

#### STEP 3 — Rosbag2 Source Study and Targeted Storage-Layer Validation

The internal recording and playback pipelines of ROS 2 Humble rosbag2 were examined at the source-code level.

Results:

- Pinned source version: 0.15.17
- Targeted source build: 3 packages completed
- Selected upstream SQLite storage tests: 21/21 passed

The compiled packages were rosbag2_test_common, rosbag2_storage, and rosbag2_storage_default_plugins.

The rosbag2_cpp and rosbag2_transport components were studied at the source-code level but were not rebuilt or independently tested during this stage.

#### STEP 4 — End-to-End System Validation

A deterministic Int32 sequence containing values 0 through 99 was used to validate publication, live reception, recording, storage, and replay.

Results:

- Independent recordings: 3/3 passed
- Playback rates: 3/3 passed
- Deterministic sequence: 100/100 preserved in every accepted recording and playback experiment
- Missing, duplicated, or reordered sequence messages: 0
- Filtered playback: passed
- Automated experimental summary: PASS

Playback-rate behavior and measured sequence duration:

| Playback Rate | Expected Sequence Duration | Measured Sequence Duration | Result |
|---|---:|---:|---|
| 0.5x | 19.840410 s | 19.840320 s | PASS |
| 1.0x | 9.920205 s | 9.920337 s | PASS |
| 2.0x | 4.960103 s | 4.960110 s | PASS |

All tested playback rates satisfied the predefined 20% timing tolerance.

See the [consolidated validation summary](results/rosbag_system_validation/summary.txt) for the automated acceptance results.

## Phase 2: Automated Bag Validation Tool

The existing STEP 4 bag validator was refactored into a
reusable automated validation tool.

- ROS-independent validation functions
- Structured error diagnostics and JSON reports
- Explicit success and failure exit codes
- Automated unit tests: 14/14 passed
- Real bag integration: PASS
- Backward compatibility: 12/12 original report fields preserved

### Quick Start

Run the automated unit tests from the repository root.
ROS 2 is not required for these tests.

```bash
python3 -m unittest discover \
  -s scripts \
  -p 'test_verify_sequence_bag.py' -v
```

Expected result: 14 tests passed.

Build the ROS 2 Humble bag analysis environment if needed:

```bash
sudo docker build \
  -t nova-turtlesim-bags \
  -f docker/Dockerfile.bags .
```

Enter the Docker environment:

```bash
bash scripts/bag_shell.sh 43
```

Validate the existing STEP 4 bag:

```bash
python3 scripts/verify_sequence_bag.py \
  results/rosbag_system_validation/trial_01_retry/bag \
  --output results/validator_tooling/reproduced_valid_bag.json
```

Expected result: `OVERALL: PASS`, exit code 0.

Test error handling with a nonexistent bag path:

```bash
python3 scripts/verify_sequence_bag.py \
  results/validator_tooling/nonexistent_bag \
  --output results/validator_tooling/reproduced_invalid_bag.json
```

Expected result: `BAG_NOT_FOUND`, `OVERALL: FAIL`, exit code 2.

The reproduction commands generate separate reports without
overwriting the original experimental evidence.

For the full validation contract, report format, and limitations,
see [Validation Contract and Usage](docs/sequence_bag_validator.md).

### Documentation and Evidence

- [Validation Contract and Usage](docs/sequence_bag_validator.md)
- [Validation Tool](scripts/verify_sequence_bag.py)
- [Automated Tests](scripts/test_verify_sequence_bag.py)
- [Test Results](results/validator_tooling/)

### Reproducibility

Each study stage provides its own experimental procedure, execution commands, validation criteria, and supporting evidence.

The [STEP 4 system validation report](docs/rosbag_system_validation.md) provides the complete end-to-end experimental procedure, including:

- Deterministic sequence publication
- Independent recording trials
- Bag storage verification
- Multi-rate playback
- Topic filtering
- Failure diagnostics
- Automated result verification

Successful and unsuccessful experimental results are retained to support reproducibility and transparent reporting.

### Validation Scope and Limitations

STEP 1 demonstrated successful per-topic message integrity,
ordering, and relative timing validation across three
subsequent independent trials covering 42,556 messages.

The root cause of the timestamp regressions observed in
the earlier unsuccessful STEP 1 experiment remains unresolved.

STEP 4 verified exact preservation of the 0–99 sequence
on the designated test topic across three independent
recordings, along with playback at 0.5x, 1.0x, and 2.0x
and topic-filtered playback.

Playback-rate behavior was evaluated using the elapsed
monotonic time between the first and last received
sequence messages.

These results do not establish:

- Absolute global ordering across different ROS topics.
- Exact per-message timestamp fidelity.
- Individual-message latency or real-time scheduling guarantees.
- Universal timing correctness across the entire rosbag2 system.

All conclusions are limited to the tested topics,
configurations, and environment.

## References

- NOVA Onramp Task: https://nova-utd.github.io/navigator/onboarding/onramp.html
- ROS 2 Humble Documentation: https://docs.ros.org/en/humble/
- ROS 2 Rosbag2: https://github.com/ros2/rosbag2
- Docker Documentation: https://docs.docker.com/