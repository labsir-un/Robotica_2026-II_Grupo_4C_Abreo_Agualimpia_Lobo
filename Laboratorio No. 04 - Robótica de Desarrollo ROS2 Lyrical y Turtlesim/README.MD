# Laboratorio No. 04 \- Introducción a ROS 2 Lyrical Luth (Turtlesim)

**Universidad Nacional de Colombia**  
**Asignatura:** Robótica (2026-II)  
**Grupo 4C:** Sharon, Cristian y Fabian *(Lobo, Agualimpia, Abreo)*  
**Entorno:** Ubuntu 26.04 LTS · ROS 2 Lyrical Luth · Python 3 (`rclpy`)

---

## 1\. Descripción General del Laboratorio

El objetivo de este laboratorio es diseñar, implementar y analizar una arquitectura de comunicación distribuida en **ROS 2 Lyrical Luth** mediante el simulador 2D `turtlesim`, aplicando los mecanismos fundamentales de **publicación/suscripción (tópicos)** y **cliente/servidor (servicios)** en Python (`rclpy`).

La solución desarrollada implementa un **sistema líder-seguidor** compuesto por dos tortugas:

1. **`turtle1` (Líder):** Controlada desde terminal mediante un nodo propio (`move_turtle.py`) que gestiona desplazamiento manual por teclado, dibujo de figuras geométricas, trazado de las iniciales de nombres y apellidos del equipo, navegación autónoma con evasión de bordes y llamadas a servicios del simulador.  
2. **`turtle2` (Seguidor):** Generada dinámicamente mediante el servicio `/spawn` por un segundo nodo propio (`turtle_follower.py`), el cual calcula en tiempo real la distancia euclidiana y el error angular respecto a `turtle1` para seguirla progresivamente sin colisionar.

### Decisiones Técnicas y de Diseño

* **Lectura de teclado sin dependencias externas (`termios` \+ `select`):** Para cumplir la restricción de no utilizar `turtle_teleop_key` y garantizar compatibilidad total con Wayland en Ubuntu 26.04 sin permisos de superusuario, se implementó lectura directa de descriptores de entrada estándar en modo `cbreak`.  
* **Ejecución concurrente no bloqueante (`threading.Event`):** Las trayectorias automáticas (figuras, letras y evasión de bordes) se ejecutan en hilos secundarios independientes mientras `rclpy.spin()` corre en paralelo. Esto evita congelar el nodo y permite interrumpir cualquier rutina de inmediato al presionar `Q` o tomar control manual con las flechas.  
* **Adaptación a `turtlesim_msgs` de ROS 2 Lyrical Luth:** En ROS 2 Lyrical, las interfaces de mensajes y servicios de `turtlesim` residen en el paquete independiente `turtlesim_msgs` (`Pose`, `SetPen`, `Spawn`), por lo que el paquete declara explícitamente tanto `turtlesim` como `turtlesim_msgs`.  
* **Recuperación automática ante `/reset` (Watchdog):** Dado que el servicio `/reset` elimina a `turtle2` del lienzo, el nodo seguidor incorpora un temporizador de supervisión a `1 Hz` que detecta la ausencia de `/turtle2/pose` y vuelve a invocar `/spawn` automáticamente.

---

## 2\. Estructura del Proyecto

```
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
```

---

## 3\. Explicación de las Funcionalidades Implementadas

### 3.1 Control Manual de la Tortuga (`move_turtle.py`)

El nodo `/turtle_controller` (clase `TurtleController`) publica mensajes de tipo `geometry_msgs/msg/Twist` en el tópico `/turtle1/cmd_vel` a partir de las secuencias de escape detectadas en teclado:

| Tecla | Acción | Velocidad Lineal (`linear.x`) | Velocidad Angular (`angular.z`) |
| :---: | :---- | :---: | :---: |
| `↑` | Avanzar hacia adelante | `+2.0` | `0.0` |
| `↓` | Retroceder | `-2.0` | `0.0` |
| `←` | Girar a la izquierda (antihorario) | `0.0` | `+2.0` |
| `→` | Girar a la derecha (horario) | `0.0` | `-2.0` |

