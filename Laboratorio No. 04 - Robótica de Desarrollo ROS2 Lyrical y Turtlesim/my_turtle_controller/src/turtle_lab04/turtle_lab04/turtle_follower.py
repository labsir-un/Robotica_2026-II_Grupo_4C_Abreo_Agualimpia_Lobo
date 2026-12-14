#!/usr/bin/env python3
import math

import rclpy
from rclpy.node import Node
from geometry_msgs.msg import Twist
from turtlesim_msgs.msg import Pose
from turtlesim_msgs.srv import Spawn


class TurtleFollower(Node):
    """Nodo seguidor: crea turtle2 y sigue progresivamente a turtle1."""

    def __init__(self):
        super().__init__('turtle_follower')

        self.leader_pose = None
        self.follower_pose = None
        self.spawning = False

        # Suscripciones a las posiciones de turtle1 (lider) y turtle2 (seguidor)
        self.create_subscription(Pose, '/turtle1/pose', self.leader_pose_callback, 10)
        self.create_subscription(Pose, '/turtle2/pose', self.follower_pose_callback, 10)

        # Publicador de velocidades para turtle2
        self.cmd_vel_pub_ = self.create_publisher(Twist, '/turtle2/cmd_vel', 10)

        # Cliente del servicio /spawn para generar turtle2
        self.spawn_client_ = self.create_client(Spawn, '/spawn')
        self.spawn_second_turtle()

        # Lazo de control proporcional a 20 Hz (cada 0.05 s)
        self.control_timer_ = self.create_timer(0.05, self.follow_leader)
        self.watchdog_timer_ = self.create_timer(1.0, self.check_turtle2_alive)

    def spawn_second_turtle(self):
        if self.spawning:
            return
        self.spawning = True
        self.get_logger().info('Esperando servicio /spawn para crear turtle2...')
        while not self.spawn_client_.wait_for_service(timeout_sec=1.0):
            if not rclpy.ok():
                return

        request = Spawn.Request()
        request.x = 2.0
        request.y = 2.0
        request.theta = 0.0
        request.name = 'turtle2'

        future = self.spawn_client_.call_async(request)
        future.add_done_callback(self._on_spawn_response)

    def _on_spawn_response(self, future):
        self.spawning = False
        try:
            response = future.result()
            self.get_logger().info(f'Tortuga seguidora creada: {response.name}')
        except Exception as exc:
            self.get_logger().warn(f'No se pudo crear turtle2 (quizas ya existe): {exc}')


    def check_turtle2_alive(self):
        topics = [name for name, _ in self.get_topic_names_and_types()]
        if '/turtle2/pose' not in topics and not self.spawning:
            self.follower_pose = None
            self.spawn_second_turtle()

    def leader_pose_callback(self, msg: Pose):
        self.leader_pose = msg

    def follower_pose_callback(self, msg: Pose):
        self.follower_pose = msg

    def follow_leader(self):
        if self.leader_pose is None or self.follower_pose is None:
            return

        # Diferencia de posicion entre lider y seguidor
        dx = self.leader_pose.x - self.follower_pose.x
        dy = self.leader_pose.y - self.follower_pose.y
        distance = math.hypot(dx, dy)

        cmd = Twist()
        # Mantiene una distancia de seguridad de 0.65 unidades para no chocar
        if distance > 0.65:
            desired_angle = math.atan2(dy, dx)
            angle_error = math.atan2(
                math.sin(desired_angle - self.follower_pose.theta),
                math.cos(desired_angle - self.follower_pose.theta)
            )
            cmd.linear.x = min(1.8 * distance, 2.5)
            cmd.angular.z = 4.0 * angle_error
        else:
            cmd.linear.x = 0.0
            cmd.angular.z = 0.0

        self.cmd_vel_pub_.publish(cmd)


def main(args=None):
    rclpy.init(args=args)
    node = TurtleFollower()
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        node.cmd_vel_pub_.publish(Twist())
        node.destroy_node()
        rclpy.shutdown()


if __name__ == '__main__':
    main()
