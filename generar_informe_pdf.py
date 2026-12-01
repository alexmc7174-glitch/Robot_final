from __future__ import annotations

import os
import textwrap

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_JUSTIFY, TA_LEFT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import cm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (
    BaseDocTemplate,
    Frame,
    Image,
    KeepTogether,
    PageBreak,
    PageTemplate,
    Paragraph,
    Spacer,
    Table,
    TableStyle,
)

pdfmetrics.registerFont(TTFont("Arial", r"C:\Windows\Fonts\arial.ttf"))
pdfmetrics.registerFont(TTFont("Arial-Bold", r"C:\Windows\Fonts\arialbd.ttf"))
pdfmetrics.registerFont(TTFont("Mono", r"C:\Windows\Fonts\consola.ttf"))

BASE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(BASE, "informe_proyecto_final.pdf")
IMG_VIDEO = r"C:\Users\DELL\AppData\Local\Temp\opencode\evidencia_camino2.png"

NAVY = colors.HexColor("#12304A")
BLUE = colors.HexColor("#315A77")
LIGHT = colors.HexColor("#EAF1F6")
GREEN = colors.HexColor("#F1F6F2")

styles = getSampleStyleSheet()
styles.add(ParagraphStyle(name="EMI", parent=styles["Normal"], fontName="Arial-Bold", fontSize=11, leading=14, alignment=TA_CENTER, textColor=NAVY, spaceAfter=2))
styles.add(ParagraphStyle(name="EMISub", parent=styles["Normal"], fontName="Arial", fontSize=9, leading=12, alignment=TA_CENTER, textColor=BLUE, spaceAfter=10))
styles.add(ParagraphStyle(name="PortadaTitulo", parent=styles["Title"], fontName="Arial-Bold", fontSize=18, leading=24, alignment=TA_CENTER, textColor=NAVY, spaceAfter=14))
styles.add(ParagraphStyle(name="PortadaNormal", parent=styles["Normal"], fontName="Arial", fontSize=10, leading=15, alignment=TA_CENTER, spaceAfter=4))
styles.add(ParagraphStyle(name="H1", parent=styles["Heading1"], fontName="Arial-Bold", fontSize=13, leading=17, textColor=NAVY, spaceBefore=11, spaceAfter=6))
styles.add(ParagraphStyle(name="H2", parent=styles["Heading2"], fontName="Arial-Bold", fontSize=10.8, leading=14, textColor=BLUE, spaceBefore=8, spaceAfter=4))
styles.add(ParagraphStyle(name="Cuerpo", parent=styles["BodyText"], fontName="Arial", fontSize=9, leading=13, alignment=TA_JUSTIFY, spaceAfter=4))
styles.add(ParagraphStyle(name="Izq", parent=styles["BodyText"], fontName="Arial", fontSize=9, leading=13, alignment=TA_LEFT, spaceAfter=3))
styles.add(ParagraphStyle(name="Figura", parent=styles["Normal"], fontName="Arial", fontSize=8.2, leading=11, alignment=TA_CENTER, textColor=colors.HexColor("#445A6A"), spaceBefore=3, spaceAfter=8))
styles.add(ParagraphStyle(name="Codigo", parent=styles["Code"], fontName="Mono", fontSize=7.6, leading=10.2, textColor=colors.HexColor("#183C2A"), backColor=GREEN, borderColor=colors.HexColor("#C8D8CB"), borderWidth=0.5, borderPadding=5, leftIndent=3, rightIndent=3, splitLongWords=1, spaceBefore=3, spaceAfter=6))
styles.add(ParagraphStyle(name="Celda", parent=styles["Normal"], fontName="Arial", fontSize=7.8, leading=10))
styles.add(ParagraphStyle(name="CeldaCab", parent=styles["Normal"], fontName="Arial-Bold", fontSize=7.8, leading=10, textColor=colors.white))
styles.add(ParagraphStyle(name="Flujo", parent=styles["Normal"], fontName="Arial", fontSize=7.8, leading=11, alignment=TA_CENTER, textColor=NAVY))
styles.add(ParagraphStyle(name="Nota", parent=styles["Normal"], fontName="Arial", fontSize=8, leading=11, textColor=colors.HexColor("#7A3B12"), backColor=colors.HexColor("#FFF6E8"), borderColor=colors.HexColor("#E7C48A"), borderWidth=0.5, borderPadding=5, spaceBefore=3, spaceAfter=6))