### 3.2 Acciones Complementarias y Trayectorias Automáticas

Cada acción está encapsulada en métodos modulares independientes dentro de `TurtleController`:

| Tecla | Método | Descripción del comportamiento |
| :---: | :---- | :---- |
| **`s`** | `draw_square()` | Orienta a `turtle1` a `0 rad` y traza un cuadrado de `2.0` unidades de lado mediante 4 avances rectos y 4 giros de `90°`. |
| **`t`** | `draw_triangle()` | Orienta a `turtle1` y traza un triángulo equilátero de `2.5` unidades de lado mediante 3 avances y 3 giros externos de `120°`. |
| **`a`** | `auto_trajectory_safe()` | Desplaza a `turtle1` de forma continua mientras monitorea `/turtle1/pose`. Si alguna coordenada sale de la zona segura `[1.3, 9.7]`, calcula el ángulo hacia el centro del lienzo `(5.54, 5.54)` y gira antes de tocar los bordes. |
| **`r`** | `reset_simulation()` | Detiene el movimiento actual e invoca de forma asíncrona el servicio `/reset` (`std_srvs/srv/Empty`). |
| **`p`** | `toggle_pen()` | Alterna el estado del trazo invocando el servicio `/turtle1/set_pen` (`turtlesim_msgs/srv/SetPen`) modificando el campo `off` (`0` encendido, `1` apagado). |
| **`q`** | `stop_turtle()` | Activa `stop_event` para abortar cualquier hilo automático en curso y publica velocidades `(0.0, 0.0)` inmediatamente. |

### 3.3 Dibujo Automático de Letras Personalizadas (Nombres y Apellidos)

A partir de los nombres y apellidos de los integrantes (**Sharon, Cristian y Fabian** — **Abreo, Agualimpia, Lobo**), se implementaron rutinas de trazado vectorial y de arcos apoyadas en retroalimentación angular de `/turtle1/pose`:

| Tecla | Inicial | Integrante | Método | Estrategia geométrica |
| :---: | :---: | :---- | :---- | :---- |
| **`Shift + S`** o **`1`** | **S** | **S**haron | `draw_letter_s()` | Dos arcos semicirculares consecutivos de curvatura opuesta *(asignada a `Shift+S`/`1` para no colisionar con `s` minúscula del cuadrado)*. |
| **`c`** | **C** | **C**ristian | `draw_letter_c()` | Alineación hacia el oeste ($\pi\text{ rad}$) seguida de un arco semicircular abierto a la derecha. |
| **`f`** | **F** | **F**abian | `draw_letter_f()` | Trazo vertical ascendente de `2.0` unidades con dos barras horizontales hacia la derecha (`1.2` y `0.9` unidades). |
| **`Shift + A`** o **`2`** | **A** | **A**breo / **A**gualimpia | `draw_letter_a()` | Dos segmentos inclinados a $+70°$ y $-70°$ con retorno a media altura para trazar la barra horizontal central *(asignada a `Shift+A`/`2` para preservar `a` minúscula en el modo autónomo)*. |
| **`l`** | **L** | **L**obo | `draw_letter_l()` | Trazo vertical descendente de `2.0` unidades seguido de una base horizontal de `1.3` unidades hacia la derecha. |

### 3.4 Sistema Líder-Seguidor con Dos Tortugas (`turtle_follower.py`)

El nodo `/turtle_follower` (clase `TurtleFollower`) implementa la persecución autónoma de `turtle2` hacia `turtle1`:

1. **Creación de `turtle2`:** Al iniciar, solicita el servicio `/spawn` (`turtlesim_msgs/srv/Spawn`) ubicando a `turtle2` en `(x=2.0, y=2.0, theta=0.0)`.  
2. **Lectura de poses:** Se suscribe simultáneamente a `/turtle1/pose` y `/turtle2/pose`.  
3. **Control proporcional (`20 Hz`):** Calcula la distancia euclidiana $d=\sqrt{({x}_{1}-{x}_{2}{)}^{2}+({y}_{1}-{y}_{2}{)}^{2}}$ y el error angular normalizado $e_\theta = \text{atan2}(\sin(\theta_d - \theta_2), \cos(\theta_d - \theta_2))$, donde $\theta_d = \text{atan2}(y_1 - y_2, x_1 - x_2)$. Si $d>0.65$, publica $v=\min\limits_{}(1.8d,2.5)$ y $\omega =4.0{e}_{\theta }$ en `/turtle2/cmd_vel`; al alcanzar el radio de seguridad ($d\leq 0.65$), detiene a `turtle2`.

