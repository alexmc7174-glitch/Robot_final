"""
Receptor Blender 4.2 - modal no bloqueante 60 Hz, UDP 127.0.0.1:5005.
Acepta pose_v1 (33 puntos) y pose_v2 (33 + 21 por mano).
Mueve CUERPO COMPLETO: caderas, columna, pecho, hombros, cuello, cabeza,
brazos, piernas, pies, manos y los 5 dedos de cada mano.
Retargeting con CUATERNION de rotacion minima; NUNCA Euler.
Reglas: visibility >= 0.7, fuera de encuadre conserva la ultima pose,
topes 150 brazos/piernas, 100 manos/dedos/pies, 60 torso/cabeza,
slerp 0.5 y mano solo si su muneca esta a < 0.15 m de la muneca del pose.
"""
import bpy, socket, json, math
from mathutils import Vector, Quaternion

PORT = 5005
# Robot mirando a -Y (hacia la camara), con .L en +X:
#   MIRROR=False -> brazo izq. del usuario (x+) mueve brazo izq. del robot (x+).
#   MIRROR=True  -> se intercambian lados y se invierte X; usuario der. -> robot .L.
MIRROR = False
USE_VISIBILITY = 0.7             # < 0.7 se ignora el landmark
MAX_ARM_ANGLE = math.radians(150.0)    # brazos/piernas
MAX_FINGER_ANGLE = math.radians(100.0) # manos/dedos
MAX_FOOT_ANGLE = math.radians(100.0)   # pies
MAX_SPINE_ANGLE = math.radians(60.0)   # columna
MAX_TORSO_ANGLE = math.radians(60.0)   # caderas/pecho/hombros/cuello/cabeza
BLEND = 0.5                      # slerp entre cuaternion anterior y nuevo
HAND_WRIST_MAX = 0.15            # distancia maxima mano-Hands a muneca-Pose (m)
MAX_WORLD = 3.0                  # coordenada absurda => fuera de encuadre

# Neutral en espacio armature: usuario izquierdo esta en +X (MIRROR=False).
NEUTRAL_LR = Vector((-1.0, 0.0, 0.0))  # landmark izq. -> der.
NEUTRAL_RL = Vector(( 1.0, 0.0, 0.0))  # landmark der. -> izq.

# hueso -> (landmark inicial, landmark final) de MediaPipe Pose
CHAINS = {
    "upperArm.L": (11, 13), "lowerArm.L": (13, 15),
    "upperArm.R": (12, 14), "lowerArm.R": (14, 16),
    "upperLeg.L": (23, 25), "lowerLeg.L": (25, 27),
    "upperLeg.R": (24, 26), "lowerLeg.R": (26, 28),
}
# hueso -> (landmark inicial, landmark final) DENTRO de MediaPipe Hands
# 0 muneca; pulgar 1-4; indice 5-8; medio 9-12; anular 13-16; menique 17-20
FINGER_CHAINS = {}
for _side in ("L", "R"):
    for _finger, _first in (("thumb", 1), ("index", 5), ("middle", 9),
                            ("ring", 13), ("pinky", 17)):
        for _seg in (1, 2, 3):
            FINGER_CHAINS["%s.%02d.%s" % (_finger, _seg, _side)] = (
                _first + _seg - 1, _first + _seg)
HAND_ORIENT = {"hand.L": (0, 9), "hand.R": (0, 9)}

ANKLE = {"L": 27, "R": 28}
TOE = {"L": 30, "R": 32}   # 30/32 = left/right foot_index de MediaPipe Pose

SWAP = {11: 12, 12: 11, 13: 14, 14: 13, 15: 16, 16: 15,
        23: 24, 24: 23, 25: 26, 26: 25, 27: 28, 28: 27,
        29: 31, 31: 29, 30: 32, 32: 30,
        7: 8, 8: 7, 1: 4, 4: 1, 2: 5, 5: 2, 3: 6, 6: 3}


def mp_to_blender(p):
    """MediaPipe (x der, y ABAJO, z atras) -> Blender (X der, Y prof, Z ARRIBA)."""
    return Vector((p[0], p[2], -p[1]))


def find_armature():
    for o in bpy.data.objects:
        if o.type == 'ARMATURE':
            return o
    raise RuntimeError("No hay Armature en la escena")


def valid_point(p, in_frame=None):
    """Visibilidad, finitud y rango razonable; in_frame=False viene del emisor."""
    if in_frame is False or p is None or len(p) < 4:
        return False
    try:
        v = float(p[3])
        return (v >= USE_VISIBILITY and all(math.isfinite(float(x)) for x in p[:3])
                and max(abs(float(x)) for x in p[:3]) < MAX_WORLD)
    except (TypeError, ValueError):
        return False