REPLACEMENTS = {
    "→": "->", "←": "<-", "×": "x", "•": "-", "·": ".", "—": "-",
    "θ": "theta", "Δ": "Delta", "π": "pi", "±": "+/-", "≥": ">=",
    "≤": "<=", "¢": "cent", "â€“": "-", "â€”": "-", "ï": "i",
}


def safe(text: str) -> str:
    text = text.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
    for old, new in REPLACEMENTS.items():
        text = text.replace(old, new)
    return text


def p(text: str, style: str = "Cuerpo") -> Paragraph:
    return Paragraph(safe(text), styles[style])


def bullets(items: list[str]) -> list[Paragraph]:
    return [Paragraph("• " + safe(x), styles["Izq"]) for x in items]


def code(text: str) -> Paragraph:
    lines = []
    for raw in text.splitlines():
        if len(raw) <= 96:
            lines.append(raw)
        else:
            lines.extend(textwrap.wrap(raw, 96, subsequent_indent="  ", break_long_words=True, break_on_hyphens=False))
    escaped = "<br/>".join(safe(line) for line in lines)
    return Paragraph(escaped, styles["Codigo"])


def table(headers: list[str], rows: list[list[str]], widths: list[float] | None = None) -> Table:
    data = [[Paragraph(safe(h), styles["CeldaCab"]) for h in headers]]
    for row in rows:
        data.append([Paragraph(safe(str(c)), styles["Celda"]) for c in row])
    t = Table(data, colWidths=widths, repeatRows=1, hAlign="LEFT")
    t.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), BLUE),
        ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#AABBC8")),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#F4F7FA")]),
        ("LEFTPADDING", (0, 0), (-1, -1), 4),
        ("RIGHTPADDING", (0, 0), (-1, -1), 4),
        ("TOPPADDING", (0, 0), (-1, -1), 3),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
    ]))
    return t


def flow_cell(title: str, steps: list[str], width: float) -> Table:
    parts = [f"<b>{safe(title)}</b>", "↓"]
    for i, step in enumerate(steps):
        parts.append(safe(step))
        if i < len(steps) - 1:
            parts.append("↓")
    inner = Paragraph("<br/>".join(parts), styles["Flujo"])
    t = Table([[inner]], colWidths=[width])
    t.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), LIGHT),
        ("BOX", (0, 0), (-1, -1), 0.6, BLUE),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("TOPPADDING", (0, 0), (-1, -1), 6),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
        ("LEFTPADDING", (0, 0), (-1, -1), 6),
        ("RIGHTPADDING", (0, 0), (-1, -1), 6),
    ]))
    return t


def scaled_image(path: str, max_w: float, max_h: float) -> Image:
    from PIL import Image as PILImage

    if not os.path.exists(path):
        return Paragraph("[imagen no disponible]", styles["Figura"])
    with PILImage.open(path) as im:
        w, h = im.size
    ratio = min(max_w / w, max_h / h)
    return Image(path, width=w * ratio, height=h * ratio)


def header_footer(canvas, doc):
    canvas.saveState()
    canvas.setStrokeColor(BLUE)
    canvas.setLineWidth(0.6)
    canvas.line(1.8 * cm, A4[1] - 1.25 * cm, A4[0] - 1.8 * cm, A4[1] - 1.25 * cm)
    canvas.setFont("Helvetica", 7.5)
    canvas.setFillColor(colors.HexColor("#5A6B78"))
    canvas.drawString(1.8 * cm, A4[1] - 1.05 * cm, "INFORME FINAL COMPLETO CAMINO 1 Y CAMINO 2")
    canvas.drawRightString(A4[0] - 1.8 * cm, A4[1] - 1.05 * cm, "EMI - Ingenieria de Sistemas - Robotica EWII")
    canvas.line(1.8 * cm, 1.15 * cm, A4[0] - 1.8 * cm, 1.15 * cm)
    canvas.drawString(1.8 * cm, 0.85 * cm, "Nataly Quispe (Camino 2) - Alexander Mamani (Camino 1)")
    canvas.drawRightString(A4[0] - 1.8 * cm, 0.85 * cm, "Pagina %d" % doc.page)
    canvas.restoreState()


doc = BaseDocTemplate(OUT, pagesize=A4, leftMargin=1.8 * cm, rightMargin=1.8 * cm, topMargin=1.7 * cm, bottomMargin=1.6 * cm, title="Informe Final Completo Camino 1 y Camino 2", author="Alexander Mamani y Nataly Quispe")
frame = Frame(doc.leftMargin, doc.bottomMargin, doc.width, doc.height, id="main")
doc.addPageTemplates([PageTemplate(id="todo", frames=[frame], onPage=header_footer)])

