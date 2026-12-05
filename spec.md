# spec.md — Teleoperación de humanoide en Blender 4.2 (CUERPO COMPLETO)

## 1. Objetivo
Replicar en tiempo real, sobre el avatar `geometry_0`, el cuerpo completo: caderas,
columna, pecho, hombros, cuello, cabeza, brazos, piernas, pies, palmas y los 5 dedos
de cada mano. Sin picos, sin torsionarse y conservando la última pose cuando la cámara
no ve un punto.

## 2. Archivos
- **`avatar_humanoide.blend`**: archivo maestro con la malla y el armature completo.
- **`mocap_producer.py`**: emisor con OpenCV, MediaPipe Pose/Hands, One Euro y UDP.
- **`blender_consumer_modal.py`**: receptor con operator modal y cuerpo completo.
- **`teleop_joint_state_payload.json`**: ejemplo `JointState` en radianes.
- `verify_fullbody.py`, `test_udp_fullbody.py`: verificaciones sin cámara.
- `test_out\fullbody\*.png`: renders de prueba.
- Los archivos intermedios, copias `.bak`, `.blend1` y experimentos anteriores se
  eliminaron del árbol de trabajo; siguen disponibles en el historial de Git.

## 3. Arquitectura
Webcam → MediaPipe Pose (33) + MediaPipe Hands (21 × 2) → One Euro → UDP JSON
`127.0.0.1:5005` → Blender (operador MODAL, timer 60 Hz, socket no bloqueante,
descarta paquetes viejos).

- Emisor: `mocap_producer.py:14` usa `pose_v2` por defecto.
- One Euro: `mocap_producer.py:17-19` (`MIN_CUTOFF=1.0`, `BETA=0.05`, `D_CUTOFF=1.0`).
- Receptor: `blender_consumer_modal.py:14-27` (constantes) y `blender_consumer_modal.py:259-313`
  (modal + 60 Hz).

## 4. Contrato UDP (JSON, un paquete por frame)
```json
{
  "schema": "pose_v2",
  "seq": 123,
  "t": 1764000000.123,
  "landmarks": [[x, y, z, visibility], "... 33 entradas, índice = MediaPipe Pose"],
  "left_hand":  [[x, y, z, visibility], "... 21 entradas"] | null,
  "right_hand": [[x, y, z, visibility], "... 21 entradas"] | null,
  "in_frame": [true, false, "... 33 banderas opcionales"]
}
```
- `pose_v1`: igual, sin manos; el receptor deja manos/dedos en su última pose.
- Unidades: metros, `pose_world_landmarks` y `multi_hand_world_landmarks`.
- Hands: 0 muñeca; pulgar 1-4; índice 5-8; medio 9-12; anular 13-16; meñique 17-20.
- Construcción del paquete: `mocap_producer.py:120-158`.

## 5. Ejes y lados
`mp_to_blender(p) = Vector((p[0], p[2], -p[1]))` → `blender_consumer_modal.py:60-62`.
Robot mirando a **-Y**, `.L` en `+X`:

- `MIRROR=False` (`blender_consumer_modal.py:18`): usuario izquierdo (x+) mueve robot `.L`.
- `MIRROR=True`: se intercambian índices (`blender_consumer_modal.py:54-57`) **y** se invierte X
  (`blender_consumer_modal.py:149-153` y `237-241`); usuario derecho pasa al robot `.L`.
- Asignación de manos por muñeca más cercana a Pose 15/16, no por `handedness`:
  `mocap_producer.py:62-81`.

## 6. Huesos y cadenas nuevas
Nombres originales intactos (49 huesos = 49 grupos de vértices). No se crearon huesos.

| Parte | Hueso | Señal Mediapipe | Línea receptor |
|---|---|---|---|
| Caderas | `hips` | cadera der. − cadera izq. (23,24), con neutro −X | `168-170` |
| Columna | `spine` | centro hombros − centro caderas | `171-172` |
| Pecho | `chest` | hombro der. − hombro izq. (12,11), con neutro −X | `173-174` |
| Hombros | `shoulder.L/R` | centro hombros → hombro 11/12 | `176-182` |
| Cuello | `neck` | centro hombros → oídos 7/8 (o nariz 0, o eyes 1-6) | `184-196` |
| Cabeza | `head` | oído izq. − oído der. (7,8), u ojos 3/6, o 1/4 | `198-208` |
| Brazos | `upperArm/lowerArm.L/R` | 11→13→15 y 12→14→16 | `34-39`, `210-216` |
| Piernas | `upperLeg/lowerLeg.L/R` | 23→25→27 y 24→26→28 | `34-39`, `210-216` |
| Pies | `foot.L/R` | tobillo 27/28 → puntera 30/32 | `51-52`, `219-227` |
| Palmas | `hand.L/R` | Hands 0→9 | `49`, `249-253` |
| Dedos | 30 huesos | `thumb 1-4`, `index 5-8`, `middle 9-12`, `ring 13-16`, `pinky 17-20` | `42-48`, `254-256` |

