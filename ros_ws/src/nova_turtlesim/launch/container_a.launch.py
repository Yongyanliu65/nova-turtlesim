
from launch import LaunchDescription
from launch.actions import ExecuteProcess, TimerAction
from launch_ros.actions import Node


def generate_launch_description():
    turtlesim = Node(
        package='turtlesim',
        executable='turtlesim_node',
        name='turtlesim',
        output='screen'
    )

    mouse_controller = Node(
        package='nova_turtlesim',
        executable='mouse_controller',
        name='mouse_controller',
        output='screen'
    )

    spawn_turtle2 = TimerAction(
        period=2.0,
        actions=[
            ExecuteProcess(
                cmd=[
                    'ros2', 'service', 'call',
                    '/spawn',
                    'turtlesim/srv/Spawn',
                    '{x: 2.0, y: 2.0, theta: 0.0, name: turtle2}'
                ],
                output='screen'
            )
        ]
    )

    return LaunchDescription([
        turtlesim,
        mouse_controller,
        spawn_turtle2
    ])