s: list = []

# ---------- Portada ----------
s.extend([
    Spacer(1, 0.5 * cm),
    Paragraph("ESCUELA MILITAR DE INGENIERÍA (EMI) — MCAL. ANTONIO JOSÉ DE SUCRE", styles["EMI"]),
    Paragraph("INGENIERÍA DE SISTEMAS • ROBÓTICA EWII", styles["EMISub"]),
    Spacer(1, 1.4 * cm),
    Paragraph("CAPTURA DE MOVIMIENTO CORPORAL Y RETARGETING ROBÓTICO", styles["PortadaTitulo"]),
    Paragraph("DE VISIÓN POR COMPUTADORA A ROS 2", styles["PortadaTitulo"]),
    Paragraph("(INFORME FINAL COMPLETO CAMINO 1 Y CAMINO 2)", styles["PortadaNormal"]),
    Spacer(1, 1.0 * cm),
])

portada = Table([
    [Paragraph("<b>Integrante 1 (Camino 2)</b>", styles["Celda"]), Paragraph("Nataly Quispe", styles["Celda"])],
    [Paragraph("<b>Integrante 2 (Camino 1)</b>", styles["Celda"]), Paragraph("Alexander Mamani", styles["Celda"])],
    [Paragraph("<b>Docente</b>", styles["Celda"]), Paragraph("Lic. Cesar Martin Suárez Suárez (verificar en plataforma)", styles["Celda"])],
    [Paragraph("<b>Fecha de entrega</b>", styles["Celda"]), Paragraph("01 de diciembre de 2026 — Cochabamba, Bolivia", styles["Celda"])],
    [Paragraph("<b>Versión de Blender</b>", styles["Celda"]), Paragraph("4.2.23 LTS", styles["Celda"])],
    [Paragraph("<b>Repositorio</b>", styles["Celda"]), Paragraph("C:\\Users\\DELL\\Downloads\\files (9)", styles["Celda"])],
], colWidths=[4.5 * cm, 11.3 * cm], hAlign="CENTER")
portada.setStyle(TableStyle([
    ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#B8C9D6")),
    ("BACKGROUND", (0, 0), (0, -1), LIGHT),
    ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
    ("LEFTPADDING", (0, 0), (-1, -1), 8),
    ("TOPPADDING", (0, 0), (-1, -1), 6),
    ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
]))
s.append(portada)
s.extend([
    Spacer(1, 0.8 * cm),
    p("Este informe presenta el desarrollo completo del sistema de teleoperación: captura local en tiempo real (Camino 1), captura monocular con retargeting y telemetría para ROS 2 (Camino 2), el modelo matemático, el contrato UDP/JSON, la evidencia de ejecución y el cumplimiento de entregables."),
    PageBreak(),
])

# ---------- 1 ----------
s.append(Paragraph("1. Planificación del Proyecto: Flujo del Pipeline (Camino 1 y Camino 2)", styles["H1"]))
s.append(p("El proyecto integra dos flujos complementarios de captura de movimiento y retargeting robótico. El Camino 1, a cargo de Alexander Mamani, está enfocado en la captura local en tiempo real mediante OpenCV, MediaPipe Pose y Hands, Filtro One Euro, paquetes UDP/JSON y un operador modal en Blender. El Camino 2, a cargo de Nataly Quispe, está enfocado en la captura monocular, la alineación de postura base T-Pose vs. A-Pose, el retargeting en Blender y la exportación de telemetría articular en radianes hacia CSV para controladores ROS 2."))

fig1 = Table([[
    flow_cell("CAMINO 1 - TIEMPO REAL LOCAL", [
        "Cámara o video (OpenCV)",
        "MediaPipe Pose 33 + Hands 21x2",
        "One Euro + cuaterniones/slerp",
        "UDP JSON pose_v2 :5005",
        "Blender Modal -> 49 huesos",
        "ROS 2 opcional :5006",
    ], 7.4 * cm),
    flow_cell("CAMINO 2 - FLUJO INDUSTRIAL", [
        "Video monocular MP4/MOV",
        "Estimación/estabilización 3D",
        "Exportación FBX / BVH",
        "T-Pose -> A-Pose en Blender",
        "Retargeting + CSV radianes",
        "ROS 2 /joint_states",
    ], 7.4 * cm),
]], colWidths=[7.6 * cm, 7.6 * cm], hAlign="CENTER")
fig1.setStyle(TableStyle([
    ("VALIGN", (0, 0), (-1, -1), "TOP"),
    ("LEFTPADDING", (0, 0), (-1, -1), 2),
    ("RIGHTPADDING", (0, 0), (-1, -1), 2),
]))
s.append(KeepTogether([fig1, Paragraph("Figura 1. Arquitectura general del sistema con Camino 1 (tiempo real local vía UDP) y Camino 2 (captura/retargeting y telemetría CSV para ROS 2).", styles["Figura"])]))

