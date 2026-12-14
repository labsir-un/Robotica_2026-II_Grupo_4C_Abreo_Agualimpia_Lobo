#!/usr/bin/env python3
import math
import select
import sys
import termios
import threading
import time
import tty

import rclpy
from rclpy.node import Node
from geometry_msgs.msg import Twist
from std_srvs.srv import Empty
from turtlesim_msgs.msg import Pose
from turtlesim_msgs.srv import SetPen


class TurtleController(Node):
    """Controlador de turtle1: manual por teclado, figuras, letras y servicios."""

    def __init__(self):
        super().__init__('turtle_controller')

        # Publicador base de velocidad para turtle1 (heredado de la plantilla)
        self.publisher_ = self.create_publisher(
            Twist,
            '/turtle1/cmd_vel',
            10
        )

        # Suscriptor a la pose de turtle1 para control de bordes y orientacion
        self.pose_subscription_ = self.create_subscription(
            Pose,
            '/turtle1/pose',
            self.pose_callback,
            10
        )

        # Clientes de servicios de turtlesim
        self.reset_client_ = self.create_client(Empty, '/reset')
        self.pen_client_ = self.create_client(SetPen, '/turtle1/set_pen')

        self.current_pose = Pose()
        self.pen_active = True

        # Mecanismo no bloqueante para trayectorias automaticas
        self.stop_event = threading.Event()
        self.task_thread = None

        self.get_logger().info(
            'Nodo TurtleController listo.\n'
            '  Flechas      : Mover manualmente\n'
            '  s            : Dibujar cuadrado\n'
            '  t            : Dibujar triangulo equilatero\n'
            '  a            : Trayectoria autonoma sin salirse de bordes\n'
            '  r            : Reiniciar posicion (/reset)\n'
            '  p            : Activar/Desactivar lapiz (/turtle1/set_pen)\n'
            '  Shift+S o 1  : Letra S (Sharon)\n'
            '  c            : Letra C (Cristian)\n'
            '  f            : Letra F (Fabian)\n'
            '  q            : Detener movimiento inmediatamente\n'
            '  Ctrl+C       : Salir'
        )

    def pose_callback(self, msg: Pose):
        self.current_pose = msg

    # =========================================================================
    # METODOS BASE DE PUBLICACION Y CONTROL NO BLOQUEANTE
    # =========================================================================

    def publish_velocity(self, linear_x: float, angular_z: float):
        msg = Twist()
        msg.linear.x = float(linear_x)
        msg.angular.z = float(angular_z)
        self.publisher_.publish(msg)

    def stop_turtle(self):
        """Detiene cualquier rutina automatica en curso y frena a turtle1."""
        self.stop_event.set()
        self.publish_velocity(0.0, 0.0)
        self.get_logger().info('Tortuga detenida (Q).')

    def _run_async_task(self, func):
        """Lanza una rutina automatica en un hilo separado sin bloquear ROS 2."""
        self.stop_event.set()
        if self.task_thread is not None and self.task_thread.is_alive():
            self.task_thread.join(timeout=0.5)
        self.stop_event.clear()
        self.task_thread = threading.Thread(target=func, daemon=True)
        self.task_thread.start()

    def _move_for(self, linear_x: float, angular_z: float, duration: float) -> bool:
        """Publica velocidades durante 'duration' segundos permitiendo cancelacion."""
        start_time = time.time()
        while (time.time() - start_time) < duration:
            if self.stop_event.is_set() or not rclpy.ok():
                self.publish_velocity(0.0, 0.0)
                return False
            self.publish_velocity(linear_x, angular_z)
            time.sleep(0.04)
        self.publish_velocity(0.0, 0.0)
        return True

    def _move_distance(self, distance: float, speed: float = 2.0) -> bool:
        direction = 1.0 if distance >= 0 else -1.0
        return self._move_for(direction * speed, 0.0, abs(distance) / speed)

    def _rotate_degrees(self, degrees: float, angular_speed: float = 1.8) -> bool:
        radians = math.radians(degrees)
        direction = 1.0 if radians >= 0 else -1.0
        return self._move_for(0.0, direction * angular_speed, abs(radians) / angular_speed)

    def _align_to_angle(self, target_rad: float, max_speed: float = 2.2) -> bool:
        """Orienta a turtle1 hacia un angulo absoluto en radianes."""
        while rclpy.ok() and not self.stop_event.is_set():
            error = math.atan2(
                math.sin(target_rad - self.current_pose.theta),
                math.cos(target_rad - self.current_pose.theta)
            )
            if abs(error) < 0.03:
                break
            vel = max(min(2.5 * error, max_speed), -max_speed)
            if abs(vel) < 0.4:
                vel = 0.4 if error > 0 else -0.4
            self.publish_velocity(0.0, vel)
            time.sleep(0.02)
        self.publish_velocity(0.0, 0.0)
        return not self.stop_event.is_set()

    # =========================================================================
    # SERVICIOS (/reset y /turtle1/set_pen)
    # =========================================================================

    def reset_simulation(self):
        self.stop_turtle()
        if self.reset_client_.wait_for_service(timeout_sec=1.0):
            self.reset_client_.call_async(Empty.Request())
            self.get_logger().info('Simulacion reiniciada (/reset).')
        else:
            self.get_logger().warn('Servicio /reset no disponible.')

    def toggle_pen(self):
        self.pen_active = not self.pen_active
        if self.pen_client_.wait_for_service(timeout_sec=1.0):
            req = SetPen.Request()
            req.r = 255
            req.g = 255
            req.b = 255
            req.width = 3
            req.off = 0 if self.pen_active else 1
            self.pen_client_.call_async(req)
            estado = 'ACTIVADO' if self.pen_active else 'DESACTIVADO'
            self.get_logger().info(f'Lapiz {estado} (/turtle1/set_pen).')
        else:
            self.get_logger().warn('Servicio /turtle1/set_pen no disponible.')

    # =========================================================================
    # FIGURAS GEOMETRICAS Y TRAYECTORIA AUTONOMA (s, t, a)
    # =========================================================================

    def draw_square(self):
        """Tecla s: dibuja un cuadrado de 2.0 unidades de lado."""
        self.get_logger().info('Ejecutando cuadrado...')
        if not self._align_to_angle(0.0):
            return
        for _ in range(4):
            if not self._move_distance(2.0):
                return
            if not self._rotate_degrees(90.0):
                return
        self.get_logger().info('Cuadrado finalizado.')

    def draw_triangle(self):
        """Tecla t: dibuja un triangulo equilatero de 2.5 unidades de lado."""
        self.get_logger().info('Ejecutando triangulo equilatero...')
        if not self._align_to_angle(0.0):
            return
        for _ in range(3):
            if not self._move_distance(2.5):
                return
            if not self._rotate_degrees(120.0):
                return
        self.get_logger().info('Triangulo finalizado.')

    def auto_trajectory_safe(self):
        """Tecla a: recorrido autonomo evitando los limites [1.3, 9.7] de la ventana."""
        self.get_logger().info('Trayectoria autonoma activa (presiona Q para detener)...')
        min_bound, max_bound = 1.3, 9.7
        while rclpy.ok() and not self.stop_event.is_set():
            near_border = (
                self.current_pose.x < min_bound or self.current_pose.x > max_bound or
                self.current_pose.y < min_bound or self.current_pose.y > max_bound
            )
            if near_border:
                # Calcula el angulo hacia el centro del lienzo (5.54, 5.54)
                angle_center = math.atan2(5.54 - self.current_pose.y, 5.54 - self.current_pose.x)
                diff = math.atan2(
                    math.sin(angle_center - self.current_pose.theta),
                    math.cos(angle_center - self.current_pose.theta)
                )
                self.publish_velocity(0.4, 2.6 if diff >= 0 else -2.6)
            else:
                self.publish_velocity(2.0, 0.25)
            time.sleep(0.04)
        self.publish_velocity(0.0, 0.0)

    # =========================================================================
    # LETRAS DEL EQUIPO: S (Sharon), C (Cristian), F (Fabian)
    # =========================================================================

    def draw_letter_s(self):
        """Tecla Shift+S o 1: dibuja la letra S (Sharon) mediante dos arcos opuestos."""
        self.get_logger().info('Dibujando letra S (Sharon)...')
        # Arco superior mirando al oeste (pi rad), giro antihorario
        if not self._align_to_angle(math.pi):
            return
        if not self._move_for(0.9, 1.8, math.pi / 1.8):
            return
        # Arco inferior mirando al este (0 rad), giro horario
        if not self._move_for(0.9, -1.8, math.pi / 1.8):
            return
        self.get_logger().info('Letra S finalizada.')

    def draw_letter_c(self):
        """Tecla c: dibuja la letra C (Cristian) mediante un arco semicircular."""
        self.get_logger().info('Dibujando letra C (Cristian)...')
        if not self._align_to_angle(math.pi):
            return
        if not self._move_for(1.5, 1.5, math.pi / 1.5):
            return
        self.get_logger().info('Letra C finalizada.')

    def draw_letter_f(self):
        """Tecla f: dibuja la letra F (Fabian) con trazo vertical y dos barras."""
        self.get_logger().info('Dibujando letra F (Fabian)...')
        # Trazo vertical hacia arriba
        if not self._align_to_angle(math.pi / 2):
            return
        if not self._move_distance(2.0):
            return
        # Barra horizontal superior
        if not self._align_to_angle(0.0):
            return
        if not self._move_distance(1.2):
            return
        if not self._move_distance(-1.2):
            return
        # Bajar a la mitad y trazar barra media
        if not self._align_to_angle(-math.pi / 2):
            return
        if not self._move_distance(1.0):
            return
        if not self._align_to_angle(0.0):
            return
        if not self._move_distance(0.9):
            return
        self.get_logger().info('Letra F finalizada.')


    def draw_letter_l(self):
        """Tecla l: dibuja la letra L (Lobo)."""
        self.get_logger().info('Dibujando letra L (Lobo)...')
        if not self._align_to_angle(-math.pi / 2):
            return
        if not self._move_distance(2.0):
            return
        if not self._align_to_angle(0.0):
            return
        if not self._move_distance(1.3):
            return
        self.get_logger().info('Letra L finalizada.')

    def draw_letter_a(self):
        """Tecla Shift+A o 2: dibuja la letra A (Abreo / Agualimpia)."""
        self.get_logger().info('Dibujando letra A (Abreo / Agualimpia)...')
        if not self._align_to_angle(math.radians(70)):
            return
        if not self._move_distance(2.1):
            return
        if not self._align_to_angle(math.radians(-70)):
            return
        if not self._move_distance(2.1):
            return
        if not self._move_distance(-1.0):
            return
        if not self._align_to_angle(math.pi):
            return
        if not self._move_distance(0.75):
            return
        self.get_logger().info('Letra A finalizada.')

    # =========================================================================
    # DESPACHADOR DE TECLADO
    # =========================================================================

    def handle_key(self, key: str):
        if key == '\x1b[A':          # Flecha arriba
            self.stop_event.set()
            self.publish_velocity(2.0, 0.0)
        elif key == '\x1b[B':        # Flecha abajo
            self.stop_event.set()
            self.publish_velocity(-2.0, 0.0)
        elif key == '\x1b[D':        # Flecha izquierda
            self.stop_event.set()
            self.publish_velocity(0.0, 2.0)
        elif key == '\x1b[C':        # Flecha derecha
            self.stop_event.set()
            self.publish_velocity(0.0, -2.0)
        elif key == 's':             # Cuadrado
            self._run_async_task(self.draw_square)
        elif key in ('S', '1'):      # Letra S (Sharon)
            self._run_async_task(self.draw_letter_s)
        elif key.lower() == 'c':     # Letra C (Cristian)
            self._run_async_task(self.draw_letter_c)
        elif key.lower() == 'f':     # Letra F (Fabian)
            self._run_async_task(self.draw_letter_f)
        elif key.lower() == 't':     # Triangulo
            self._run_async_task(self.draw_triangle)
        elif key == 'a':             # Autonomo sin bordes
            self._run_async_task(self.auto_trajectory_safe)
        elif key in ('A', '2'):      # Letra A (Abreo / Agualimpia)
            self._run_async_task(self.draw_letter_a)
        elif key.lower() == 'l':     # Letra L (Lobo)
            self._run_async_task(self.draw_letter_l)
        elif key.lower() == 'r':     # Reiniciar
            self.reset_simulation()
        elif key.lower() == 'p':     # Lapiz ON/OFF
            self.toggle_pen()
        elif key.lower() == 'q':     # Detener
            self.stop_turtle()


