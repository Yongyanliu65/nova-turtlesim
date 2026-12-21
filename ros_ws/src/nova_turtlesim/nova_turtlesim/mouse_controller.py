
import math

import rclpy
from rclpy.node import Node
from geometry_msgs.msg import Twist
from turtlesim.msg import Pose
from Xlib import display, error


class MouseController(Node):
    def __init__(self):
        super().__init__('mouse_controller')

        self.pose = None
        self.xdisplay = display.Display()
        self.root = self.xdisplay.screen().root

        self.publisher = self.create_publisher(
            Twist, '/turtle1/cmd_vel', 10
        )

        self.create_subscription(
            Pose, '/turtle1/pose',
            self.pose_callback, 10
        )

        self.timer = self.create_timer(
            0.1, self.control
        )

        self.get_logger().info(
            'Mouse controller started! Move your cursor into TurtleSim.'
        )

    def pose_callback(self, msg):
        self.pose = msg

    def get_mouse_goal(self):
        try:
            
            # Convert an X11 window ID into a Window object.
            def to_window(value):
                if not value:
                    return None
                if isinstance(value, int):
                    return self.xdisplay.create_resource_object(
                        'window', value
                    )
                return value

            window = to_window(
                self.root.query_pointer().child
            )

            if window is None:
                return None

            # Find the deepest window beneath the pointer.
            for _ in range(10):
                child = to_window(
                    window.query_pointer().child
                )

                if child is None or child.id == window.id:
                    break

                window = child


            # Walk up its parents to identify TurtleSim.
            ancestors = []
            for _ in range(15):
                if window is None or window.id == self.root.id:
                    break
                ancestors.append(window)
                window = window.query_tree().parent

            if not any(
                'turtlesim' in str(w.get_wm_name() or '').lower()
                for w in ancestors
            ):
                return None

            # Select the X11 window closest to the 500x500 canvas.
            candidates = []
            for w in ancestors:
                g = w.get_geometry()
                if g.width >= 350 and g.height >= 350:
                    score = abs(g.width - 500) + abs(g.height - 500)
                    candidates.append((score, w, g))

            if not candidates:
                return None

            _, canvas, geometry = min(
                candidates, key=lambda item: item[0]
            )

            pointer = canvas.query_pointer()
            px, py = pointer.win_x, pointer.win_y

            width = geometry.width
            height = geometry.height

            if not (0 <= px < width and 0 <= py < height):
                return None

            # X11: origin top-left, y increases downward.
            # TurtleSim: origin bottom-left, y increases upward.
            world_x = 11.09 * px / width
            world_y = 11.09 * (1.0 - py / height)

            return (
                max(0.3, min(10.7, world_x)),
                max(0.3, min(10.7, world_y))
            )

        except error.XError:
            return None

    def control(self):
        if self.pose is None:
            return

        goal = self.get_mouse_goal()
        cmd = Twist()

        # Stop when the pointer is outside TurtleSim.
        if goal is None:
            self.publisher.publish(cmd)
            return

        goal_x, goal_y = goal

        dx = goal_x - self.pose.x
        dy = goal_y - self.pose.y

        distance = math.hypot(dx, dy)

        if distance < 0.2:
            self.publisher.publish(cmd)
            return

        target_angle = math.atan2(dy, dx)

        angle_error = math.atan2(
            math.sin(target_angle - self.pose.theta),
            math.cos(target_angle - self.pose.theta)
        )

        cmd.angular.z = max(
            -3.0, min(3.0, 4.0 * angle_error)
        )

        # Rotate toward target before moving forward.
        if abs(angle_error) < 0.5:
            cmd.linear.x = min(2.5, 1.5 * distance)

        self.publisher.publish(cmd)


def main():
    rclpy.init()
    node = MouseController()

    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        node.publisher.publish(Twist())
        node.xdisplay.close()
        node.destroy_node()
        if rclpy.ok():
            rclpy.shutdown()


if __name__ == '__main__':
    main()
