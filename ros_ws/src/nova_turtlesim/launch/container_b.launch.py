
from launch import LaunchDescription
from launch_ros.actions import Node


def generate_launch_description():
    turtle_chaser = Node(
        package='nova_turtlesim',
        executable='turtle_chaser',
        name='turtle_chaser',
        output='screen'
    )

    mode_switcher = Node(
        package='nova_turtlesim',
        executable='mode_switcher',
        name='mode_switcher',
        output='screen'
    )

    return LaunchDescription([
        turtle_chaser,
        mode_switcher
    ])
