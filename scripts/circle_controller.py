
import rclpy
from rclpy.node import Node
from geometry_msgs.msg import Twist


class CircleController(Node):
    def __init__(self):
        super().__init__('circle_controller')

        self.publisher = self.create_publisher(
            Twist,
            '/turtle1/cmd_vel',
            10
        )

        self.timer = self.create_timer(
            0.1,
            self.move_turtle
        )

        self.get_logger().info('Circle controller started!')

    def move_turtle(self):
        msg = Twist()

        msg.linear.x = 1.5
        msg.angular.z = 0.7

        self.publisher.publish(msg)


def main():
    rclpy.init()
    node = CircleController()

    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        node.destroy_node()
        if rclpy.ok():
            rclpy.shutdown()


if __name__ == '__main__':
    main()
