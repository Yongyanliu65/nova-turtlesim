from glob import glob

from setuptools import find_packages, setup

package_name = 'nova_turtlesim'

setup(
    name=package_name,
    version='0.0.0',
    packages=find_packages(exclude=['test']),
        data_files=[
        (
            'share/ament_index/resource_index/packages',
            ['resource/' + package_name]
        ),
        ('share/' + package_name, ['package.xml']),
        (
            'share/' + package_name + '/launch',
            glob('launch/*.launch.py')
        ),
    ],
    install_requires=['setuptools'],
    zip_safe=True,
    maintainer='Yongyan Liu',
    maintainer_email='liut19707@gmail.com',
    description='ROS 2 Humble dual-container Turtlesim chase-and-flee project',
    license='MIT',
    extras_require={
        'test': [
            'pytest',
        ],
    },
                        entry_points={
        'console_scripts': [
            'circle_controller = nova_turtlesim.circle_controller:main',
            'go_to_goal = nova_turtlesim.go_to_goal:main',
            'turtle_chaser = nova_turtlesim.turtle_chaser:main',
            'mode_switcher = nova_turtlesim.mode_switcher:main',
            'mouse_controller = nova_turtlesim.mouse_controller:main',
        ],
    },
)