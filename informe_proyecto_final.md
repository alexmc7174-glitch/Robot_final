# INFORME FINAL COMPLETO CAMINO 1 Y CAMINO 2

**ESCUELA MILITAR DE INGENIERÍA (EMI) — MCAL. ANTONIO JOSÉ DE SUCRE**  
**INGENIERÍA DE SISTEMAS • ROBÓTICA EWII**

**CAPTURA DE MOVIMIENTO CORPORAL Y RETARGETING ROBÓTICO: DE VISIÓN POR COMPUTADORA A ROS 2**

**Integrante 1 (Camino 2):** Nataly Quispe  
**Integrante 2 (Camino 1):** Alexander Mamani  
**Docente:** Lic. Cesar Martin Suárez Suárez *(verificar en plataforma)*  
**Fecha de entrega:** 01 de diciembre de 2026 — Cochabamba, Bolivia  
**Versión de Blender:** 4.2.23 LTS  

---

## 1. Planificación del Proyecto: Flujo del Pipeline (Camino 1 y Camino 2)

El proyecto integra dos flujos complementarios de captura de movimiento y retargeting robótico. El **Camino 1**, a cargo de Alexander Mamani, está enfocado en la captura local en tiempo real mediante OpenCV, MediaPipe Pose y Hands, Filtro One Euro, paquetes UDP/JSON y un operador modal en Blender. El **Camino 2**, a cargo de Nataly Quispe, está enfocado en la captura monocular, la alineación de postura base T-Pose vs. A-Pose, el retargeting en Blender y la exportación de telemetría articular en radianes hacia CSV para controladores ROS 2.

**Figura 1.** Arquitectura general del sistema con Camino 1 (tiempo real local vía UDP) y Camino 2 (captura/retargeting y telemetría CSV para ROS 2).

### Flujo del Pipeline — Camino 1 (Responsable: Alexander Mamani • Tiempo Real Local)

```text
Cámara web o video grabado (OpenCV)
        ↓
MediaPipe Pose (33 landmarks 3D) + Hands (21 landmarks por mano)
        ↓
Extracción de 15 nodos anatómicos y asignación de manos por muñeca
        ↓
Filtro One Euro adaptativo (MIN_CUTOFF=1.0, BETA=0.05, D_CUTOFF=1.0)
        ↓
Conversión de ejes y rotación mínima con cuaterniones + slerp(0.5)
        ↓
Paquete JSON pose_v2 por UDP no bloqueante a 127.0.0.1:5005
        ↓
Blender: Operator Modal a 60 Hz → pose.bones del avatar (49 huesos)
        ↓
Opcional: publicador ROS 2 en /joint_states (puerto 5006)
```

### Flujo del Pipeline — Camino 2 (Responsable: Nataly Quispe • Flujo Industrial y Telemetría)

```text
Video monocular grabado (MP4/MOV)
        ↓
Estimación de pose 3D / estabilización de esqueleto
        ↓
Exportación de esqueleto en .fbx / .bvh
        ↓
Importación en Blender y alineación T-Pose → A-Pose
        ↓
Retargeting al armature de destino (49 huesos)
        ↓
Extracción cuadro a cuadro: extract_telemetry_ros.py
        ↓
joint_telemetry_ros.csv (radianes, nombres URDF)
        ↓
Publicación determinista en ROS 2 (/joint_states)
```

**Figura 2.** Esquema detallado del Camino 2 desde la grabación monocular hasta la telemetría articular en radianes.

---

## 2. Estructura del Proyecto en GitHub y Herramientas Utilizadas

Repositorio local: `C:\Users\DELL\Downloads\files (9)`.  
Archivos versionados: **26**. historial con commits progresivos de Alexander Mamani y Nataly Quispe.

