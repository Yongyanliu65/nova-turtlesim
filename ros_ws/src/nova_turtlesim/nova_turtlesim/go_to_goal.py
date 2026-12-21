
import math

import rclpy
from rclpy.node import Node
from geometry_msgs.msg import Twist
from turtlesim.msg import Pose


class GoToGoal(Node):
    def __init__(self):
        super().__init__('go_to_goal')

        self.goal_x = 8.0
        self.goal_y = 8.0
        self.pose = None
        self.reached = False

        self.publisher = self.create_publisher(
            Twist, '/turtle1/cmd_vel', 10
        )

        self.subscriber = self.create_subscription(
            Pose,
            '/turtle1/pose',
            self.pose_callback,
            10
        )

        self.timer = self.create_timer(0.1, self.control)

        self.get_logger().info(
            f'Moving to ({self.goal_x}, {self.goal_y})'
        )

    def pose_callback(self, msg):
        self.pose = msg

    def control(self):
        if self.pose is None:
            return

        dx = self.goal_x - self.pose.x
        dy = self.goal_y - self.pose.y

        distance = math.hypot(dx, dy)
        target_angle = math.atan2(dy, dx)

        angle_error = math.atan2(
            math.sin(target_angle - self.pose.theta),
            math.cos(target_angle - self.pose.theta)
        )

        cmd = Twist()

        if distance < 0.15:
            self.publisher.publish(cmd)

            if not self.reached:
                self.get_logger().info('Goal reached!')
                self.reached = True
            return

        self.reached = False

        cmd.angular.z = max(
            -2.0, min(2.0, 4.0 * angle_error)
        )

        if abs(angle_error) < 0.25:
            cmd.linear.x = min(1.5, 1.2 * distance)
        else:
            cmd.linear.x = 0.0

        self.publisher.publish(cmd)


def main():
    rclpy.init()
    node = GoToGoal()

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