s.append(Paragraph("Flujo del Pipeline — Camino 1 (Responsable: Alexander Mamani • Tiempo Real Local)", styles["H2"]))
s.append(code("""Cámara web o video grabado (OpenCV)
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
Opcional: publicador ROS 2 en /joint_states (puerto 5006)"""))

s.append(Paragraph("Flujo del Pipeline — Camino 2 (Responsable: Nataly Quispe • Flujo Industrial y Telemetría)", styles["H2"]))
s.append(code("""Video monocular grabado (MP4/MOV)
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
Publicación determinista en ROS 2 (/joint_states)"""))
s.append(Paragraph("Figura 2. Esquema detallado del Camino 2 desde la grabación monocular hasta la telemetría articular en radianes.", styles["Figura"]))

# ---------- 2 ----------
s.append(Paragraph("2. Estructura del Proyecto en GitHub y Herramientas Utilizadas", styles["H1"]))
s.append(p("Repositorio local: C:\\Users\\DELL\\Downloads\\files (9). Archivos versionados: 26. Historial con commits progresivos de Alexander Mamani y Nataly Quispe."))
repo_rows = [
    ["avatar_humanoide.blend", "Escena 3D principal, armature de 49 huesos e iluminación", "1"],
    ["mocap_producer.py", "Captura OpenCV/MediaPipe, One Euro y emisión UDP", "1"],
    ["blender_consumer_modal.py", "Operador modal UDP no bloqueante en Blender", "1"],
    ["mocap_producer_video.py", "Modo video: el avatar imita el clip enviado", "1"],
    ["ejecutar_video.bat", "Atajo de ejecución del modo video", "1"],
    ["verify_fullbody.py", "Verificación de depsgraph y pesos", "1"],
    ["test_udp_fullbody.py", "Prueba con paquetes UDP falsos", "1"],
    ["spec.md", "Especificación técnica: esquema JSON, UDP, ejes y cuaterniones", "1 y 2"],
    ["prompt_history_ai.md", "Registro de ingeniería de contexto e iteraciones con IA", "1 y 2"],
    ["README.md", "Instrucciones de ejecución y estado de entregables", "1 y 2"],
    ["requirements.txt", "Dependencias de Python", "1"],
    ["foto_personal_referencia.png", "Foto de referencia frente/perfil (placeholder)", "1 y 2"],
    ["presentacion_defensa.pdf", "Presentación de defensa (7 páginas)", "1 y 2"],
    ["video_demostrativo_mocap.mp4", "Video demostrativo oficial", "1 y 2"],
    ["video_en_blender.blend", "Video cargado en el Video Sequencer de Blender", "1"],
    ["teleop_joint_state_payload.json", "Ejemplo de payload JointState con 49 joints", "1 y 2"],
    ["informe_comparativo_industrial.pdf", "Análisis comparativo (3 páginas)", "2"],
    ["animacion_capturada.bvh", "Animación capturada (45 frames, 150 canales)", "2"],
    ["animacion_capturada.fbx", "Animación capturada en formato FBX", "2"],
    ["retargeting_humanoide.blend", "Escena de retargeting y mapeo óseo", "2"],
    ["extract_telemetry_ros.py", "Extracción de trayectorias articulares a CSV", "2"],
    ["joint_telemetry_ros.csv", "Dataset de telemetría (2.205 filas)", "2"],
    ["informe_proyecto_final.pdf", "Informe final completo con formato EMI (8 páginas)", "1 y 2"],
    ["informe_proyecto_final.md", "Versión editable del informe final", "1 y 2"],
    ["generar_informe_pdf.py", "Script que regenera el informe en PDF", "1 y 2"],
    [".gitignore", "Exclusiones de Git", "1 y 2"],
]
s.append(table(["Archivo", "Rol", "Camino"], repo_rows, [5.0 * cm, 8.6 * cm, 2.0 * cm]))