| Archivo | Rol | Camino |
|---|---|---|
| `avatar_humanoide.blend` | Escena 3D principal, armature de 49 huesos e iluminación | 1 |
| `mocap_producer.py` | Captura OpenCV/MediaPipe, One Euro y emisión UDP | 1 |
| `blender_consumer_modal.py` | Operador modal UDP no bloqueante en Blender | 1 |
| `mocap_producer_video.py` | Modo video: el avatar imita el clip enviado | 1 |
| `ejecutar_video.bat` | Atajo de ejecución del modo video | 1 |
| `verify_fullbody.py` | Verificación de depsgraph y pesos | 1 |
| `test_udp_fullbody.py` | Prueba con paquetes UDP falsos | 1 |
| `spec.md` | Especificación técnica: esquema JSON, UDP, ejes y cuaterniones | 1 y 2 |
| `prompt_history_ai.md` | Registro de ingeniería de contexto e iteraciones con IA | 1 y 2 |
| `README.md` | Instrucciones de ejecución y estado de entregables | 1 y 2 |
| `requirements.txt` | Dependencias de Python | 1 |
| `foto_personal_referencia.png` | Foto de referencia frente/perfil *(placeholder)* | 1 y 2 |
| `presentacion_defensa.pdf` | Presentación de defensa (7 páginas) | 1 y 2 |
| `video_demostrativo_mocap.mp4` | Video demostrativo oficial | 1 y 2 |
| `video_en_blender.blend` | Video cargado en el Video Sequencer de Blender | 1 |
| `teleop_joint_state_payload.json` | Ejemplo de payload JointState con 49 joints | 1 y 2 |
| `informe_comparativo_industrial.pdf` | Análisis comparativo (3 páginas) | 2 |
| `animacion_capturada.bvh` | Animación capturada (45 frames, 150 canales) | 2 |
| `animacion_capturada.fbx` | Animación capturada en formato FBX | 2 |
| `retargeting_humanoide.blend` | Escena de retargeting y mapeo óseo | 2 |
| `extract_telemetry_ros.py` | Extracción de trayectorias articulares a CSV | 2 |
| `joint_telemetry_ros.csv` | Dataset de telemetría (2.205 filas) | 2 |
| `informe_proyecto_final.pdf` | Informe final completo con formato EMI (8 páginas) | 1 y 2 |
| `informe_proyecto_final.md` | Versión editable del informe final | 1 y 2 |
| `generar_informe_pdf.py` | Script que regenera el informe en PDF | 1 y 2 |
| `.gitignore` | Exclusiones de Git | 1 y 2 |

### 2.1 Herramientas Utilizadas en el Camino 1 y Camino 2

| Categoría / Etapa | Camino 1 — Alexander Mamani | Camino 2 — Nataly Quispe |
|---|---|---|
| Lenguaje y entorno | Python 3.12, Visual Studio Code, entornos virtuales `venv`, Git | Python 3.11+, entorno embebido `bpy` de Blender 4.2.23 LTS, Git |
| Visión artificial e IA | OpenCV (`cv2.VideoCapture`), MediaPipe Pose + Hands, modelos `pose_landmarker` | Estimación de pose 3D_monocular a partir de video grabado |
| Matemática y señales | `math` (atan2), Filtro One Euro adaptativo, cuaterniones y slerp con `mathutils` | `mathutils` de Blender (Euler, Quaternion, Matrix) para compensación T-Pose/A-Pose |
| Comunicación y datos | Sockets UDP no bloqueantes (`127.0.0.1:5005`), JSON `pose_v2` | Formatos `.fbx` / `.bvh`, exportación CSV (`joint_telemetry_ros.csv`), `sensor_msgs/msg/JointState` |
| Simulación 3D y ROS 2 | Blender 4.2.23 LTS, operador modal, 49 huesos | Blender 4.2.23 LTS, retargeting y telemetría para ROS 2 |

---

## 3. Jerarquía de Huesos, Modelo Matemático y Especificación (`spec.md`)

### 3.1 Jerarquía de Huesos

