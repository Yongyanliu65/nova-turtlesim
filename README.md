
# NOVA Turtlesim Onramp Project

A ROS 2 Humble project built for the University of Texas at Dallas NOVA Onramp Task.

This project demonstrates ROS 2 communication, custom messages, autonomous turtle control, Docker containerization, and graphical applications running inside Docker.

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
- ROS 2 Humble compiled from source
- Python 3.10
- VS Code with WSL integration
- WSLg for Linux GUI display

Approximately 10 GB of WSL memory and 6 GB of swap were allocated during development.

The provided Docker Compose setup is intended for a Linux environment with an accessible X11 display. It was tested under WSLg.

## Build Instructions

First, install Docker Engine and the Docker Compose plugin.

Clone the repository and enter the project directory:

```bash
git clone https://github.com/Yongyanliu65/nova-turtlesim.git
cd nova-turtlesim
```

Build all required components:

```bash
./scripts/build.sh
```

The build script:

1. Builds the ROS 2 Humble image from Ubuntu Jammy.
2. Compiles the required ROS 2 packages from source.
3. Builds the Docker runtime image.
4. Compiles the custom ROS 2 workspace.

The first build requires internet access and may use substantial disk space and memory. Later builds can reuse Docker's cache.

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

## References

- NOVA Onramp Task: https://nova-utd.github.io/navigator/onboarding/onramp.html
- ROS 2 Humble Documentation: https://docs.ros.org/en/humble/
- Docker Documentation: https://docs.docker.com/

## ROS 2 Recording and Replay Validation

Three independent experiments successfully passed
strict message count, content, ordering, and relative
timing validation, covering 42,556 messages.

- [Experimental Procedure](docs/rosbag_validation.md)
- [Experimental Results](results/rosbag_validation/summary.md)
### Documentation and Results

- [Experiment Protocol](docs/rosbag_validation.md)
- [Experiment Results and Attempt Log](results/rosbag_validation/attempts.md)
- [Strict Validation Report](results/rosbag_validation/original_pair/verification.txt)
- [Strict Validation Script](scripts/verify_bags_strict.py)

### Conclusion

Successful recording, replay, and payload preservation
were demonstrated. Strict message-order and timing
fidelity remain unresolved.

## STEP 2: ROS 2 Bag Data Analysis

Python-based ROS 2 data analysis with message
deserialization, timing statistics, trajectory
visualization, and automated integrity validation.

All six automated tests and twelve reproducibility
and integrity checks passed.

- [Experiment Documentation](docs/bag_data_analysis.md)
- [Analysis Results](results/bag_analysis/trial_02/)
- [Analysis Script](scripts/analyze_turtle_bag.py)

## ROS 2 Rosbag2 Source Code Study

STEP 3 investigates the internal recording and playback
pipelines of ROS 2 Humble rosbag2.

- Source version: 0.15.17
- Targeted source build: 3 packages completed
- Official SQLite storage tests: 21/21 passed

[Source Code Study](docs/rosbag_source_study.md)

[Build and Test Evidence](results/rosbag_source_study/)

## End-to-End ROS 2 System Validation

STEP 4 validates deterministic message recording,
storage, playback timing and topic filtering.

- Independent recordings: 3/3 passed
- Playback rates: 3/3 passed
- Deterministic sequence: 100/100 preserved
- Filtered playback: passed

[System Validation Report](docs/rosbag_system_validation.md)

[Experimental Evidence](results/rosbag_system_validation/)