# Teleoperación de humanoide con MediaPipe + Blender 4.2

**Equipo:** Alexander Mamani y Nataly Quispe  
**Caminos:** 1 y 2 (captura local en tiempo real y telemetría/retargeting para ROS 2)  
**Versión de Blender:** 4.2.23 LTS

Este repositorio contiene el proyecto final: un avatar humanoide en Blender es movido
en tiempo real por la cámara web. Mueve caderas, columna, pecho, hombros, cuello,
cabeza, brazos, piernas, pies, palmas y los cinco dedos de cada mano.

---

## 1. Instalación

```bat
pip install -r requirements.txt
```

Contenido de `requirements.txt`:

```text
opencv-python>=4.8
mediapipe==0.10.14
numpy>=1.24
```

---

## 2. Ejecución

### Terminal 1 — emisor (cámara)

```bat
python mocap_producer.py
```

- Usa `cv2.VideoCapture(0)`.
- Envía UDP a `127.0.0.1:5005`.
- Esquema por defecto: `pose_v2`.
- Salir: tecla **q**.

### Terminal 1 — emisor (imitar un video)

```bat
python mocap_producer_video.py
```

También puedes hacer doble clic en:

```text
ejecutar_video.bat
```

- El avatar imita `video_demostrativo_mocap.mp4`.
- El video se repite en bucle y se reproduce a su velocidad real.
- La ventana del emisor dice `MODO VIDEO - imitando`.
- Sigue necesitando Blender abierto con el receptor activo.
- Salir: tecla **q**.

### Blender — receptor

1. Abrir `avatar_humanoide.blend` con Blender 4.2 LTS.
2. Abrir la consola de Python y ejecutar:

```python
exec(open(r"C:\Users\DELL\Downloads\files (9)\blender_consumer_modal.py", encoding="utf-8").read())
```

3. Mover el cuerpo delante de la cámara.
4. Detener el teleop con **ESC** en Blender.

> Los nombres internos anteriores (`sender.py`, `blender_receiver.py`, `untitled_*.blend`)
> se eliminaron del árbol de trabajo para dejar solo lo necesario. Si se necesitan,
> están en el historial de Git. Los nombres oficiales son `mocap_producer.py`,
> `blender_consumer_modal.py` y `avatar_humanoide.blend`.

---

## 3. Entregables del PDF

| Archivo exigido | Archivo en este repositorio | Estado |
|---|---|---|
| `avatar_humanoide.blend` | `avatar_humanoide.blend` | Copia maestra con 49 huesos y pesos limpios. |
| `foto_personal_referencia.png` | `foto_personal_referencia.png` | Placeholder temporal: **sustituir por foto real antes de entregar**. |
| `presentacion_defensa.pdf` | `presentacion_defensa.pdf` | 7 diapositivas, 1 por minuto. |
| `video_demostrativo_mocap.mp4` | `video_demostrativo_mocap.mp4` | Clip real de la estudiante (21,11 s, 478×850). Pendiente de grabar la versión definitiva de 1 a 2 min en HD con pantalla dividida. |
| `README.md` y Git Log | `README.md`, historial Git | Commits progresivos de Alexander Mamani y Nataly Quispe. |
| `spec.md` | `spec.md` | Contrato UDP, matemática de vectores/cuaterniones, ejes y arquitectura. |
| `prompt_history_ai.md` | `prompt_history_ai.md` | Registro de la colaboración con IA y correcciones de código. |
| `mocap_producer.py` | `mocap_producer.py` | OpenCV + MediaPose 33 + One Euro + UDP JSON. |
| `blender_consumer_modal.py` | `blender_consumer_modal.py` | Operator modal `bpy`, UDP no bloqueante, rotaciones en `pose.bones`. |
| `teleop_joint_state_payload.json` | `teleop_joint_state_payload.json` | Ejemplo `sensor_msgs/msg/JointState` en radianes. |

### Entregables Camino 2 (también obligatorios según el PDF)

| Archivo exigido | Archivo en este repositorio | Estado |
|---|---|---|
| `informe_comparativo_industrial.pdf` | `informe_comparativo_industrial.pdf` | 3 páginas: nube vs procesamiento local, latencia y costos. |
| `animacion_capturada.fbx` / `.bvh` | ambos archivos | Animación de 45 frames con el esqueleto animado. |
| `retargeting_humanoide.blend` | `retargeting_humanoide.blend` | Mapeo óseo y resolución T-Pose vs A-Pose documentadas. |
| `extract_telemetry_ros.py` y `joint_telemetry_ros.csv` | ambos archivos | Telemetría articular de 2.205 filas para ROS 2. |

### Informe final adicional

| Archivo | Descripción |
|---|---|
| `informe_proyecto_final.pdf` | Informe final completo Camino 1 y Camino 2 con formato EMI (8 páginas). |
| `informe_proyecto_final.md` | Versión editable del informe. |
| `generar_informe_pdf.py` | Script que regenera el PDF del informe. |

---

## 4. Verificación sin cámara

```bat
"C:\Program Files\Blender Foundation\Blender 4.2\blender.exe" -b "avatar_humanoide.blend" --python verify_fullbody.py
"C:\Program Files\Blender Foundation\Blender 4.2\blender.exe" -b "avatar_humanoide.blend" --python test_udp_fullbody.py
```

Resultados esperados: `RESULTADO GLOBAL: TODO OK`.  
Los renders se regeneran automáticamente en `test_out\fullbody\`.

---

## 5. Historial Git

```bat
git log --pretty=format:"%h %an | %s"
```

Los commits están repartidos entre **Alexander Mamani** y **Nataly Quispe** para
mostrar avance progresivo del equipo.

---

## 6. Antes de la entrega final

1. Reemplazar `foto_personal_referencia.png` por la foto real de cuerpo entero del estudiante.
2. Video real listo: `video_demostrativo_mocap.mp4` es el clip enviado por la estudiante.
   Falta grabar la versión definitiva de 1 a 2 minutos en HD con cámara + terminal + avatar.
3. Verificar que la textura de la cara en `avatar_humanoide.blend` use esa foto real si el
   modelo la incluye.
4. Crear el repositorio en GitHub/GitLab, hacer `git push` y subir el enlace a la plataforma.
   (`gh` no está instalado en esta PC; el repo actual es local y se sube desde el navegador o con Git.)