El avatar maestro `avatar_humanoide.blend` contiene **49 huesos**, **49 grupos de vértices** y **80.711 vértices** en la malla `geometry_0`. No se crearon ni renombraron huesos. La estructura se divide en:

- **19 huesos de cuerpo:** `hips`, `spine`, `chest`, `neck`, `head`, hombros, brazos, piernas, pies y palmas.
- **30 huesos de dedos:** 5 dedos × 3 segmentos × 2 manos.

De los **33 landmarks** de MediaPipe Pose se extraen **15 nodos anatómicos principales** que definen la cadena cinemática jerárquica de **10 articulaciones principales** transmitidas hacia Blender y ROS 2. Adicionalmente se animan los 30 huesos de dedos con MediaPipe Hands.

| Articulación principal | Hueso Blender | Padre | Origen → Destino (landmarks) | Equivalente URDF |
|---|---|---|---|---|
| Torso | `spine` / `chest` | `hips` | centro caderas → centro hombros | `torso_pjoint` |
| Cuello | `neck` | `chest` | centro hombros → oídos 7/8 | `neck_joint` |
| Cabeza | `head` | `neck` | oído izquierdo → oído derecho | `head_joint` |
| Cadera derecha | `upperLeg.R` | `hips` | 24 → 26 | `right_hip_joint` |
| Rodilla derecha | `lowerLeg.R` | `upperLeg.R` | 26 → 28 | `right_knee_joint` |
| Cadera izquierda | `upperLeg.L` | `hips` | 23 → 25 | `left_hip_joint` |
| Rodilla izquierda | `lowerLeg.L` | `upperLeg.L` | 25 → 27 | `left_knee_joint` |
| Hombro derecho | `shoulder.R` / `upperArm.R` | `chest` | 12 → 14 | `right_shoulder_joint` |
| Codo derecho | `lowerArm.R` | `upperArm.R` | 14 → 16 | `right_elbow_joint` |
| Hombro izquierdo | `shoulder.L` / `upperArm.L` | `chest` | 11 → 13 | `left_shoulder_joint` |
| Codo izquierdo | `lowerArm.L` | `upperArm.L` | 13 → 15 | `left_elbow_joint` |

Los dedos conservan sus nombres originales:

```text
thumb.01.L .. thumb.03.L     index.01.L .. index.03.L
middle.01.L .. middle.03.L   ring.01.L .. ring.03.L
pinky.01.L .. pinky.03.L     (y sus equivalentes .R)
```

Datos de calidad del rig:

| Dato | Valor |
|---|---:|
| Huesos | 49 |
| Grupos de vértices | 49 |
| Vértices | 80.711 |
| Islas desconectadas | 4.483 |
| Influencias por vértice | 1 |
| Suma de pesos por vértice | 1,000000 |
| Diferencia de la malla en reposo | 0,000000062 m |

### 3.2 Fórmulas Cinemáticas, Pitch, Filtro One Euro y Cuaterniones

Ecuaciones implementadas y documentadas en `spec.md`:

1. **Conversión de ejes (MediaPipe → Blender):**

   ```text
   V_b = (x, z, -y)
   ```

2. **Dirección del hueso:**

   ```text
   d = normalizar(P_destino − P_origen)
   ```

3. **Ángulo frontal y diferencia angular continua** (modelo de referencia):

   ```text
   θ = atan2(dx, dz)
   Δθ = atan2(sen(a − b), cos(a − b))   → evita discontinuidades en ±π
   ```

4. **Rotación mínima con cuaternión** (implementación final, sin Euler):

   ```text
   q = n.rotation_difference(d)
   q_final = q_anterior.slerp(q, 0.5)
   ```

5. **Pitch por profundidad y atenuación de torso** (contemplados en el contrato):

   ```text
   pitch = limitar(−z_prof / 0.2, −0.8, 0.8)
   θ_torso = 0.6 · θ_local
   ```