## 7. Reglas del receptor (anti-picos)
- Cuaternión de rotación mínima + slerp `0.5`; **nunca Euler**: `88-126`.
- `orient_bone` (`88-126`) arrastra también el giro alrededor del hueso (yaw de caderas,
  pecho y cabeza). `aim_bone` (`129-131`) alinea solo la dirección.
- Visibility < `0.7`, `in_frame=false`, NaN o coordenada absurda → el hueso **conserva
  su última pose**: `19`, `72-81`, `144-147`.
- Topes respecto al reposo (`20-24`, `121-122`):
  - **150°** brazos/piernas.
  - **100°** manos/dedos/pies.
  - **60°** columna, caderas, pecho, hombros, cuello y cabeza.
- Mano Hands solo si su muñeca está a < **0.15 m** de la muñeca Pose 15/16:
  `26`, `233-247`.
- Si las piernas no son visibles (23,24,25,26,27,28): no se mueven caderas, columna,
  pecho, piernas ni pies; brazos, hombros, cuello, cabeza y dedos siguen activos:
  `164-166`, `212-213`, `220`.
- Se llama a `view_layer.update()` después de cada hueso padre para que los hijos hereden
  la pose correcta (`170`, `172`, `174`, `180`, `182`, `196`, `208`, `216`, `227`, `253`).
- El timer lee el buffer en bucle y se queda solo con el último paquete: `270-284`.
- Todo se registra como operador modal y arranca solo en GUI; en background solo registra
  la clase para pruebas: `305-313`.

## 8. Reglas del rig (`avatar_humanoide.blend`)
- Igual que la versión verificada: `geometry_0` tiene 4.483 islas desconectadas; cada isla
  va completa a un solo hueso, con pesos normalizados y suavizados previamente.
- Resto evaluado vs malla original: **0.000000062 m** (no hay deformación en reposo).
- 49 huesos, 49 grupos de vértices, 80.711 vértices; todos los huesos tienen geometría.
- No se renombró ningún hueso ni se cambiaron los nombres de los dedos.

## 9. Verificación
- `verify_fullbody.py` (depsgraph): hips, spine, chest, neck, head, shoulder.L/R,
  upperArm.L, lowerArm.L, upperLeg.L, lowerLeg.L, foot.L, index.02.L, thumb.01.R.
  Resultado: **TODO OK**.