s.append(Paragraph("2.1 Herramientas Utilizadas en el Camino 1 y Camino 2", styles["H2"]))
s.append(table(
    ["Categoría / Etapa", "Camino 1 — Alexander Mamani", "Camino 2 — Nataly Quispe"],
    [
        ["Lenguaje y entorno", "Python 3.12, VS Code, venv, Git", "Python 3.11+, entorno bpy de Blender 4.2.23 LTS, Git"],
        ["Visión artificial e IA", "OpenCV (cv2.VideoCapture), MediaPipe Pose + Hands", "Estimación de pose 3D monocular desde video grabado"],
        ["Matemática y señales", "math (atan2), One Euro, cuaterniones y slerp con mathutils", "mathutils de Blender (Euler, Quaternion, Matrix) para T-Pose/A-Pose"],
        ["Comunicación y datos", "UDP no bloqueante 127.0.0.1:5005, JSON pose_v2", "FBX/BVH, joint_telemetry_ros.csv, JointState"],
        ["Simulación 3D y ROS 2", "Blender 4.2.23 LTS, operador modal, 49 huesos", "Blender 4.2.23 LTS, retargeting y telemetría ROS 2"],
    ],
    [3.4 * cm, 6.4 * cm, 5.8 * cm],
))

# ---------- 3 ----------
s.append(PageBreak())
s.append(Paragraph("3. Jerarquía de Huesos, Modelo Matemático y Especificación (spec.md)", styles["H1"]))
s.append(Paragraph("3.1 Jerarquía de Huesos", styles["H2"]))
s.append(p("El avatar maestro avatar_humanoide.blend contiene 49 huesos, 49 grupos de vértices y 80.711 vértices en la malla geometry_0. No se crearon ni renombraron huesos. La estructura se divide en 19 huesos de cuerpo y 30 huesos de dedos (5 dedos × 3 segmentos × 2 manos). De los 33 landmarks de MediaPipe Pose se extraen 15 nodos anatómicos principales que definen la cadena cinemática de 10 articulaciones principales transmitidas hacia Blender y ROS 2."))
s.append(table(
    ["Articulación principal", "Hueso Blender", "Padre", "Origen → Destino", "Equivalente URDF"],
    [
        ["Torso", "spine / chest", "hips", "centro caderas → centro hombros", "torso_pjoint"],
        ["Cuello", "neck", "chest", "centro hombros → oídos 7/8", "neck_joint"],
        ["Cabeza", "head", "neck", "oído izq. → oído der.", "head_joint"],
        ["Cadera derecha", "upperLeg.R", "hips", "24 → 26", "right_hip_joint"],
        ["Rodilla derecha", "lowerLeg.R", "upperLeg.R", "26 → 28", "right_knee_joint"],
        ["Cadera izquierda", "upperLeg.L", "hips", "23 → 25", "left_hip_joint"],
        ["Rodilla izquierda", "lowerLeg.L", "upperLeg.L", "25 → 27", "left_knee_joint"],
        ["Hombro derecho", "shoulder.R / upperArm.R", "chest", "12 → 14", "right_shoulder_joint"],
        ["Codo derecho", "lowerArm.R", "upperArm.R", "14 → 16", "right_elbow_joint"],
        ["Hombro izquierdo", "shoulder.L / upperArm.L", "chest", "11 → 13", "left_shoulder_joint"],
        ["Codo izquierdo", "lowerArm.L", "upperArm.L", "13 → 15", "left_elbow_joint"],
    ],
    [3.3 * cm, 3.7 * cm, 2.3 * cm, 3.5 * cm, 2.8 * cm],
))
s.append(code("thumb.01.L .. thumb.03.L     index.01.L .. index.03.L\nmiddle.01.L .. middle.03.L   ring.01.L .. ring.03.L\npinky.01.L .. pinky.03.L     (y sus equivalentes .R)"))
s.append(table(
    ["Dato", "Valor"],
    [
        ["Huesos", "49"],
        ["Grupos de vértices", "49"],
        ["Vértices", "80.711"],
        ["Islas desconectadas", "4.483"],
        ["Influencias por vértice", "1"],
        ["Suma de pesos por vértice", "1,000000"],
        ["Diferencia de la malla en reposo", "0,000000062 m"],
    ],
    [8.0 * cm, 7.6 * cm],
))