---

## 4\. Arquitectura de Nodos, Tópicos y Servicios

| Categoría | Nombre | Tipo / Interfaz | Rol en la arquitectura |
| :---- | :---- | :---- | :---- |
| **Nodo** | `/turtlesim` | `turtlesim/turtlesim_node` | Simulador 2D; recibe velocidades, actualiza cinemática y expone servicios. |
| **Nodo** | `/turtle_controller` | `turtle_lab04/move_turtle` | Controlador líder de `turtle1` (teclado, figuras, iniciales y servicios). |
| **Nodo** | `/turtle_follower` | `turtle_lab04/turtle_follower` | Controlador seguidor de `turtle2` (spawn, watchdog y control proporcional). |
| **Tópico** | `/turtle1/cmd_vel` | `geometry_msgs/msg/Twist` | Comandos de velocidad lineal y angular para `turtle1`. |
| **Tópico** | `/turtle2/cmd_vel` | `geometry_msgs/msg/Twist` | Comandos de velocidad lineal y angular para `turtle2`. |
| **Tópico** | `/turtle1/pose` | `turtlesim_msgs/msg/Pose` | Posición $(x,y)$, orientación $\theta$ y velocidades de `turtle1`. |
| **Tópico** | `/turtle2/pose` | `turtlesim_msgs/msg/Pose` | Posición $(x,y)$, orientación $\theta$ y velocidades de `turtle2`. |
| **Servicio** | `/spawn` | `turtlesim_msgs/srv/Spawn` | Crea `turtle2` en el simulador (invocado por `/turtle_follower`). |
| **Servicio** | `/reset` | `std_srvs/srv/Empty` | Reinicia el lienzo y las posiciones (invocado por `/turtle_controller`). |
| **Servicio** | `/turtle1/set_pen` | `turtlesim_msgs/srv/SetPen` | Activa o desactiva el rastro de dibujo de `turtle1`. |

### Diagrama de Arquitectura ROS 2

```mermaid
flowchart LR
    subgraph Leyenda["Leyenda"]
        direction TB
        L1["Nodo ROS 2"]:::nodo
        L2["Tópico ROS 2"]:::topico
        L3["Servicio ROS 2"]:::servicio
        L4["Archivo Launch"]:::launcher
    end

    subgraph NodosPropios["Nodos Propios - Paquete turtle_lab04"]
        direction TB
        L0["lab04.launch.py"]:::launcher
        N1["/turtle_controller<br/>(move_turtle.py)"]:::nodo
        N2["/turtle_follower<br/>(turtle_follower.py)"]:::nodo
    end

    subgraph CapaROS["Capa de Comunicación ROS 2"]
        direction TB
        T1["/turtle1/cmd_vel<br/>geometry_msgs/msg/Twist"]:::topico
        T2["/turtle1/pose<br/>turtlesim_msgs/msg/Pose"]:::topico
        T3["/turtle2/pose<br/>turtlesim_msgs/msg/Pose"]:::topico
        T4["/turtle2/cmd_vel<br/>geometry_msgs/msg/Twist"]:::topico
        S1["/reset<br/>std_srvs/srv/Empty"]:::servicio
        S2["/turtle1/set_pen<br/>turtlesim_msgs/srv/SetPen"]:::servicio
        S3["/spawn<br/>turtlesim_msgs/srv/Spawn"]:::servicio
    end

    subgraph Simulador["Simulador 2D"]
        direction TB
        N3["/turtlesim<br/>(turtlesim_node)"]:::nodo
    end

    L0 -. "inicia" .-> N2
    L0 -. "inicia" .-> N3

    N1 -- "publish" --> T1
    T1 -- "subscribe" --> N3

    N3 -- "publish" --> T2
    T2 -- "subscribe" --> N1
    T2 -- "subscribe" --> N2

    N3 -- "publish" --> T3
    T3 -- "subscribe" --> N2

    N2 -- "publish" --> T4
    T4 -- "subscribe" --> N3

    N1 -- "client (r)" --> S1
    S1 -- "server" --> N3

    N1 -- "client (p)" --> S2
    S2 -- "server" --> N3

    N2 -- "client (inicio/reset)" --> S3
    S3 -- "server" --> N3

    classDef nodo fill:#bbdefb,stroke:#1565c0,stroke-width:2px,color:#111111,font-weight:bold;
    classDef topico fill:#ffe0b2,stroke:#ef6c00,stroke-width:2px,color:#111111,font-weight:bold;
    classDef servicio fill:#c8e6c9,stroke:#2e7d32,stroke-width:2px,color:#111111,font-weight:bold;
    classDef launcher fill:#e1bee7,stroke:#6a1b9a,stroke-width:2px,color:#111111,font-weight:bold;
```

