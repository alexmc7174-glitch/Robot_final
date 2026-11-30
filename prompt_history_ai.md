# prompt_history_ai.md — Registro de colaboración con IA

**Proyecto:** Teleoperación de humanoide en Blender 4.2 con cámara web  
**Equipo:** Alexander Mamani y Nataly Quispe  
**Rol del estudiante:** Ingeniero de Contexto y revisor técnico  
**Rol de la IA:** apoyo para diagnóstico, generación de scripts, corrección de errores y verificación

Este archivo resume fielmente la conversación de trabajo y muestra cómo se corrigió
el código paso a paso.

---

## 1. Solicitud inicial del usuario

> "Quiero que el humanoide de Blender sea teleoperado por webcam con brazos, manos y
> dedos, sin picos ni torsión, y que todo quede funcional al 100%. No sobrescribas los
> originales y explícame en español con números de línea."

**Contexto entregado a la IA:**
- Archivos: `untitled.blend`, `untitled_hands.blend`, `untitled_fixed.blend`.
- Armature dentro de la escena: objeto `Pose Mode` (no se llama `Armature`).
- Malla: `geometry_0`, con muchas islas desconectadas.
- Emisor: `sender.py` con MediaPipe Pose + Hands y UDP `127.0.0.1:5005`.
- Receptor: `blender_receiver.py` con operador modal.

---

## 2. Diagnóstico inicial (FASE 1)

La IA propuso medir antes de modificar:

1. Delta entre malla evaluada y malla original en reposo.
2. Transformaciones del armature y de la malla.
3. Suma de pesos por vértice.
4. Comportamiento con un paquete UDP donde el codo salía del encuadre con `x=1e6`.

**Resultados encontrados:**
- Delta en reposo: `0.000000062 m`.
- Transformaciones: identidad.
- Suma de pesos: `1.000000`.
- Hueso `upperArm.L` se movía `1.265 rad` y `lowerArm.L` `1.745 rad` con un codo
  fuera de encuadre → causaba salto y torsión.

**Decisión de contexto:** no culpar a los pesos todavía; el fallo principal era la
falta de filtrado de landmarks invisibles en el receptor.

---

## 3. Corrección del rig (FASE 2-3)

**Acción:** crear `fix_final_rig.py` sin tocar originales.

- Se detectaron 4.483 islas desconectadas en `geometry_0`.
- Se redimensionaron los 30 huesos de dedos usando cuantiles reales de la malla.
- Se recalcularon pesos por distancia a segmento `head → tail`.
- Cada isla se asignó completamente a un hueso para evitar estiramientos.
- Máximo 4 influencias, normalización y suavizado previo.
- Salida: `untitled_final.blend`.

**Corrección clave:** los dedos tenían nombres exactos y no se renombraron:
`thumb.01.L..03.L`, `index.01.L..03.L`, `middle.01.L..03.L`,
`ring.01.L..03.L`, `pinky.01.L..03.L` y equivalentes `.R`.

---

## 4. Corrección del receptor

**Problema:** Euler y saltos con landmarks invisibles.

**Cambios aplicados en `blender_receiver.py`:**

- Visibility mínima `0.7`.
- `in_frame` del emisor y rango máximo `MAX_WORLD=3.0`.
- Cuaternión de rotación mínima en vez de Euler.
- Captura de la pose anterior **antes** de sobrescribir `pb.matrix`.
- Topes de ángulo: 150° brazos/piernas, 100° dedos/manos, 60° columna.
- `slerp` 0.5.
- Mano Hands solo si su muñeca está a menos de 0.15 m de Pose 15/16.
- Si piernas invisibles: no mover piernas ni columna.
- Timer modal de 60 Hz con socket no bloqueante.

**Error corregido durante la revisión:** al capturar el cuaternion anterior después de
`pb.matrix = m`, el slerp usaba la pose nueva y los topes no funcionaban. Se movió la
captura a la línea 114 del archivo definitivo.

---

## 5. Corrección del emisor

**Cambios en `sender.py`:**

- `SEND_SCHEMA = "pose_v2"`.
- Uso de `pose_world_landmarks` y `multi_hand_world_landmarks`.
- One Euro para cuerpo y manos.
- `Hands(max_num_hands=2, model_complexity=1)`.
- Asignación izquierda/derecha por muñeca más cercana a Pose 15/16, no por `handedness`.
- Función `in_image()` y banderas `in_frame`.
- Fuera de encuadre → visibility 0.

**Razón:** en imágenes no espejadas, `handedness` de MediaPipe puede venir invertido.

---

## 6. Verificación

Se crearon `verify_final.py` y `test_udp.py`.