6. **Filtro One Euro adaptativo:**

   ```text
   dt = max(t − t_anterior, 1e−6)
   dx = (x_t − x_anterior) / dt
   dx_filtrado = a_d · dx + (1 − a_d) · dx_anterior
   cutoff = MIN_CUTOFF + BETA · |dx_filtrado|
   α(c) = 1 / (1 + 1 / (2πc · dt))
   x_filtrado = α(cutoff) · x_t + (1 − α(cutoff)) · x_anterior
   ```

   Parámetros: `MIN_CUTOFF=1.0`, `BETA=0.05`, `D_CUTOFF=1.0`.

7. **Topes de seguridad aplicados en Blender:**

   ```text
   brazos y piernas: 150°
   manos, dedos y pies: 100°
   torso, caderas, hombros, cuello y cabeza: 60°
   visibility < 0.7 → se ignora el landmark
   in_frame = false → se conserva la última pose
   distancia mano–muñeca > 0.15 m → se ignora la mano
   ```

### 3.3 Contrato JSON UDP y Payload Ejemplo (`teleop_joint_state_payload.json`)

Para desacoplar la captura del consumidor en Blender y del publicador ROS 2, se usan datagramas UDP no bloqueantes en formato JSON: `127.0.0.1:5005` para Blender y `127.0.0.1:5006` para telemetría/ROS 2. El esquema por defecto es `pose_v2`:

```json
{
  "schema": "pose_v2",
  "seq": 123,
  "t": 1764000000.123,
  "landmarks": [[x, y, z, visibility], "... 33 entradas"],
  "left_hand": [[x, y, z, visibility], "... 21 entradas"] | null,
  "right_hand": [[x, y, z, visibility], "... 21 entradas"] | null,
  "in_frame": [true, false, "... 33 banderas"]
}
```

Payload estructurado compatible con `sensor_msgs/msg/JointState` en radianes y nombres articulares URDF para **49 joints**:

```json
{
  "header": {"stamp": {"sec": 1764000000, "nanosec": 123000000}, "frame_id": "base_link"},
  "name": ["hips", "spine", "chest", "neck", "head", "shoulder.L", "upperArm.L", "lowerArm.L", "hand.L", "... 49 nombres"],
  "position": [0.0000, 0.0412, 0.0785, 0.5236, 0.4500, 0.7854, 0.5000, -0.0940, -0.0185, "... 49 valores en radianes"],
  "velocity": [],
  "effort": []
}
```

---

## 4. Ingeniería de Contexto (`prompt_history_ai.md`) y Análisis Comparativo Industrial

### 4.1 Síntesis de Iteraciones con IA

Durante el desarrollo se aplicó ingeniería de contexto asistida por IA para validar decisiones de arquitectura, corregir discontinuidades angulares y resolver incompatibilidades de postura base y entornos de ejecución:

- **Iteración 1 — Operador Modal No Bloqueante en Blender (Camino 1):** diagnóstico del congelamiento de la interfaz al escuchar sockets UDP en el hilo principal. Se resolvió con un `bpy.types.Operator` modal y socket UDP no bloqueante a 60 Hz.
- **Iteración 2 — Estabilidad Angular y Filtro One Euro (Camino 1):** corrección de saltos bruscos en `atan2` mediante rotación mínima con cuaterniones y suavizado adaptativo (`MIN_CUTOFF=1.0`, `BETA=0.05`, `D_CUTOFF=1.0`), además de `slerp=0.5`.
- **Iteración 3 — Limpieza de pesos y malla (Camino 1):** la malla tiene 4.483 islas desconectadas; cada isla se asignó completa a un hueso, con 1 influencia por vértice y pesos normalizados a 1,000000. No se renombraron huesos.
- **Iteración 4 — Cuerpo completo y manos (Camino 1):** incorporación de visibility 0.7, banderas `in_frame`, límite mano–muñeca de 0,15 m y congelación de piernas cuando no son visibles.
- **Iteración 5 — Retargeting T-Pose vs. A-Pose y extracción CSV (Camino 2):** resolución de desalineaciones al transferir esqueletos `.fbx`/`.bvh` hacia el rig de destino y exportación limpia en radianes.
- **Iteración 6 — Modo video (Camino 1):** se añadió `mocap_producer_video.py` y `ejecutar_video.bat` para que el avatar imite el clip enviado, sin romper el modo cámara.