&nbsp;

---

## 5\. Diagrama de Flujo del Sistema

```mermaid
flowchart TD
    Inicio(["Inicio: lab04.launch.py y move_turtle"]):::inicio

    Inicio --> F1
    Inicio --> C1

    subgraph Seguidor["Nodo /turtle_follower (Lazo Seguidor)"]
        direction TB
        F1["Llama servicio /spawn para crear turtle2 en (2.0, 2.0)"]:::servicio
        F2["Inicia Timer Control (20 Hz) y Timer Watchdog (1 Hz)"]:::proceso
        F3{"Watchdog: ¿/turtle2/pose activo?"}:::decision
        F4["Lee /turtle1/pose y /turtle2/pose"]:::proceso
        F5{"¿Distancia > 0.65?"}:::decision
        F6["Publica Twist proporcional en /turtle2/cmd_vel"]:::accion
        F7["Publica velocidad 0.0 en /turtle2/cmd_vel"]:::accion

        F1 --> F2 --> F3
        F3 -- "No (tras /reset)" --> F1
        F3 -- "Sí" --> F4 --> F5
        F5 -- "Sí" --> F6 --> F3
        F5 -- "No" --> F7 --> F3
    end

    subgraph Controlador["Nodo /turtle_controller (Líder y Teclado)"]
        direction TB
        C1["Lanza rclpy.spin() en hilo daemon + activa tty.setcbreak"]:::proceso
        C2["Bucle while rclpy.ok(): Lee teclado (select + termios)"]:::proceso
        C3{"¿Tecla presionada?"}:::decision

        A1["Activa stop_event y publica Twist manual en /turtle1/cmd_vel"]:::accion
        A2["Hilo no bloqueante: Cuadrado (s), Triángulo (t) o Evasión bordes (a)"]:::hilo
        A3["Hilo no bloqueante: Dibuja iniciales S, C, F, A o L usando pose"]:::hilo
        A4["Llama servicio asíncrono /reset (r) o /turtle1/set_pen (p)"]:::servicio
        A5["Activa stop_event y publica velocidad (0.0, 0.0) (q)"]:::accion
        Fin(["Ctrl+C: Restaura terminal, frena tortugas y cierra rclpy"]):::fin

        C1 --> C2 --> C3
        C3 -- "Flechas" --> A1 --> C2
        C3 -- "s / t / a" --> A2 --> C2
        C3 -- "Shift+S / c / f / Shift+A / l" --> A3 --> C2
        C3 -- "r / p" --> A4 --> C2
        C3 -- "q" --> A5 --> C2
        C3 -- "Ctrl+C" --> Fin
    end

    classDef inicio fill:#c8e6c9,stroke:#2e7d32,stroke-width:2px,color:#111111,font-weight:bold;
    classDef fin fill:#ffcdd2,stroke:#c62828,stroke-width:2px,color:#111111,font-weight:bold;
    classDef proceso fill:#bbdefb,stroke:#1565c0,stroke-width:2px,color:#111111,font-weight:bold;
    classDef decision fill:#fff9c4,stroke:#f9a825,stroke-width:2px,color:#111111,font-weight:bold;
    classDef accion fill:#ffe0b2,stroke:#ef6c00,stroke-width:2px,color:#111111,font-weight:bold;
    classDef hilo fill:#e1bee7,stroke:#6a1b9a,stroke-width:2px,color:#111111,font-weight:bold;
    classDef servicio fill:#b2dfdb,stroke:#00695c,stroke-width:2px,color:#111111,font-weight:bold;
```

