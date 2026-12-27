#!/usr/bin/env python3

import json
import time

import rclpy
from rclpy.node import Node
from rclpy.clock import Clock, ClockType
from rclpy.qos import (
    QoSProfile,
    ReliabilityPolicy,
    DurabilityPolicy,
    HistoryPolicy,
)
from std_msgs.msg import String


class ClockProbePublisher(Node):

    def __init__(self):
        super().__init__("clock_probe_publisher")

        qos = QoSProfile(
            history=HistoryPolicy.KEEP_ALL,
            reliability=ReliabilityPolicy.RELIABLE,
            durability=DurabilityPolicy.VOLATILE,
        )

        self.publisher = self.create_publisher(
            String,
            "/clock_probe",
            qos,
        )

        self.sequence = 0
        self.start_mono = time.monotonic_ns()

        self.steady_clock = Clock(
            clock_type=ClockType.STEADY_TIME
        )

        self.timer = self.create_timer(
            0.02,
            self.publish_sample,
            clock=self.steady_clock,
        )

        self.get_logger().info(
            "Clock probe started at 50 Hz"
        )

    def publish_sample(self):
        mono = time.monotonic_ns()
        real = time.time_ns()

        sample = {
            "sequence_id": self.sequence,
            "realtime_ns": real,
            "monotonic_ns": mono,
            "elapsed_ns": mono - self.start_mono,
        }

        msg = String()
        msg.data = json.dumps(sample)

        self.publisher.publish(msg)

        self.sequence += 1

        if self.sequence % 250 == 0:
            self.get_logger().info(
                f"Published {self.sequence} messages"
            )


def main():
    rclpy.init()
    node = ClockProbePublisher()

    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        node.destroy_node()

        if rclpy.ok():
            rclpy.shutdown()


if __name__ == "__main__":
    main()
