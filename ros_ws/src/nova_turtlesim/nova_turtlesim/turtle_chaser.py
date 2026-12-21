
import math

import rclpy
from rclpy.node import Node
from geometry_msgs.msg import Twist
from turtlesim.msg import Pose
from nova_turtlesim_interfaces.msg import ChaseMode


class TurtleChaser(Node):
    def __init__(self):
        super().__init__('turtle_chaser')

        self.target_pose = None
        self.chaser_pose = None
        self.mode = ChaseMode.CHASE

        self.create_subscription(
            Pose, '/turtle1/pose',
            self.target_callback, 10
        )

        self.create_subscription(
            Pose, '/turtle2/pose',
            self.chaser_callback, 10
        )

        self.create_subscription(
            ChaseMode,
            '/turtle2/chase_mode',
            self.mode_callback, 10
        )

        self.publisher = self.create_publisher(
            Twist, '/turtle2/cmd_vel', 10
        )

        self.timer = self.create_timer(
            0.1, self.control
        )

        self.get_logger().info(
            'Turtle chaser started!'
        )

    def target_callback(self, msg):
        self.target_pose = msg

    def chaser_callback(self, msg):
        self.chaser_pose = msg

    def mode_callback(self, msg):
        if self.mode != msg.mode:
            self.mode = msg.mode

            if self.mode == ChaseMode.CHASE:
                self.get_logger().info('Switching to CHASE')
            else:
                self.get_logger().info('Switching to FLEE')

    def control(self):
        if self.target_pose is None or self.chaser_pose is None:
            return

        dx = self.target_pose.x - self.chaser_pose.x
        dy = self.target_pose.y - self.chaser_pose.y
        distance = math.hypot(dx, dy)

        cmd = Twist()

        if self.mode == ChaseMode.CHASE:
            # Stop chasing when sufficiently close.
            if distance < 0.5:
                self.publisher.publish(cmd)
                return

            target_angle = math.atan2(dy, dx)
            speed = min(1.8, 1.2 * (distance - 0.5))

        elif self.mode == ChaseMode.FLEE:
            # Stop fleeing when sufficiently far away.
            if distance > 4.0:
                self.publisher.publish(cmd)
                return

            # Reverse the direction: move away from turtle1.
            flee_x = -dx
            flee_y = -dy

            # Simple boundary avoidance.
            x = self.chaser_pose.x
            y = self.chaser_pose.y

            if x < 1.0:
                flee_x += 4.0 * (1.0 - x)
            elif x > 10.0:
                flee_x -= 4.0 * (x - 10.0)

            if y < 1.0:
                flee_y += 4.0 * (1.0 - y)
            elif y > 10.0:
                flee_y -= 4.0 * (y - 10.0)

            target_angle = math.atan2(flee_y, flee_x)
            speed = min(2.0, 1.2 * (4.0 - distance))

        else:
            self.publisher.publish(cmd)
            return

        angle_error = math.atan2(
            math.sin(target_angle - self.chaser_pose.theta),
            math.cos(target_angle - self.chaser_pose.theta)
        )

        cmd.angular.z = max(
            -2.5, min(2.5, 3.5 * angle_error)
        )

        if abs(angle_error) < 0.6:
            cmd.linear.x = max(0.0, speed)

        self.publisher.publish(cmd)


def main():
    rclpy.init()
    node = TurtleChaser()

    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        node.publisher.publish(Twist())
        node.destroy_node()
        if rclpy.ok():
            rclpy.shutdown()


if __name__ == '__main__':
    main()