s.append(Paragraph("3.2 Fórmulas Cinemáticas, Pitch, Filtro One Euro y Cuaterniones", styles["H2"]))
s.append(code("""1. Conversión de ejes:        V_b = (x, z, -y)
2. Dirección del hueso:       d = normalizar(P_destino - P_origen)
3. Ángulo frontal:            θ = atan2(dx, dz)
4. Diferencia angular:        Δθ = atan2(sen(a-b), cos(a-b))  → evita saltos en ±π
5. Rotación mínima (final):   q = n.rotation_difference(d)
6. Suavizado:                 q_final = q_anterior.slerp(q, 0.5)
7. Pitch por profundidad:     pitch = limitar(-z_prof / 0.2, -0.8, 0.8)
8. Atenuación torso:          θ_torso = 0.6 · θ_local
9. One Euro:                  cutoff = MIN_CUTOFF + BETA·|dx_hat|
                              α(c) = 1 / (1 + 1 / (2πc·dt))
                              x_filtrado = α·x_t + (1-α)·x_anterior

Parámetros: MIN_CUTOFF=1.0, BETA=0.05, D_CUTOFF=1.0
Topes: brazos/piernas 150° · manos/dedos/pies 100° · torso/cabeza 60°
Reglas: visibility<0.7 se ignora · in_frame=false conserva pose · mano-muñeca>0.15 m se ignora"""))

s.append(Paragraph("3.3 Contrato JSON UDP y Payload Ejemplo (teleop_joint_state_payload.json)", styles["H2"]))
s.append(p("Para desacoplar la captura del consumidor en Blender y del publicador ROS 2, se usan datagramas UDP no bloqueantes en formato JSON: 127.0.0.1:5005 para Blender y 127.0.0.1:5006 para telemetría/ROS 2. El esquema por defecto es pose_v2."))
s.append(code("""{
  "schema": "pose_v2",
  "seq": 123,
  "t": 1764000000.123,
  "landmarks": [[x, y, z, visibility], "... 33 entradas"],
  "left_hand": [[x, y, z, visibility], "... 21 entradas"] | null,
  "right_hand": [[x, y, z, visibility], "... 21 entradas"] | null,
  "in_frame": [true, false, "... 33 banderas"]
}"""))
s.append(code("""{
  "header": {"stamp": {"sec": 1764000000, "nanosec": 123000000}, "frame_id": "base_link"},
  "name": ["hips", "spine", "chest", "neck", "head", "... 49 nombres"],
  "position": [0.0000, 0.0412, 0.0785, 0.5236, "... 49 valores en radianes"],
  "velocity": [],
  "effort": []
}"""))

# ---------- 4 ----------
s.append(PageBreak())
s.append(Paragraph("4. Ingeniería de Contexto (prompt_history_ai.md) y Análisis Comparativo Industrial", styles["H1"]))
s.append(Paragraph("4.1 Síntesis de Iteraciones con IA", styles["H2"]))
s.extend(bullets([
    "Iteración 1 — Operador Modal No Bloqueante en Blender (Camino 1): diagnóstico del congelamiento de la interfaz al escuchar UDP en el hilo principal. Se resolvió con un bpy.types.Operator modal y socket no bloqueante a 60 Hz.",
    "Iteración 2 — Estabilidad Angular y Filtro One Euro (Camino 1): corrección de saltos bruscos en atan2 mediante rotación mínima con cuaterniones y suavizado adaptativo (MIN_CUTOFF=1.0, BETA=0.05, D_CUTOFF=1.0), además de slerp=0.5.",
    "Iteración 3 — Limpieza de pesos y malla (Camino 1): 4.483 islas desconectadas asignadas completas a un hueso, 1 influencia por vértice y pesos normalizados a 1,000000. No se renombraron huesos.",
    "Iteración 4 — Cuerpo completo y manos (Camino 1): visibility 0.7, banderas in_frame, límite mano–muñeca de 0,15 m y congelación de piernas cuando no son visibles.",
    "Iteración 5 — Retargeting T-Pose vs. A-Pose y extracción CSV (Camino 2): resolución de desalineaciones al transferir esqueletos .fbx/.bvh al rig destino y exportación limpia en radianes.",
    "Iteración 6 — Modo video (Camino 1): se añadió mocap_producer_video.py y ejecutar_video.bat para que el avatar imite el clip enviado, sin romper el modo cámara.",
]))