&nbsp;

### Diagrama de Secuencia Temporal

```mermaid
sequenceDiagram
    autonumber
    participant Usuario as Usuario (Teclado)
    participant Controller as /turtle_controller
    participant Simulador as /turtlesim
    participant Follower as /turtle_follower

    Note over Usuario,Follower: Fase 1 - Inicialización (lab04.launch.py)
    Follower->>Simulador: call servicio /spawn (turtle2 en 2.0, 2.0)
    Simulador-->>Follower: respuesta OK (turtle2 creada)

    Note over Usuario,Follower: Fase 2 - Ejecución Autónoma (Dibujo no bloqueante)
    Usuario->>Controller: Presiona tecla de figura o inicial (ej. s, c, f)
    Controller->>Controller: Lanza hilo secundario (_run_async_task)
    loop Lazo Líder-Seguidor (20 Hz)
        Controller->>Simulador: publish Twist (/turtle1/cmd_vel)
        Simulador-->>Controller: /turtle1/pose
        Simulador-->>Follower: /turtle1/pose y /turtle2/pose
        Follower->>Follower: Calcula distancia y error angular (dist > 0.65)
        Follower->>Simulador: publish Twist (/turtle2/cmd_vel)
    end

    Note over Usuario,Follower: Fase 3 - Interrupción y Reinicio
    Usuario->>Controller: Presiona tecla q
    Controller->>Controller: stop_event.set() (aborta hilo)
    Controller->>Simulador: publish Twist 0.0 (/turtle1/cmd_vel)
    Usuario->>Controller: Presiona tecla r
    Controller->>Simulador: call servicio /reset
    Note over Follower: Watchdog (1 Hz) detecta /turtle2/pose ausente
    Follower->>Simulador: call servicio /spawn (regenerar turtle2)
    Simulador-->>Follower: respuesta OK (turtle2 creada)

    Note over Usuario,Follower: Fase 4 - Cierre Seguro (Ctrl+C)
    Usuario->>Controller: Ctrl+C
    Controller->>Controller: Restaura terminal (termios) + stop_event.set()
    Controller->>Simulador: publish Twist 0.0 (/turtle1/cmd_vel)
    Follower->>Simulador: publish Twist 0.0 (/turtle2/cmd_vel)
```

&nbsp;

---

## 6\. Instrucciones de Compilación y Ejecución

```sh
# 1. Cargar entorno de ROS 2 Lyrical Luth y compilar el workspace
source /opt/ros/lyrical/setup.bash
cd my_turtle_controller
colcon build --symlink-install

# 2. Terminal 1: Lanzar simulador y nodo seguidor
source install/setup.bash
ros2 launch turtle_lab04 lab04.launch.py

# 3. Terminal 2: Lanzar nodo controlador por teclado
source install/setup.bash
ros2 run turtle_lab04 move_turtle
```

---

## 7\. Verificación de la Arquitectura ROS 2

A continuación se describen los comandos de introspección utilizados para validar la topología del sistema en tiempo de ejecución:

