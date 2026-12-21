
import rclpy
from rclpy.node import Node
from nova_turtlesim_interfaces.msg import ChaseMode


class ModeSwitcher(Node):
    def __init__(self):
        super().__init__('mode_switcher')

        self.publisher = self.create_publisher(
            ChaseMode,
            '/turtle2/chase_mode',
            10
        )

        self.mode = ChaseMode.CHASE
        self.elapsed = 0

        self.timer = self.create_timer(
            1.0, self.update_mode
        )

        self.get_logger().info('Mode: CHASE')
        self.publish_mode()

    def publish_mode(self):
        msg = ChaseMode()
        msg.mode = self.mode
        self.publisher.publish(msg)

    def update_mode(self):
        self.elapsed += 1

        if self.elapsed >= 10:
            self.elapsed = 0

            if self.mode == ChaseMode.CHASE:
                self.mode = ChaseMode.FLEE
                self.get_logger().info('Mode: FLEE')
            else:
                self.mode = ChaseMode.CHASE
                self.get_logger().info('Mode: CHASE')

        self.publish_mode()


def main():
    rclpy.init()
    node = ModeSwitcher()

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