def effective_index(i):
    return SWAP[i] if (MIRROR and i in SWAP) else i


def orient_bone(arm, name, d_world, max_angle, neutral=None):
    """
    Apunta/orienta el hueso con cuaternion de rotacion minima.
    'neutral' es la direccion que tenia el landmark en la pose neutra; al girar
    de neutral a d_world se arrastra tambien el giro alrededor del hueso (yaw),
    algo que aim_bone no puede hacer. NUNCA usa Euler.
    """
    pb = arm.pose.bones.get(name)
    if pb is None or d_world.length < 1e-9:
        return
    inv = arm.matrix_world.to_3x3().inverted()
    d = inv @ d_world
    if d.length < 1e-9:
        return
    d.normalize()

    if neutral is None:
        b = pb.bone
        n = b.tail_local - b.head_local
    else:
        n = neutral.copy() if isinstance(neutral, Vector) else Vector(neutral)
    if n.length < 1e-9:
        return
    n.normalize()

    q = n.rotation_difference(d)          # rotacion minima neutral -> objetivo
    current = pb.matrix_basis.to_quaternion().copy()   # pose anterior (ANTES de sobrescribir)
    b = pb.bone
    m = (q.to_matrix() @ b.matrix_local.to_3x3()).to_4x4()
    m.translation = pb.matrix.translation
    pb.matrix = m

    target = pb.matrix_basis.to_quaternion()
    if target.angle > max_angle:          # tope respecto al reposo
        target = Quaternion((1, 0, 0, 0)).slerp(target, max_angle / target.angle)
    blended = current.slerp(target, BLEND)  # suavizado 0.5 (sin Euler)
    nb = blended.to_matrix().to_4x4()
    pb.matrix_basis = nb
    pb.location = (0, 0, 0)


def aim_bone(arm, name, d_world, max_angle):
    """Alinear solo la direccion del hueso (neutro = su direccion en reposo)."""
    orient_bone(arm, name, d_world, max_angle, None)


def hand_ready(pts):
    return pts is not None and len(pts) >= 21 and all(len(p) >= 4 for p in pts[:21])


