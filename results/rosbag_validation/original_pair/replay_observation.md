# Visual Replay Validation

**Date:** December 26, 2026

**Source:** `experiment_A`

**Playback rate:** 1.0x

**ROS Domain ID:** 43

## Observations

The recorded historical pose messages were successfully replayed using rosbag2 and visualized through a read-only ROS 2 subscriber.

Both turtles displayed visible movement and historical trajectories during playback.

| Topic | Expected | Received |
|---|---:|---:|
| `/turtle1/pose` | 2454 | 2454 |
| `/turtle2/pose` | 2454 | 2454 |
| Total | 4908 | 4908 |

The observed message count matched the expected count for both pose topics.

## Evidence

![Final replay visualization](../media/replay_final.webp)

[Watch the full replay demonstration (Google Drive)](https://drive.google.com/file/d/1l3_-Jc54tCkqLU_IAWabfekt-87-50Zf/view)

## Limitations

Matching message counts and successful visualization do not establish exact message ordering or timing fidelity. The previously identified ordering and timing discrepancies remain unresolved.

The visualization reconstructs historical poses rather than rerunning the original simulation and control algorithms.