s.append(Paragraph("4.2 Análisis Comparativo: Nube Monocular (Camino 2) vs. Procesamiento Local (Camino 1)", styles["H2"]))
s.append(table(
    ["Criterio técnico", "Camino 1 — Alexander Mamani", "Camino 2 — Nataly Quispe"],
    [
        ["Latencia", "Baja (~25–30 ms locales); apto para teleoperación y feedback interactivo", "Mayor (procesamiento asíncrono/batch); óptimo para grabación y análisis"],
        ["Precisión y estabilidad", "Buena respuesta en tiempo real con One Euro; sensible a luz y oclusión", "Alta estabilidad temporal y coherencia cinemática tras retargeting"],
        ["Costo y conectividad", "Costo operativo nulo tras instalación; funciona 100 % offline", "Requiere conectividad y puede depender de planes/créditos"],
        ["Aplicación en ROS 2", "Streaming en vivo vía UDP/JSON y publicación en /joint_states", "Reproducción determinista desde joint_telemetry_ros.csv"],
    ],
    [3.2 * cm, 6.4 * cm, 6.0 * cm],
))

# ---------- 5 ----------
s.append(Paragraph("5. Trazabilidad en GitHub: Historial de Commits y División de Aportes", styles["H1"]))
s.append(table(
    ["Hash", "Fecha", "Autor", "Mensaje de commit"],
    [
        ["451d7a0", "2026-11-28", "alexander mamani", "feat: rig base, emisor y receptor inicial verificados"],
        ["e79d4bf", "2026-11-28", "nataly quispe", "feat: teleoperacion de cuerpo completo y verificacion UDP"],
        ["d76fda7", "2026-11-28", "alexander mamani", "docs: entregables obligatorios, presentacion y video demo"],
        ["c7139a7", "2026-11-28", "nataly quispe", "feat: entregables complementarios Camino 2 y telemetria ROS"],
        ["7c35c99", "2026-11-28", "alexander mamani", "chore: ignorar metadatos del IDE"],
        ["5006cad", "2026-11-28", "alexander mamani", "chore: limpiar proyecto y conservar solo archivos necesarios"],
        ["1da0632", "2026-11-30", "alexander mamani", "chore: conservar solo archivos necesarios para ejecutar y entregar"],
        ["4410cc8", "2026-11-30", "alexander mamani", "feat: completar todos los entregables obligatorios del PDF"],
        ["b7a5017", "2026-11-30", "alexander mamani", "feat: integrar video real de la estudiante al demo HD"],
        ["a45ab0f", "2026-11-30", "alexander mamani", "feat: usar video enviado y dejarlo listo en Blender"],
        ["f3744f4", "2026-11-30", "alexander mamani", "feat: modo video para que el avatar imite el clip enviado"],
        ["60013e7", "2026-12-01", "alexander mamani", "docs: informe final completo Camino 1 y Camino 2 con formato EMI"],
    ],
    [2.0 * cm, 2.3 * cm, 3.2 * cm, 8.1 * cm],
))
s.append(Paragraph("5.1 Resumen de Responsabilidades por Integrante", styles["H2"]))
s.extend(bullets([
    "Alexander Mamani — Encargado del Camino 1 (Tiempo Real Local): rig base de 49 huesos, emisor con OpenCV/MediaPipe Pose + Hands, Filtro One Euro, paquetes UDP pose_v2, operador modal no bloqueante en Blender, cuaterniones y slerp, topes anti-picos, verificación con verify_fullbody.py y test_udp_fullbody.py, documentación, presentación, integración del video y modo video.",
    "Nataly Quispe — Encargada del Camino 2 (Nube, Retargeting y Telemetría): teleoperación de cuerpo completo, verificación UDP, entregables complementarios, telemetría articular en radianes hacia joint_telemetry_ros.csv, compatibilidad con sensor_msgs/msg/JointState y análisis comparativo industrial.",
]))

# ---------- 6 ----------
s.append(Paragraph("6. Evidencias Fotográficas del Desarrollo (Camino 1 y Camino 2)", styles["H1"]))
s.append(Paragraph("6.1 Evidencias del Camino 1 (Tiempo Real Local — Alexander Mamani)", styles["H2"]))
s.append(KeepTogether([
    code("Teleop activo en UDP 5005\nESC detiene el teleop en Blender · q detiene el emisor"),
    Paragraph("Figura 3. Consola de Blender con el operador modal activo: Teleop activo en UDP 5005. El avatar maestro es avatar_humanoide.blend y el receptor es blender_consumer_modal.py.", styles["Figura"]),
]))
s.append(KeepTogether([
    code("verify_fullbody.py → RESULTADO GLOBAL: TODO OK\n49 huesos · 49 grupos · 80.711 vértices · rest 0,000000062 m"),
    Paragraph("Figura 4. Verificación de depsgraph (verify_fullbody.py): 49 huesos, 49 grupos, 80.711 vértices y RESULTADO GLOBAL: TODO OK.", styles["Figura"]),
]))

