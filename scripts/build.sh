
#!/usr/bin/env bash
set -euo pipefail

PROJECT_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$PROJECT_ROOT"

# Use sudo only when the current user cannot access Docker.
if docker info >/dev/null 2>&1; then
    DOCKER=(docker)
else
    DOCKER=(sudo docker)
fi

echo "=== Step 1: Building ROS 2 Humble from source ==="
"${DOCKER[@]}" build \
    -t nova-humble-ros \
    -f docker/Dockerfile .

echo "=== Step 2: Building runtime image ==="
"${DOCKER[@]}" build \
    -t nova-turtlesim-runtime \
    -f docker/Dockerfile.runtime .

echo "=== Step 3: Building custom ROS packages ==="
"${DOCKER[@]}" run --rm \
    --user "$(id -u):$(id -g)" \
    -e USER="$(id -un)" \
    -e LOGNAME="$(id -un)" \
    -e HOME=/tmp \
    -v "$PROJECT_ROOT/ros_ws:/workspace" \
    -w /workspace \
    nova-humble-ros \
    bash -lc '
      source /opt/ros2_humble/install/local_setup.bash
      colcon build \
        --packages-up-to nova_turtlesim \
        --parallel-workers 2 \
        --event-handlers console_direct+
    '

echo "=== Build completed successfully! ==="