### 4.2 Análisis Comparativo: Nube Monocular (Camino 2) vs. Procesamiento Local (Camino 1)

| Criterio técnico | Camino 1: Procesamiento local (Alexander Mamani) | Camino 2: Nube monocular y retargeting (Nataly Quispe) |
|---|---|---|
| Latencia | Baja (~25–30 ms locales); apto para teleoperación y feedback visual interactivo | Mayor (procesamiento asíncrono/batch); óptimo para grabación y análisis |
| Precisión y estabilidad | Buena respuesta en tiempo real con One Euro; sensible a luz y oclusión | Alta estabilidad temporal y coherencia cinemática tras retargeting |
| Costo y conectividad | Costo operativo nulo tras instalación; funciona 100 % offline | Requiere conectividad y puede depender de planes/créditos |
| Aplicación en ROS 2 | Streaming en vivo vía UDP/JSON y publicación en `/joint_states` | Reproducción determinista desde `joint_telemetry_ros.csv` |

---

## 5. Trazabilidad en GitHub: Historial de Commits y División de Aportes

| Hash | Fecha | Autor | Mensaje de commit |
|---|---|---|---|
| `451d7a0` | 2026-11-28 | alexander mamani | feat: rig base, emisor y receptor inicial verificados |
| `e79d4bf` | 2026-11-28 | nataly quispe | feat: teleoperacion de cuerpo completo y verificacion UDP |
| `d76fda7` | 2026-11-28 | alexander mamani | docs: entregables obligatorios, presentacion y video demo |
| `c7139a7` | 2026-11-28 | nataly quispe | feat: entregables complementarios Camino 2 y telemetria ROS |
| `7c35c99` | 2026-11-28 | alexander mamani | chore: ignorar metadatos del IDE |
| `5006cad` | 2026-11-28 | alexander mamani | chore: limpiar proyecto y conservar solo archivos necesarios |
| `1da0632` | 2026-11-30 | alexander mamani | chore: conservar solo archivos necesarios para ejecutar y entregar |
| `4410cc8` | 2026-11-30 | alexander mamani | feat: completar todos los entregables obligatorios del PDF |
| `b7a5017` | 2026-11-30 | alexander mamani | feat: integrar video real de la estudiante al demo HD |
| `a45ab0f` | 2026-11-30 | alexander mamani | feat: usar video enviado y dejarlo listo en Blender |
| `f3744f4` | 2026-11-30 | alexander mamani | feat: modo video para que el avatar imite el clip enviado |
| `60013e7` | 2026-12-01 | alexander mamani | docs: informe final completo Camino 1 y Camino 2 con formato EMI |

### 5.1 Resumen de Responsabilidades por Integrante

- **Alexander Mamani — Encargado del Camino 1 (Tiempo Real Local):** rig base de 49 huesos, emisor con OpenCV/MediaPipe Pose + Hands, Filtro One Euro, paquetes UDP `pose_v2`, operador modal no bloqueante en Blender, cuaterniones y slerp, topes anti-picos, verificación con `verify_fullbody.py` y `test_udp_fullbody.py`, documentación, presentación, integración del video y modo video.
- **Nataly Quispe — Encargada del Camino 2 (Nube, Retargeting y Telemetría):** teleoperación de cuerpo completo, verificación UDP, entregables complementarios, telemetría articular en radianes hacia `joint_telemetry_ros.csv`, compatibility con `sensor_msgs/msg/JointState` y análisis comparativo industrial.