**Resultados:**
- `RESTO: max_delta evaluada vs original = 0.000000062 m`.
- `upperArm.L`: dentro 0.19809 m, fuera 0.00000 m, ratio 0.99 → OK.
- `lowerArm.L`: 0.10634 m, fuera 0.00000 m → OK.
- `upperLeg.L`: 0.26303 m, fuera 0.00000 m → OK.
- Paquetes UDP falsos: brazo arriba, puño derecho y piernas invisibles → `TODO OK`.

---

## 7. Nueva solicitud: cuerpo completo

> "Quiero que lo mejores, quiero que se mueva todo el cuerpo, funcional al 100%."

**Acción:** crear copia nueva `untitled_fullbody.blend`, backups `*.bak2` y
`*.bak_pre_fullbody`, sin tocar la versión verificada.

**Mapa óseo medido con Blender:**
- `hips`: eje Z, largo 0.0602.
- `spine`: Z, 0.1004.
- `chest`: Z, 0.1606.
- `neck`: Z, 0.0402.
- `head`: Z, 0.1004.
- `shoulder.L/R`: eje X, 0.1104.
- `foot.L/R`: dirección `(0, -0.936, -0.351)`.
- 49 huesos, 49 grupos de vértices, 80.711 vértices.

**Corrección de diseño:** `aim_bone` solo alinea dirección y no captura yaw de caderas,
pecho ni cabeza. Se añadió `orient_bone`, que rota desde un vector neutro hacia el
objetivo y arrastra los ejes locales del hueso.

**Mapeo nuevo:**
- `hips`: cadera derecha − cadera izquierda (23,24), neutro −X.
- `spine`: centro hombros − centro caderas.
- `chest`: hombro derecho − hombro izquierdo (12,11), neutro −X.
- `shoulder.L/R`: centro hombros → hombro 11/12.
- `neck`: hombros → oídos (7,8), con respaldo nariz/ojos.
- `head`: oído izq. − oído der. (7,8), con respaldo ojos.
- `foot.L/R`: tobillo 27/28 → puntera 30/32.

**Corrección adicional:** con `MIRROR=True`, cambiar índices no basta; también se
invierte X en `P()` y `H()` para que el lado derecho del usuario llegue al robot `.L`.

---

## 8. Verificación final del cuerpo completo

Se crearon `verify_fullbody.py` y `test_udp_fullbody.py`.

**Resultados definitivos:**
- Resto: `0.000000062 m`.
- 49 huesos / 49 grupos / 80.711 vértices → `TODO OK`.
- Neutro: `0.00000 m`, `0.00°`.
- Cuerpo completo: `0.53361 m`, máximo `82.46°`, ningún hueso fuera de tope.
- Piernas invisibles: `0.51246 m`, torso bajo y piernas quietas; brazos/cabeza activos.
- `MIRROR=True`: `upperArm.L` con X positivo → OK.
- Fuera de encuadre: conserva `1.439257 rad` → OK.
- `RESULTADO GLOBAL: TODO OK`.

Las pruebas anteriores `verify_final.py` y `test_udp.py` también volvieron a pasar,
confirmando que no hubo regresión.

---

## 9. Adaptación a los entregables de la universidad

El PDF `entregables.pdf` pedía nombres específicos. La IA ayudó a:

- Copiar `sender.py` → `mocap_producer.py`.
- Copiar `blender_receiver.py` → `blender_consumer_modal.py`.
- Copiar `untitled_fullbody.blend` → `avatar_humanoide.blend`.
- Crear `requirements.txt`, `README.md`, `spec.md` con formulación matemática.
- Crear `presentacion_defensa.pdf` de 7 diapositivas.
- Crear `video_demostrativo_mocap.mp4` de demostración con paneles.
- Crear `teleop_joint_state_payload.json` con convención `JointState`.
- Crear entregables de respaldo del Camino 2; posteriormente se eliminaron del
  árbol final para dejar solo los archivos necesarios.
- Inicializar Git con commits progresivos de Alexander Mamani y Nataly Quispe.

**Observación honesta:** la foto personal y la grabación de video real dependen del
estudiante; se generaron placeholders claramente marcados para reemplazarlos.

---

## 10. Lecciones de ingeniería de contexto

1. Medir antes de modificar: el problema parecía de pesos, pero era de visibilidad.
2. No renombrar huesos: el contrato con el rig y los dedos era crítico.
3. Preservar originales y trabajar siempre sobre copias.
4. Un cambio en el retargeting debe revalidarse con depsgraph **y** con paquetes UDP falsos.
5. Documentar con números de línea permite defender el código en la sustentación.
6. El contrato UDP desacopla productor y consumidor: permite probar sin cámara.
