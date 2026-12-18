# Laboratorio 5. PhantomX Pincher X100 en ROS 2 y RViz

Robótica 2026-II · Grupo 4C · LabSIR, Universidad Nacional de Colombia

## Integrantes

- Sharon Michel Lobo Vergara
- Cristian Esteban Agualimpia Torres
- Fabian Stiven Abreo Cubides

## Alcance de la práctica

Trabajamos con el modelo del PhantomX Pincher X100 en Ubuntu 26.04 y ROS 2 Lyrical. La práctica se hizo solo en simulación: en RViz vimos cómo cambiaba la postura del brazo al enviarle órdenes y seguimos el recorrido de la punta de la pinza. No se conectó el robot físico por motivos de tiempo.

## 1. Modelo del robot

El modelo del Pincher se armó a partir de la descripción Xacro y las mallas STL del material base de LabSIR. Las mallas muestran la forma de las piezas; la descripción del robot indica cómo se unen, sobre qué ejes se mueven y qué límites tiene el modelo. ROS 2 actualiza las posiciones articulares y RViz muestra la postura que resulta de esos valores.

<p align="center">
  <img src="imagenes/01_modelo_rviz.png" alt="Modelo del PhantomX Pincher X100 en RViz" width="550"><br>
  <em>Figura 1. Modelo del PhantomX Pincher X100 visualizado en RViz en postura de referencia.</em>
</p>

| Articulación | Función en el modelo |
| --- | --- |
| Base | Gira el brazo con respecto al soporte. |
| Hombro | Levanta o baja el primer eslabón del brazo. |
| Codo | Cambia la inclinación del segundo eslabón. |
| Muñeca | Orienta la pinza con respecto al brazo. |
| Pinza | Abre y cierra los dedos; su apertura se controla aparte de los cuatro ángulos del brazo. |

Para describir la geometría se toman como referencias el marco de la base y el centro de herramienta (TCP), que en esta práctica corresponde a la punta de la pinza. El plano de planta debe mostrar los ejes X e Y, el origen de la base y la ubicación del cuadrado con respecto al brazo. Las cotas del modelo no son mediciones del equipo físico.

## 2. Flujo de ejecución

Inicio en la postura de referencia → selección de la prueba → cálculo de posiciones articulares → actualización del modelo en RViz → registro de la prueba.

En una prueba articular se parte de los ángulos indicados. En el trazado se parte de puntos del cuadrado, se calculan los ángulos para que la punta llegue a cada punto y se envían al modelo en orden. Así se puede seguir el TCP, no solo ver el cambio de postura del brazo.

## 3. Pruebas de movimiento

| Prueba | Qué se hizo | Qué permite comprobar |
| --- | --- | --- |
| Individual | Se movió una articulación a la vez y se dejaron las demás en su posición. | Qué parte del brazo responde a cada orden. |
| Simultánea | Se enviaron posiciones para varias articulaciones en una misma transición. | Cómo llega el brazo a una pose cuando los ejes se mueven juntos. |
| Secuencial | Se cambiaron los ángulos uno por uno, desde la base hasta la pinza. | Cómo cambia el camino de la punta cuando el brazo pasa por posturas intermedias. |

<p align="center">
  <img src="imagenes/02_movimiento_simultaneo.png" alt="Prueba de movimiento simultáneo en RViz" width="550"><br>
  <em>Figura 2. Prueba de movimiento simultáneo en RViz.</em>
</p>

Llegar al mismo conjunto de ángulos no implica seguir el mismo camino. En el movimiento secuencial, cada eje termina su parte antes de que empiece el siguiente; en el simultáneo, los cambios ocurren durante una misma transición. La comparación que se reporta aquí es visual. No se tomaron los cortes del video como tiempos de ejecución del controlador.

Para revisar las transiciones se probaron trayectorias interpoladas. La interpolación lineal cambia el ángulo en incrementos uniformes; para comparar la suavidad se observa cómo empieza y termina el movimiento, no solo si llega al ángulo final. También se hicieron pruebas con una trayectoria sinusoidal: la amplitud indica cuánto se aleja la articulación del ángulo central y la frecuencia, cuántos ciclos realiza en un segundo.

