# Guion de exposición — Proyecto final de Robótica

## 1. Datos exactos para decir en voz alta (verificados hoy)

| Dato | Valor |
|---|---|
| Huesos del avatar | **49** |
| Grupos de vértices | **49** |
| Vértices de la malla | **80.711** |
| Error de reposo | **0,000000062 m** (62 nanómetros) |
| Prueba del rig | **RESULTADO GLOBAL: TODO OK** |
| Prueba UDP sin cámara | **RESULTADO GLOBAL: TODO OK** |
| Puntos que estima MediaPipe | 33 corporales + 21 por mano = **75** |
| Registros de telemetría | **2.205** = 45 fotogramas × 49 joints |
| Huesos con movimiento en el CSV | **15** |
| Duración de la animación | **1,5 s** a 30 fps |
| Puerto UDP | **5005** |
| Temporizador de Blender | 60 Hz (la velocidad real depende de la cámara) |
| Regla de visibilidad | ≥ 0,7 |

### Desglose de los 49 huesos (si preguntan)

- **Tronco y cabeza: 5** → hips, spine, chest, neck, head.
- **Brazos: 8** → 2 × (shoulder, upperArm, lowerArm, hand).
- **Dedos: 30** → 2 manos × 5 dedos × 3 segmentos.
- **Piernas: 6** → 2 × (upperLeg, lowerLeg, foot).

**Total: 5 + 8 + 30 + 6 = 49.**

---

## 2. Guion minuto a minuto (7 diapositivas)

### Minuto 1 — Portada
> “Buenos días. Presentamos un sistema que captura el movimiento de una persona con una cámara web y lo transfiere en tiempo real a un avatar humanoide de 49 huesos en Blender 4.2 LTS. El proyecto tiene dos caminos: tiempo real y telemetría para robótica.”

### Minuto 2 — Arquitectura
> “El Camino 1 va de la cámara a MediaPipe, pasa por un filtro One Euro, viaja por UDP en JSON y llega a Blender. El Camino 2 toma una animación FBX o BVH, hace retargeting, extrae un CSV y lo adapta a ROS 2. Los dos comparten la misma base de datos articulares.”

### Minuto 3 — Captura y transmisión
> “Usamos OpenCV con MediaPipe Pose y Hands: 33 puntos del cuerpo y 21 por cada mano. El filtro One Euro reduce el ruido sin retrasar el movimiento. Enviamos por UDP al puerto 5005 y Blender recibe con un temporizador no bloqueante a 60 Hz.”

### Minuto 4 — Rig y retargeting
> “El avatar tiene 49 huesos: 5 de tronco y cabeza, 8 de brazos, 30 de dedos y 6 de piernas. Cada hueso se alinea con un vector detectado usando cuaterniones de rotación mínima. Para evitar saltos aplicamos visibilidad mínima de 0,7, límites angulares y SLERP.”

### Minuto 5 — Camino 2 y ROS 2
> “La animación de prueba tiene 45 fotogramas a 30 fps, es decir 1,5 segundos. Compensamos la diferencia entre T-Pose y A-Pose. El resultado son 2.205 registros: 49 joints por fotograma, con posición en radianes y velocidad en rad/s, listos para un JointState.”

### Minuto 6 — Resultados
> “Verificamos el rig con un script: 49 huesos, 49 grupos de vértices, 80.711 vértices y un error de reposo de 62 nanómetros. La prueba UDP con paquetes falsos también dio ‘TODO OK’. En el CSV, 15 huesos tienen movimiento real; el resto son dedos y articulaciones que no se movieron en esa captura.”

### Minuto 7 — Conclusiones y demo
> “El prototipo demuestra captura corporal y de manos en tiempo real, más telemetría reutilizable para robótica. Como trabajo futuro falta validar ejes URDF, medir latencia extremo a extremo y probar en un robot físico. Ahora paso a la demostración.”

---

## 3. Demostración en vivo (orden recomendado)

1. Abrir `avatar_humanoide.blend` en Blender 4.2 LTS.
2. En la consola de Python de Blender ejecutar:
   ```python
   exec(open(r"C:\Users\DELL\Downloads\Robot_final\blender_consumer_modal.py", encoding="utf-8").read())
   ```
3. En otra ventana, elegir **una** opción:
   - Cámara real: `python mocap_producer.py`
   - Imitar el video: doble clic en `ejecutar_video.bat`
4. Mover brazos, manos, dedos, torso, cabeza y piernas.
5. Detener con **ESC** en Blender y **q** en el emisor.

**Frase para la demo:**
> “Lo que se ve a la izquierda es la estimación del cuerpo y las manos; a la derecha, el avatar recibiendo las rotaciones por UDP. No hay marcadores ni cables: solo una cámara web.”

---

## 4. Preguntas probables y respuestas cortas

**¿Cuántos huesos tiene el avatar?**
> 49: 5 de tronco y cabeza, 8 de brazos, 30 de dedos y 6 de piernas.

**¿Por qué tantos huesos en las manos?**
> Porque cada dedo tiene 3 segmentos y son 5 dedos por mano: 30 en total. Eso permite mover los dedos, no solo la muñeca.

**¿Es realmente tiempo real?**
> El receptor corre a 60 Hz, pero la frecuencia efectiva depende de la cámara y de lo que tarde MediaPipe. No medimos la latencia extremo a extremo; está declarado como limitación.

**¿Por qué UDP y no TCP?**
> UDP no espera confirmaciones ni reintentos: si se pierde un paquete, se descarta y se sigue. Para movimiento en vivo prima la fluidez sobre la entrega perfecta.

**¿Cómo evitan que el avatar “explote” o haga picos?**
> Con visibilidad mínima de 0,7, límites angulares por hueso, SLERP para interpolar y el filtro One Euro para el ruido.

**¿Esto controla un robot real?**
> Todavía no. Generamos la telemetría en el formato de ROS 2, pero falta definir ejes URDF, signos, límites y un publicador. No lo presentamos como robot físico.

**¿Qué diferencia hay con un Kinect o un traje de captura?**
> Usamos una cámara web común y estimación monocular, sin marcadores ni hardware especial. La precisión en profundidad es menor, y eso también está en las limitaciones.

---

## 5. Comandos de verificación (por si piden la prueba)

```powershell
& "C:\Program Files\Blender Foundation\Blender 4.2\blender.exe" -b "C:\Users\DELL\Downloads\Robot_final\avatar_humanoide.blend" --python "C:\Users\DELL\Downloads\Robot_final\verify_fullbody.py"
```

```powershell
& "C:\Program Files\Blender Foundation\Blender 4.2\blender.exe" -b "C:\Users\DELL\Downloads\Robot_final\avatar_humanoide.blend" --python "C:\Users\DELL\Downloads\Robot_final\test_udp_fullbody.py"
```

Salida esperada: `Huesos: 49 | grupos de vertices: 49 | vertices: 80711` y `RESULTADO GLOBAL: TODO OK`.

---

## 6. Pendientes que conviene reconocer (no ocultar)

- La foto `foto_personal_referencia.png` sigue siendo un placeholder.
- El video actual dura 21,11 s y es vertical (478×850); falta la versión definitiva de 1–2 min en HD.
- No se midió la latencia extremo a extremo.
- No se probó el control de un robot físico.