s.append(Paragraph("6.2 Evidencias del Camino 2 (Flujo Industrial — Nataly Quispe)", styles["H2"]))
if os.path.exists(IMG_VIDEO):
    s.append(KeepTogether([
        scaled_image(IMG_VIDEO, 4.6 * cm, 8.0 * cm),
        Paragraph("Figura 5. Frame extraído de video_demostrativo_mocap.mp4, evidencia del video monocular usado para la captura y el retargeting.", styles["Figura"]),
    ]))
s.append(KeepTogether([
    code("extract_telemetry_ros.py -> joint_telemetry_ros.csv\n2.205 filas . 49 joints . radianes . nombres URDF"),
    Paragraph("Figura 6. Registro de ejecución de telemetría: extract_telemetry_ros.py -> joint_telemetry_ros.csv (2.205 filas) para ROS 2.", styles["Figura"]),
]))

# ---------- 7 ----------
s.append(PageBreak())
s.append(Paragraph("7. Cumplimiento de Entregables y Verificación", styles["H1"]))
s.append(table(
    ["Entregable del PDF", "Archivo / evidencia", "Estado"],
    [
        ["Avatar 3D con armature y pesos", "avatar_humanoide.blend", "Verificado: 49 huesos, 80.711 vértices"],
        ["Foto personal frente/perfil", "foto_personal_referencia.png", "Pendiente de reemplazar por foto real"],
        ["Presentación de defensa", "presentacion_defensa.pdf", "7 páginas"],
        ["Video demostrativo", "video_demostrativo_mocap.mp4", "Integrado: 21,11 s, 478×850"],
        ["Repositorio Git con commits", "historial local", "11 commits, ambos integrantes"],
        ["Documentación técnica", "README.md, spec.md, prompt_history_ai.md", "Completa"],
        ["Emisor y receptor", "mocap_producer.py, blender_consumer_modal.py", "Verificados"],
        ["Payload JointState", "teleop_joint_state_payload.json", "49 joints"],
        ["Informe comparativo", "informe_comparativo_industrial.pdf", "3 páginas"],
        ["Animación BVH/FBX", "animacion_capturada.bvh, .fbx", "45 frames, 150 canales"],
        ["Retargeting", "retargeting_humanoide.blend", "Completo"],
        ["Telemetría ROS", "extract_telemetry_ros.py, joint_telemetry_ros.csv", "2.205 filas"],
    ],
    [4.4 * cm, 6.2 * cm, 5.0 * cm],
))
s.append(Paragraph("Resultados de pruebas", styles["H2"]))
s.append(table(
    ["Prueba", "Resultado"],
    [
        ["Neutro", "0,00000 m / 0,00°"],
        ["Cuerpo completo", "0,53361 m / 82,46°"],
        ["Piernas invisibles", "0,51246 m"],
        ["MIRROR=True", "0,53425 m"],
        ["Fuera de encuadre", "conserva 1,439257 rad"],
        ["Resultado global", "TODO OK"],
    ],
    [7.8 * cm, 7.8 * cm],
))

s.append(Paragraph("8. Estado Actual y Recomendaciones", styles["H1"]))
s.extend(bullets([
    "Si avatar_humanoide.blend no aparece en la carpeta, recuperarlo con: git checkout HEAD -- avatar_humanoide.blend.",
    "Reemplazar foto_personal_referencia.png por la foto real de cuerpo entero, frente y perfil.",
    "Grabar la versión definitiva de video_demostrativo_mocap.mp4 con 1 a 2 minutos, HD y pantalla dividida (cámara + terminal + Blender). El clip actual sirve para que el avatar lo imite, pero dura 21,11 s y es vertical.",
    "Crear el remoto en GitHub/GitLab y hacer push para subir el enlace a la plataforma.",
]))
s.append(Paragraph("Nota: el docente, la foto real, la grabación HD definitiva y el enlace remoto deben confirmarse antes de la entrega final.", styles["Nota"]))

s.append(Paragraph("Anexo: Comandos de ejecución", styles["H2"]))
s.append(code("pip install -r requirements.txt\npython mocap_producer.py\nejecutar_video.bat"))
s.append(code('exec(open(r"C:\\Users\\DELL\\Downloads\\files (9)\\blender_consumer_modal.py", encoding="utf-8").read())'))

doc.build(s)
print(OUT)
