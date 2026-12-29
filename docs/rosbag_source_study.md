# STEP 3: Rosbag2 Humble Source Study and Targeted Storage-Layer Validation

## 1. Environment and Source Version

- Operating system: Ubuntu 22.04 under WSL2
- ROS distribution: Humble
- Python: 3.10.12
- C++ compiler: GCC 11.4.0
- Upstream repository: https://github.com/ros2/rosbag2
- Release tag: 0.15.17
- Commit: bc63926c2e06efa480a957549be88b614fa96c82
- Installed rosbag2 package version: 0.15.17

The upstream release version matches the installed ROS 2
Humble rosbag2 package version.

Source compilation was performed in an isolated Docker
environment using the official Humble binary installation
as the underlay.

## 2. Recording Data Flow

The recording pipeline is:

```mermaid
flowchart TD
    A["ros2 bag record"] --> B["record.py"]
    B --> C["rosbag2_py: _transport.cpp"]
    C --> D["rosbag2_transport::Recorder"]
    D --> E["Generic ROS subscription"]
    E --> F["rosbag2_cpp::Writer"]
    F --> G["SequentialWriter"]
    G --> H["SqliteStorage"]
    H --> I["SQLite3 database"]
```

Important source locations:

| Source file | Responsibility |
|---|---|
| record.py | Parses recording arguments and invokes Recorder |
| _transport.cpp | Connects Python CLI to the C++ implementation |
| recorder.cpp | Discovers topics, subscribes and assigns timestamps |
| writer.cpp | Creates SerializedBagMessage objects |
| sequential_writer.cpp | Manages message buffering and storage |
| sqlite_storage.cpp | Writes messages into the SQLite database |

In recorder.cpp, the generic subscription callback passes
the serialized message, topic name, topic type and current ROS
node clock time to the Writer.

The Writer stores the timestamp in nanoseconds and forwards
the serialized message to the SequentialWriter.

Depending on cache configuration, messages are either written
directly to storage or buffered before being written.

The SQLite storage layer uses the timestamp already provided
by the Writer rather than generating a new timestamp when
writing the database row.

## 3. Core Data Structures

The SerializedBagMessage structure contains:

- serialized_data: serialized message payload.
- time_stamp: recorded message timestamp in nanoseconds.
- topic_name: the associated ROS topic.

TopicMetadata contains the topic name, message type,
serialization format and offered QoS profiles.

The SQLite database stores message records using:

- id
- topic_id
- timestamp
- data

The topic_id references the corresponding record in the
topics table.

This separates message payloads from topic metadata.

## 4. Playback Data Flow

```mermaid
flowchart TD
    A["ros2 bag play"] --> B["play.py"]
    B --> C["rosbag2_py: _transport.cpp"]
    C --> D["rosbag2_transport::Player"]
    D --> E["rosbag2_cpp::Reader"]
    E --> F["SequentialReader"]
    F --> G["SqliteStorage"]
    G --> H["Timestamp-ordered messages"]
    H --> I["Player scheduling queue"]
    I --> J["Generic ROS publisher"]
    J --> K["ROS topic subscribers"]
```

For the SQLite backend, messages are retrieved using:

```sql
ORDER BY messages.timestamp, messages.id;
```

The Player schedules publication based on the stored
message timestamps.

The original bag timestamp controls playback scheduling.
When another recorder receives the replayed message,
that recorder assigns its own recording timestamp.

Therefore, the original and replayed bags may have different
absolute timestamps even when their payloads and relative
timing are preserved.

The database row insertion order is not necessarily the
same as timestamp order.

## 5. Targeted Source Compilation

The following packages were compiled from source:

- rosbag2_test_common
- rosbag2_storage
- rosbag2_storage_default_plugins

Build the development image from the project root:

```bash
sudo docker build \
  -t nova-rosbag2-dev \
  -f docker/Dockerfile.rosbag-study .
```

The nova-turtlesim-bags base image must already be available.

Prepare the isolated source workspace:

```bash
mkdir -p ~/projects/nova-rosbag2-study/src

git clone --depth 1 --branch 0.15.17 \
  https://github.com/ros2/rosbag2.git \
  ~/projects/nova-rosbag2-study/src/rosbag2
```

From the project root, start the development container:

```bash
sudo docker run --rm -it --init \
  --user "$(id -u):$(id -g)" \
  -e HOME=/tmp \
  -e CMAKE_BUILD_PARALLEL_LEVEL=2 \
  -v "$HOME/projects/nova-rosbag2-study:/study" \
  -v "$PWD/results/rosbag_source_study:/evidence" \
  -w /study \
  nova-rosbag2-dev \
  bash -c 'source /opt/ros/humble/setup.bash; exec bash --norc'
```

Build inside the container:

```bash
colcon build \
  --packages-select \
    rosbag2_test_common \
    rosbag2_storage \
    rosbag2_storage_default_plugins \
  --executor sequential \
  --event-handlers console_direct+ \
  --cmake-args \
    -DBUILD_TESTING=ON \
    -DCMAKE_BUILD_TYPE=RelWithDebInfo
```

Observed result:

```text
Summary: 3 packages finished [26.8s]
Build exit code: 0
```

The installed Humble sqlite3_vendor package was reused
as an underlay dependency.

After sourcing install/local_setup.bash, the package
prefixes pointed to the newly built /study/install
workspace.

## 6. Official SQLite Storage Tests

The selected upstream CTest target was test_sqlite_storage.

Run:

```bash
source install/local_setup.bash

ctest --test-dir build/rosbag2_storage_default_plugins \
  -R '^test_sqlite_storage$' -V
```

Observed results:

- CTest targets executed: 1
- GoogleTest test suites: 2
- Individual test cases: 21
- Passed: 21
- Failed: 0
- CTest execution time: 0.16 seconds
- Exit code: 0

### Assertion Analysis

The string-message storage test checks that three messages
are retrieved and that their deserialized payloads,
timestamps and topic names match the original inputs.

The timestamp-order test checks that the first retrieved
message has timestamp 2, the second has timestamp 6,
and no additional messages remain.

The metadata test checks the storage identifier, message
count and recording duration, among other fields.

These tests verify core SQLite storage behavior and support
the source-level explanation of recording and playback.

## 7. Relationship to Previous Experiments

The source study provides an explanation for why message
insertion order and timestamp-based playback order can
differ.

The three successful recording and replay trials from
STEP 1 preserve per-topic payload order and satisfy the
configured timing thresholds.

However, the root cause of the earlier timestamp
regressions has not been conclusively established.

Passing the selected storage tests does not prove that
all rosbag2 components are free of timing or ordering issues.

## 8. Evidence

See [rosbag_source_study results](../results/rosbag_source_study/).

The evidence directory contains environment information,
source version records, source traces, build logs,
test logs and the GoogleTest XML report.

Upstream source excerpts are attributed to the ROS 2
rosbag2 project under its Apache-2.0 license.

## 9. Conclusion

This study completed a source-level investigation of the
rosbag2 recording and playback pipelines, together with a
targeted source build of the Humble storage layer.

Three storage-related and supporting packages were built:

- rosbag2_test_common
- rosbag2_storage
- rosbag2_storage_default_plugins

All 21 test cases in the selected upstream SQLite storage
test target passed.

The rosbag2_cpp and rosbag2_transport components were
examined at the source-code level but were not rebuilt
or independently tested in this study.

The results validate the selected SQLite storage behavior
within the scope of the executed tests. They do not establish
end-to-end timing correctness for the entire rosbag2 system.

The root cause of the earlier timestamp regressions remains
unconfirmed.

STEP 3 targeted storage-layer validation: PASS.