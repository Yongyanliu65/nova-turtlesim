FROM ubuntu:jammy

ENV DEBIAN_FRONTEND=noninteractive

RUN apt-get update && apt-get install -y \
    locales \
    ca-certificates \
    curl \
    git \
    build-essential \
    python3 \
    python3-pip \
    && locale-gen en_US.UTF-8 \
    && rm -rf /var/lib/apt/lists/*

ENV LANG=en_US.UTF-8
ENV LC_ALL=en_US.UTF-8

WORKDIR /opt/ros2_humble

# Enable Ubuntu Universe and ROS 2 package repository
RUN apt-get update && apt-get install -y \
    software-properties-common gnupg \
    && add-apt-repository -y universe \
    && curl -fsSL \
       https://raw.githubusercontent.com/ros/rosdistro/master/ros.key \
       -o /usr/share/keyrings/ros-archive-keyring.gpg \
    && echo "deb [arch=$(dpkg --print-architecture) signed-by=/usr/share/keyrings/ros-archive-keyring.gpg] http://packages.ros.org/ros2/ubuntu jammy main" \
       > /etc/apt/sources.list.d/ros2.list \
    && apt-get update \
    && apt-get install -y \
       ros-dev-tools \
       python3-flake8-docstrings \
       python3-pytest-cov \
    && rm -rf /var/lib/apt/lists/*

# Download ROS 2 Humble source repositories
RUN mkdir -p src && \
    vcs import --input \
    https://raw.githubusercontent.com/ros2/ros2/humble/ros2.repos \
    src

# Install dependencies required to build ROS 2 from source
RUN rosdep init \
    && rosdep update \
    && apt-get update \
    && rosdep install \
       --from-paths src \
       --ignore-src \
       --rosdistro humble \
       -y \
       --skip-keys "fastcdr rti-connext-dds-6.0.1 urdfdom_headers" \
    && rm -rf /var/lib/apt/lists/*

# Limit compiler parallelism for WSL memory
ENV CMAKE_BUILD_PARALLEL_LEVEL=2
ENV MAKEFLAGS=-j2

# Build ROS 2 Humble and Turtlesim from source
RUN cd /opt/ros2_humble && \
    colcon build \
      --parallel-workers 2 \
      --packages-up-to \
        turtlesim \
        rclpy \
        ros2cli \
        ros2run \
        ros2topic \
        ros2node \
        ros2service \
        ros2launch \
        ros2pkg \
        ros2interface \
        rosidl_default_generators \
        demo_nodes_cpp \
        demo_nodes_py \
      --cmake-args -DBUILD_TESTING=OFF