La calibración de cero, los límites seguros experimentales y los errores de seguimiento de los servomotores no se determinaron con el Pincher físico.

## 4. Cinemática directa e inversa

En la cinemática directa se conocen los cuatro ángulos del brazo y se busca la posición y orientación de la punta con respecto a la base. Con la convención Denavit–Hartenberg se representa cada unión mediante su giro, sus distancias y la inclinación entre ejes. Al multiplicar las transformaciones desde la base hasta la pinza, la última columna da las coordenadas X, Y y Z del TCP y la parte de rotación da su orientación. La posición calculada se puede contrastar con el marco de la punta que muestra RViz usando la misma referencia de base.

En la cinemática inversa se parte del punto que debe alcanzar la punta y de la inclinación deseada. El giro de la base orienta el brazo hacia el punto; el hombro y el codo resuelven el alcance y la altura; la muñeca ajusta la inclinación de la herramienta. Cuando la geometría da dos soluciones, se distinguen por la postura de codo arriba o codo abajo. Si los ángulos requeridos quedan fuera de los límites del modelo, esa solución no se usa. Este cálculo permite convertir los vértices y los puntos intermedios del cuadrado en órdenes para las articulaciones.

## 5. Enseñanza, trazado y coreografía

### Enseñanza y repetición de poses

Se guardaron ocho posturas con nombre en un archivo YAML y luego se reprodujeron en el mismo orden. Las tomas de terminal y RViz muestran dos partes distintas de la prueba: guardar las posiciones y volver a ejecutarlas.

<p align="center">
  <img src="imagenes/03_guardar_poses_termina.png" alt="Registro de poses guardadas en terminal" width="550"><br>
  <em>Figura 3. Terminal mostrando el guardado de las poses en el archivo YAML.</em>
</p>

### Trazado

Se definió un cuadrado con puntos cartesianos y se dibujó en RViz siguiendo el TCP. El trazo permite ver el recorrido de la punta aunque los ángulos de las articulaciones no se lean en pantalla.

<p align="center">
  <img src="imagenes/04_trazado_cuadrado_rviz.png" alt="Trazado virtual de un cuadrado en RViz" width="550"><br>
  <em>Figura 4. Trazado del cuadrado en RViz siguiendo la punta de la pinza (TCP).</em>
</p>

### Coreografía

El brazo ejecutó una secuencia de movimientos al ritmo de Pedro, con ocho golpes cortos durante el gesto de la pinza.

<p align="center">
  <img src="imagenes/05_coreografia_pincher_rviz.png" alt="Coreografía del PhantomX Pincher X100 en RViz" width="550"><br>
  <em>Figura 5. Postura del brazo en RViz durante la coreografía.</em>
</p>

## 6. Evidencia en video

[Ver el video del Laboratorio](https://youtu.be/lBBJBZzvj-c)

## Conclusiones

- El movimiento simultáneo y el secuencial pueden terminar en la misma postura, pero la punta no sigue necesariamente el mismo recorrido. Para una tarea de trazado importa la ruta completa, no solo la posición final.
- Las poses guardadas sirven para repetir una secuencia articular. El cuadrado requiere además definir puntos en el espacio y convertirlos a ángulos para que la punta siga la figura.
- RViz permitió comprobar el movimiento del modelo y el recorrido del TCP. La práctica no permite concluir cuánto se desviaría el Pincher físico al ejecutar esas órdenes, ya que no se realizó la implementación física.

## Material base

- [Modelo y control del PhantomX Pincher X100 en ROS 2 Lyrical](https://github.com/labsir-un/Robotica_2026-II_PhantomX_Pincher_X100_ROS2_Lyrical)
- [Kit PhantomX Pincher para ROS 2](https://github.com/labsir-un/KIT_Phantom_X_Pincher_ROS2)
- [Modelos tridimensionales del Pincher](https://github.com/labsir-un/3DModels_KIT_Phantom_Pincher_X100)
