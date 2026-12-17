# Laboratorio No. 04 - Introducción a ROS 2 Lyrical Luth (Turtlesim)

**Universidad Nacional de Colombia**  
**Asignatura:** Robótica (2026-II)  
**Grupo 4C:** Sharon, Cristian y Fabian *(Lobo, Agualimpia, Abreo)*  
**Entorno:** Ubuntu 26.04 LTS · ROS 2 Lyrical Luth · Python 3 (rclpy)

---

## 1. Descripción General del Laboratorio

El objetivo de este laboratorio es diseñar, implementar y analizar una arquitectura de comunicación distribuida en **ROS 2 Lyrical Luth** mediante el simulador 2D turtlesim, aplicando los mecanismos fundamentales de **publicación/suscripción (tópicos)** y **cliente/servidor (servicios)** en Python (rclpy).

La solución desarrollada implementa un **sistema líder-seguidor** compuesto por dos tortugas:

1. **turtle1 (Líder):** Controlada desde terminal mediante un nodo propio (move_turtle.py) que gestiona desplazamiento manual por teclado, dibujo de figuras geométricas, trazado de las iniciales de nombres y apellidos del equipo, navegación autónoma con evasión de bordes y llamadas a servicios del simulador.  
2. **turtle2 (Seguidor):** Generada dinámicamente mediante el servicio /spawn por un segundo nodo propio (turtle_follower.py), el cual calcula en tiempo real la distancia euclidiana y el error angular respecto a turtle1 para seguirla progresivamente sin colisionar.

### Decisiones Técnicas y de Diseño

- **Lectura de teclado sin dependencias externas (termios + select):** Para cumplir la restricción de no utilizar turtle_teleop_key y garantizar compatibilidad total con Wayland en Ubuntu 26.04 sin permisos de superusuario, se implementó lectura directa de descriptores de entrada estándar en modo cbreak.  
- **Ejecución concurrente no bloqueante (threading.Event):** Las trayectorias automáticas (figuras, letras y evasión de bordes) se ejecutan en hilos secundarios independientes mientras rclpy.spin() corre en paralelo. Esto evita congelar el nodo y permite interrumpir cualquier rutina de inmediato al presionar **Q** o tomar control manual con las flechas.  
- **Adaptación a turtlesim_msgs de ROS 2 Lyrical Luth:** En ROS 2 Lyrical, las interfaces de mensajes y servicios de turtlesim residen en el paquete independiente turtlesim_msgs (Pose, SetPen, Spawn), por lo que el paquete declara explícitamente tanto turtlesim como turtlesim_msgs.  
- **Recuperación automática ante /reset (Watchdog):** Dado que el servicio /reset elimina a turtle2 del lienzo, el nodo seguidor incorpora un temporizador de supervisión a 1 Hz que detecta la ausencia de /turtle2/pose y vuelve a invocar /spawn automáticamente.

---

## 2. Estructura del Proyecto

```text
Laboratorio No. 04 - Robótica de Desarrollo ROS2 Lyrical y Turtlesim/
├── README.md                                     # Documentación principal, diagramas Mermaid y evidencias
└── my_turtle_controller/                         # Workspace de ROS 2
    ├── docs/
    │   └── images/                               # Capturas de ejecución, consola y rqt_graph
    └── src/
        └── turtle_lab04/                         # Paquete ament_python
            ├── package.xml                       # Dependencias (rclpy, geometry_msgs, turtlesim, turtlesim_msgs, std_srvs)
            ├── setup.py                          # Registro de ejecutables y archivos launch
            ├── launch/
            │   └── lab04.launch.py               # Lanza simultáneamente turtlesim_node y turtle_follower
            └── turtle_lab04/
                ├── __init__.py
                ├── move_turtle.py                # Nodo líder (/turtle_controller)
                └── turtle_follower.py            # Nodo seguidor (/turtle_follower)