1. **`ros2 node list`:** Lista los identificadores de todos los nodos activos en el grafo de ROS 2 (`/turtlesim`, `/turtle_controller` y `/turtle_follower`), confirmando que cada proceso se registró correctamente en el dominio DDS.  
2. **`ros2 topic list`:** Enumera todos los canales de comunicación asíncrona disponibles, permitiendo verificar la creación dinámica de los tópicos de la segunda tortuga (`/turtle2/cmd_vel` y `/turtle2/pose`) junto con los de `turtle1`.  
3. **`ros2 topic echo /turtle1/pose`:** Muestra en tiempo real el flujo de mensajes publicados sobre la pose de `turtle1` (`x`, `y`, `theta`, `linear_velocity`, `angular_velocity`), validando la retroalimentación usada para alinear ángulos y evitar los límites de la ventana.  
4. **`ros2 topic info /turtle1/cmd_vel`:** Inspecciona los metadatos del tópico de velocidad, confirmando el tipo de interfaz (`geometry_msgs/msg/Twist`) y verificando que existe exactamente 1 publicador (`/turtle_controller`) y 1 suscriptor (`/turtlesim`).  
5. **`ros2 service list`:** Despliega los servicios expuestos por los nodos activos (`/spawn`, `/reset`, `/turtle1/set_pen`, entre otros), evidenciando las interfaces síncronas/asíncronas empleadas para crear a `turtle2`, reiniciar el entorno y controlar el lápiz.  
6. **`rqt_graph`:** Genera una representación visual interactiva del grafo de cómputo, mostrando cómo `/turtle_controller` comanda a `turtle1` mientras `/turtle_follower` lee ambas poses y cierra el lazo de seguimiento sobre `turtle2`.

### Capturas de Inspección y Grafo (`my_turtle_controller/docs/images/`)

| Comando / Herramienta | Evidencia |
| :---- | :---- |
| `ros2 node list` y `ros2 topic list` | ![Nodos y Tópicos](my_turtle_controller/docs/images/01_nodes_topics_list.png) |
| `ros2 topic echo /turtle1/pose` | ![Echo Pose](my_turtle_controller/docs/images/02_topic_echo_pose.png) |
| `ros2 topic info /turtle1/cmd_vel` y `ros2 service list` | ![Info y Servicios](my_turtle_controller/docs/images/03_topic_info_service_list.png) |
| `rqt_graph` (Arquitectura completa) | ![RQT Graph](my_turtle_controller/docs/images/04_rqt_graph.png) |

---

## 8\. Evidencias de Funcionamiento en Simulación

### 8.1 Movimiento Manual y Figuras Geométricas (`s`, `t`, `a`)

![Movimiento Manual y Figuras](my_turtle_controller/docs/images/05_figuras_geometricas.png)

### 8.2 Dibujo de Iniciales del Equipo (`S`, `C`, `F`, `A`, `L`)

![Iniciales del Equipo](my_turtle_controller/docs/images/06_iniciales_equipo.png)

### 8.3 Sistema Líder-Seguidor (`turtle1` y `turtle2`)

![Sistema Líder-Seguidor](my_turtle_controller/docs/images/07_lider_seguidor.png)

---

## 9\. Video Explicativo

* **Enlace al video (máx. 10 min):** *(Insertar aquí el enlace de YouTube / Google Drive)*  
* **Estructura cubierta:** Introducción oficial de LabSIR, presentación del equipo (Sharon, Cristian y Fabian), análisis técnico del código en Python (`rclpy`), demostración en vivo de control manual, figuras, iniciales y seguimiento líder-seguidor, revisión de arquitectura ROS 2 y conclusiones.

---

## 10\. Conclusiones y Aprendizajes

* **Desacoplamiento mediante nodos y tópicos:** Separar el control del líder (`/turtle_controller`) y la lógica de persecución (`/turtle_follower`) demuestra la modularidad de ROS 2, permitiendo que ambos nodos operen a distintas frecuencias (`event-driven` por teclado vs. lazo de control a `20 Hz`) comunicándose únicamente a través de interfaces estándar (`Twist` y `Pose`).  
* **Importancia de la concurrencia en nodos interactivos:** Ejecutar trayectorias temporizadas directamente dentro del hilo principal bloquea los callbacks de suscripción y deja el nodo sin respuesta ante eventos de parada; el uso de hilos supervisados por `threading.Event` resolvió el problema garantizando control inmediato con la tecla `Q`.  
* **Control cinemático en 2D:** El cálculo continuo del error angular normalizado con `atan2` permitió que `turtle2` convergiera suavemente hacia `turtle1` sin oscilaciones bruscas, mientras el umbral de distancia mínima evitó colisiones en el punto de destino.