- `test_udp_fullbody.py` (UDP falso + renders en `test_out\fullbody\`):

  | Prueba | MAX_D | MAX_ángulo | Estado |
  |---|---:|---:|---|
  | Neutro | 0.00000 m | 0.00° | OK |
  | Cuerpo completo | 0.53361 m | 82.46° | OK, ningún hueso fuera de tope |
  | Piernas invisibles | 0.51246 m | 82.46° | OK, torso bajo/piernas quietos |
  | MIRROR=True | 0.53425 m | 82.46° | OK, `upperArm.L` con X > 0 |
  | Fuera de encuadre (codo oculto) | conserva 1.439257 rad | — | OK |

  Resultado global: **TODO OK**.
- Pruebas antiguas `verify_final.py` y `test_udp.py` siguen pasando (no hubo regresión).

## 10. Cómo ejecutar
1. Instalar dependencias: `pip install -r requirements.txt`.
2. Emisor (PC con cámara): `python mocap_producer.py` → `q` para salir.
3. Blender: abrir `avatar_humanoide.blend`.
4. En la consola de Python de Blender: `exec(open(r"C:\Users\DELL\Downloads\Robot_final\blender_consumer_modal.py", encoding="utf-8").read())`
5. Mover brazos, manos, dedos, torso, cabeza y piernas delante de la cámara.
   `ESC` detiene el teleop.
6. Sin cámara, verificar:
   - `"C:\Program Files\Blender Foundation\Blender 4.2\blender.exe" -b "C:\Users\DELL\Downloads\Robot_final\avatar_humanoide.blend" --python "C:\Users\DELL\Downloads\Robot_final\verify_fullbody.py"`
   - `"C:\Program Files\Blender Foundation\Blender 4.2\blender.exe" -b "C:\Users\DELL\Downloads\Robot_final\avatar_humanoide.blend" --python "C:\Users\DELL\Downloads\Robot_final\test_udp_fullbody.py"`

## 11. Formulación matemática y arquitectura desacoplada

### 11.1 Filtro One Euro
Para cada coordenada `x_t` con tiempo `t`:

```
dt = max(t - t_{t-1}, 1e-6)
(dx/dt)_t = (x_t - x_{t-1}) / dt
dx_filtrado = a_d · (dx/dt)_t + (1 - a_d) · dx_filtrado_{t-1}
cutoff = MIN_CUTOFF + BETA · |dx_filtrado|
alpha(c) = 1 / (1 + 1 / (2πc · dt))
x_filtrado = alpha(cutoff) · x_t + (1 - alpha(cutoff)) · x_{t-1}
```

Parámetros: `MIN_CUTOFF=1.0`, `BETA=0.05`, `D_CUTOFF=1.0` (`mocap_producer.py:17-49`).

### 11.2 Conversión de ejes
MediaPipe usa `x` derecha, `y` abajo, `z` profundidad. Blender usa `Z` arriba.
La transformación aplicada es:

```
[ X_b ]   [ 1  0  0 ] [ x_m ]
[ Y_b ] = [ 0  0  1 ] [ y_m ]
[ Z_b ]   [ 0 -1  0 ] [ z_m ]
```

Equivalente a `Vector((x, z, -y))` (`blender_consumer_modal.py:60-62`).

### 11.3 Vector director y cuaternión mínimo
Para un hueso con landmarks `a` y `b`:

```
d = normalize(P_b - P_a)
n = dirección neutra (rest_dir o vector de referencia)
u = (n × d) / ||n × d||
θ = atan2(||n × d||, n · d)
q = (cos(θ/2), sin(θ/2) · u)
```

Esto equivale a `n.rotation_difference(d)` en Mathutils y nunca usa Euler
(`blender_consumer_modal.py:88-126`).

### 11.4 Tope y suavizado
```
q_topado = Identity.slerp(q, θ_max / θ)   si θ > θ_max
q_final  = q_anterior.slerp(q_topado, BLEND),  BLEND = 0.5
```

Topes: `θ_max = 150°` brazos/piernas, `100°` manos/dedos/pies, `60°` torso/cabeza.
La pose anterior se captura **antes** de sobrescribir `pb.matrix`, para que el slerp
no use la pose nueva (`blender_consumer_modal.py:113-125`).

### 11.5 Aplicación al hueso
```
M_pose = Translación(cabeza_actual) · (q_final · R_rest)
pb.matrix = M_pose
pb.matrix_basis = q_final
pb.location = 0
```

Después se llama a `view_layer.update()` para que los huesos hijos hereden la
orientación correcta.

### 11.6 Arquitectura desacoplada
- **Productor** (`mocap_producer.py`): solo lee cámara, filtra y emite JSON UDP.
  No conoce Blender.
- **Consumidor** (`blender_consumer_modal.py`): solo escucha UDP y aplica rotaciones.
  No conoce OpenCV ni MediaPipe.
- **Contrato**: el JSON `pose_v2`. Cualquier productor que respete el esquema puede
  reemplazar al emisor; por eso `test_udp_fullbody.py` inyecta paquetes falsos sin cámara.
- El socket es no bloqueante y el modal descarta paquetes acumulados, quedándose solo
  con el último; así la latencia no crece aunque Blender se retrase.

### 11.7 Serialización JointState
El archivo `teleop_joint_state_payload.json` usa la convención
`sensor_msgs/msg/JointState`:

```json
{"header": {...}, "name": [...], "position": [...], "velocity": [], "effort": []}
```

`position` contiene el ángulo en radianes de cada hueso, con nombres normalizados
`upperarm_l`, `lowerleg_r`, `thumb_01_l`, etc., compatibles con URDF.