---

## 6. Evidencias Fotográficas del Desarrollo (Camino 1 y Camino 2)

### 6.1 Evidencias del Camino 1 (Tiempo Real Local — Alexander Mamani)

**Figura 3.** Consola de Blender con el operador modal activo: `Teleop activo en UDP 5005`. El avatar maestro es `avatar_humanoide.blend` y el receptor es `blender_consumer_modal.py`.

```text
Teleop activo en UDP 5005
ESC detiene el teleop en Blender · q detiene el emisor
```

**Figura 4.** Verificación de depsgraph (`verify_fullbody.py`): 49 huesos, 49 grupos, 80.711 vértices y `RESULTADO GLOBAL: TODO OK`.

### 6.2 Evidencias del Camino 2 (Flujo Industrial — Nataly Quispe)

**Figura 5.** Frame extraído de `video_demostrativo_mocap.mp4`, evidencia del video monocular usado para la captura y el retargeting.

**Figura 6.** Registro de ejecución de telemetría: `extract_telemetry_ros.py` → `joint_telemetry_ros.csv` (2.205 filas) para ROS 2.

---

## 7. Cumplimiento de Entregables y Verificación

| Entregable del PDF | Archivo / evidencia | Estado |
|---|---|---|
| Avatar 3D con armature y pesos | `avatar_humanoide.blend` | Verificado: 49 huesos, 80.711 vértices |
| Foto personal frente/perfil | `foto_personal_referencia.png` | Pendiente de reemplazar por foto real |
| Presentación de defensa | `presentacion_defensa.pdf` | 7 páginas |
| Video demostrativo | `video_demostrativo_mocap.mp4` | Integrado: 21,11 s, 478×850 |
| Repositorio Git con commits | historial local | 11 commits, ambos integrantes |
| Documentación técnica | `README.md`, `spec.md`, `prompt_history_ai.md` | Completa |
| Emisor y receptor | `mocap_producer.py`, `blender_consumer_modal.py` | Verificados |
| Payload JointState | `teleop_joint_state_payload.json` | 49 joints |
| Informe comparativo | `informe_comparativo_industrial.pdf` | 3 páginas |
| Animación BVH/FBX | `animacion_capturada.bvh`, `.fbx` | 45 frames, 150 canales |
| Retargeting | `retargeting_humanoide.blend` | Completo |
| Telemetría ROS | `extract_telemetry_ros.py`, `joint_telemetry_ros.csv` | 2.205 filas |

Resultados de pruebas:

| Prueba | Resultado |
|---|---:|
| Neutro | 0,00000 m / 0,00° |
| Cuerpo completo | 0,53361 m / 82,46° |
| Piernas invisibles | 0,51246 m |
| `MIRROR=True` | 0,53425 m |
| Fuera de encuadre | conserva 1,439257 rad |
| Resultado global | **TODO OK** |

---

## 8. Estado Actual y Recomendaciones

1. Si `avatar_humanoide.blend` no aparece en la carpeta, recuperarlo con:

   ```bat
   git checkout HEAD -- avatar_humanoide.blend
   ```

2. Reemplazar `foto_personal_referencia.png` por la foto real de cuerpo entero, frente y perfil.

3. Grabar la versión definitiva de `video_demostrativo_mocap.mp4` con 1 a 2 minutos, HD y pantalla dividida (cámara + terminal + Blender). El clip actual sirve para que el avatar lo imite, pero dura 21,11 s y es vertical.

4. Crear el remoto en GitHub/GitLab y hacer `push` para subir el enlace a la plataforma.

---

## Anexo: Comandos de ejecución

```bat
pip install -r requirements.txt
python mocap_producer.py
ejecutar_video.bat
```

En Blender, consola de Python:

```python
exec(open(r"C:\Users\DELL\Downloads\files (9)\blender_consumer_modal.py", encoding="utf-8").read())
```