def read_key(timeout: float = 0.1) -> str:
    """Lee una tecla individual o secuencia de escape de flechas sin bloquear."""
    ready, _, _ = select.select([sys.stdin], [], [], timeout)
    if not ready:
        return ''
    ch1 = sys.stdin.read(1)
    if ch1 == '\x1b':
        if select.select([sys.stdin], [], [], 0.01)[0]:
            ch2 = sys.stdin.read(1)
            ch3 = sys.stdin.read(1)
            return ch1 + ch2 + ch3
    return ch1


def main(args=None):
    rclpy.init(args=args)
    node = TurtleController()

    # Hilo secundario para procesar callbacks de suscripciones y servicios
    spin_thread = threading.Thread(target=rclpy.spin, args=(node,), daemon=True)
    spin_thread.start()

    old_terminal_settings = termios.tcgetattr(sys.stdin)
    try:
        tty.setcbreak(sys.stdin.fileno())
        while rclpy.ok():
            key = read_key()
            if key == '\x03':  # Ctrl+C
                break
            if key:
                node.handle_key(key)
    except Exception as exc:
        node.get_logger().error(f'Error en lectura de teclado: {exc}')
    finally:
        termios.tcsetattr(sys.stdin, termios.TCSADRAIN, old_terminal_settings)
        node.stop_turtle()
        node.destroy_node()
        rclpy.shutdown()


if __name__ == '__main__':
    main()
