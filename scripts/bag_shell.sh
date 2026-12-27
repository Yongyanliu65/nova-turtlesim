#!/usr/bin/env bash
set -euo pipefail

PROJECT_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
DOMAIN="${1:-43}"

if [[ "$DOMAIN" != 42 && "$DOMAIN" != 43 ]]; then
    echo "Use domain 42 (live capture) or 43 (isolated replay)." >&2
    exit 2
fi

if docker info >/dev/null 2>&1; then
    DOCKER=(docker)
else
    DOCKER=(sudo docker)
fi

GUI=()

if [[ -n "${DISPLAY:-}" && -d /tmp/.X11-unix ]]; then
    GUI=(-e "DISPLAY=$DISPLAY"
         -e QT_X11_NO_MITSHM=1
         -v /tmp/.X11-unix:/tmp/.X11-unix:rw)
fi

exec "${DOCKER[@]}" run --rm -it --init \
    --network host --ipc host \
    --user "$(id -u):$(id -g)" \
    -e HOME=/tmp \
    -e USER="$(id -un)" \
    -e LOGNAME="$(id -un)" \
    -e ROS_DOMAIN_ID="$DOMAIN" \
    -e ROS_LOCALHOST_ONLY=0 \
    -e RMW_IMPLEMENTATION=rmw_fastrtps_cpp \
    -e FASTRTPS_DEFAULT_PROFILES_FILE=/data/config/fastdds_udp_only.xml \
    -v "$PROJECT_ROOT:/data" \
    -w /data \
    "${GUI[@]}" \
    nova-turtlesim-bags \
    bash -c 'source /opt/ros/humble/setup.bash; exec bash --norc'
