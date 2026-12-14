import os
from glob import glob
from setuptools import find_packages, setup

package_name = 'turtle_lab04'

setup(
    name=package_name,
    version='0.0.1',
    packages=find_packages(exclude=['test']),
    data_files=[
        ('share/ament_index/resource_index/packages', ['resource/' + package_name]),
        ('share/' + package_name, ['package.xml']),
        (os.path.join('share', package_name, 'launch'), glob('launch/*.launch.py')),
    ],
    install_requires=['setuptools'],
    zip_safe=True,
    maintainer='Sharon, Cristian y Fabian',
    maintainer_email='equipo@unal.edu.co',
    description='Laboratorio 04 ROS 2 Lyrical Luth - Turtlesim Lider-Seguidor',
    license='MIT',
    tests_require=['pytest'],
    entry_points={
        'console_scripts': [
            'move_turtle = turtle_lab04.move_turtle:main',
            'turtle_follower = turtle_lab04.turtle_follower:main',
        ],
    },
)