def apply_pose(arm, lms, left_hand=None, right_hand=None, schema="pose_v1", in_frame=None):
    if not lms or len(lms) < 33:
        return
    if MIRROR:
        left_hand, right_hand = right_hand, left_hand

    def ok(i):
        j = effective_index(i)
        return (j < len(lms) and
                valid_point(lms[j], in_frame[j] if in_frame and j < len(in_frame) else None))

    def P(i):
        p = mp_to_blender(lms[effective_index(i)])
        if MIRROR:
            p.x = -p.x                    # congruencia con el swap de lados
        return p

    def mid(*ids):
        out = Vector((0.0, 0.0, 0.0))
        for i in ids:
            out += P(i)
        return out / len(ids)

    def all_ok(*ids):
        return all(ok(i) for i in ids)

    # --- seguridad: sin piernas visibles, no se mueven caderas/columna/pecho/piernas/pies
    legs_ok = all_ok(23, 24, 25, 26, 27, 28)
    torso_ok = legs_ok and all_ok(11, 12, 23, 24)

    if torso_ok:
        orient_bone(arm, "hips", P(24) - P(23), MAX_TORSO_ANGLE, NEUTRAL_LR)
        bpy.context.view_layer.update()
        aim_bone(arm, "spine", mid(11, 12) - mid(23, 24), MAX_SPINE_ANGLE)
        bpy.context.view_layer.update()
        orient_bone(arm, "chest", P(12) - P(11), MAX_TORSO_ANGLE, NEUTRAL_LR)
        bpy.context.view_layer.update()

    # --- hombros: elevacion/encogimiento de cada lado
    if all_ok(11, 12):
        c = mid(11, 12)
        orient_bone(arm, "shoulder.L", P(11) - c, MAX_TORSO_ANGLE, NEUTRAL_RL)
        bpy.context.view_layer.update()
        orient_bone(arm, "shoulder.R", P(12) - c, MAX_TORSO_ANGLE, NEUTRAL_LR)
        bpy.context.view_layer.update()

    # --- cuello: inclinacion de la linea hombros -> oidos (o nariz / ojos)
    if all_ok(11, 12):
        base = mid(11, 12)
        target = None
        if all_ok(7, 8):
            target = mid(7, 8) - base
        elif ok(0):
            target = P(0) - base
        elif all_ok(1, 2, 3, 4, 5, 6):
            target = mid(1, 2, 3, 4, 5, 6) - base
        if target is not None:
            aim_bone(arm, "neck", target, MAX_TORSO_ANGLE)
            bpy.context.view_layer.update()

    # --- cabeza: giro usando la linea oidos -> ojos (arrastra yaw del cuaternion)
    head_vec = None
    if all_ok(7, 8):
        head_vec = P(7) - P(8)
    elif all_ok(3, 6):
        head_vec = P(3) - P(6)
    elif all_ok(1, 4):
        head_vec = P(1) - P(4)
    if head_vec is not None:
        orient_bone(arm, "head", head_vec, MAX_TORSO_ANGLE, NEUTRAL_RL)
        bpy.context.view_layer.update()

    # --- brazos y piernas
    for bone, (a, b) in CHAINS.items():
        if bone.startswith(("upperLeg", "lowerLeg")) and not legs_ok:
            continue                      # piernas invisibles => no mover
        if ok(a) and ok(b):
            aim_bone(arm, bone, P(b) - P(a), MAX_ARM_ANGLE)
            bpy.context.view_layer.update()
        # si un landmark falla, no hacemos nada: ultima pose

    # --- pies: tobillo -> puntera (foot_index)
    if legs_ok:
        for side in ("L", "R"):
            a, b = ANKLE[side], TOE[side]
            if ok(a) and ok(b):
                bn = "foot." + side
                rest = arm.data.bones[bn].tail_local - arm.data.bones[bn].head_local
                orient_bone(arm, bn, P(b) - P(a), MAX_FOOT_ANGLE, rest)
                bpy.context.view_layer.update()

    # --- manos y dedos (pose_v2)
    for side, pts in (("L", left_hand), ("R", right_hand)):
        if not hand_ready(pts):
            continue                      # mano null => ultima pose, sin salto
        wi = 15 if side == "L" else 16
        if not ok(wi):
            continue                      # no se puede comprobar la distancia

        def H(i, pts=pts):
            p = mp_to_blender(pts[i])
            if MIRROR:
                p.x = -p.x
            return p

        def hok(i, pts=pts):
            return valid_point(pts[i])

        if (H(0) - P(wi)).length > HAND_WRIST_MAX:
            continue                      # mano Hands lejos del pose => ignorar

        hname = "hand." + side
        a, b = HAND_ORIENT[hname]
        if hok(a) and hok(b):
            aim_bone(arm, hname, H(b) - H(a), MAX_FINGER_ANGLE)
            bpy.context.view_layer.update()
        for bn, (a, b) in FINGER_CHAINS.items():
            if bn.endswith("." + side) and hok(a) and hok(b):
                aim_bone(arm, bn, H(b) - H(a), MAX_FINGER_ANGLE)


class WM_OT_udp_teleop(bpy.types.Operator):
    bl_idname = "wm.udp_teleop"
    bl_label = "UDP Teleop (modal)"
    _timer = None
    _sock = None
    _arm = None

    def modal(self, context, event):
        if event.type == 'ESC':
            self.cancel(context)
            return {'CANCELLED'}
        if event.type == 'TIMER':
            data = None
            while True:                   # vacia buffer: solo el ultimo paquete
                try:
                    data, _ = self._sock.recvfrom(65535)
                except (BlockingIOError, OSError):
                    break
            if data:
                try:
                    pkt = json.loads(data)
                    apply_pose(self._arm, pkt.get("landmarks"),
                               pkt.get("left_hand"), pkt.get("right_hand"),
                               pkt.get("schema", "pose_v1"), pkt.get("in_frame"))
                except Exception as e:
                    print("paquete invalido:", e)
        return {'PASS_THROUGH'}

    def execute(self, context):
        self._arm = find_armature()
        self._sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        self._sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        self._sock.bind(("127.0.0.1", PORT))
        self._sock.setblocking(False)
        wm = context.window_manager
        self._timer = wm.event_timer_add(1 / 60, window=context.window)
        wm.modal_handler_add(self)
        print("Teleop activo en UDP", PORT)
        return {'RUNNING_MODAL'}

    def cancel(self, context):
        context.window_manager.event_timer_remove(self._timer)
        self._sock.close()
        print("Teleop detenido")


try:
    bpy.utils.unregister_class(WM_OT_udp_teleop)
except Exception:
    pass
bpy.utils.register_class(WM_OT_udp_teleop)

# En GUI arranca solo; en background solo registra la clase (para pruebas).
if not bpy.app.background:
    bpy.ops.wm.udp_teleop()
