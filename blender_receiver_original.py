"""
Receptor para Blender 4.2: operador MODAL no bloqueante (timer 60 Hz + socket no bloqueante).
Uso: pestaña Scripting -> abrir este archivo -> Run Script. ESC (con el mouse sobre el viewport) para detener.
Funciona por DIRECCION de eslabones (retargeting vectorial), asi que no depende de si el rig
esta en T-Pose o A-Pose.
"""
import bpy, socket, json
from mathutils import Vector

PORT = 5005
MIRROR = False       # True = el robot actua como espejo del usuario (intercambia izq/der)
USE_VISIBILITY = 0.5  # ignora landmarks con visibilidad menor

# hueso -> (landmark_inicio, landmark_fin)   indices MediaPipe Pose
CHAINS = {
    "upperArm.L": (11, 13), "lowerArm.L": (13, 15),
    "upperArm.R": (12, 14), "lowerArm.R": (14, 16),
    "upperLeg.L": (23, 25), "lowerLeg.L": (25, 27),
    "upperLeg.R": (24, 26), "lowerLeg.R": (26, 28),
}
SWAP = {11: 12, 12: 11, 13: 14, 14: 13, 15: 16, 16: 15,
        23: 24, 24: 23, 25: 26, 26: 25, 27: 28, 28: 27}


def mp_to_blender(p):
    """MediaPipe world (x der, y ABAJO, z hacia atras) -> Blender (X der, Y profundidad, Z ARRIBA)."""
    return Vector((p[0], p[2], -p[1]))


def find_armature():
    for o in bpy.data.objects:
        if o.type == 'ARMATURE':
            return o
    raise RuntimeError("No hay Armature en la escena")


def aim_bone(arm, name, d_world):
    """Rota el hueso para que su eje (head->tail) apunte a d_world (cuaternion de rotacion minima)."""
    pb = arm.pose.bones.get(name)
    if pb is None or d_world.length < 1e-6:
        return
    d = (arm.matrix_world.to_3x3().inverted() @ d_world).normalized()
    b = pb.bone
    rest_dir = (b.tail_local - b.head_local).normalized()
    q = rest_dir.rotation_difference(d)                  # cuaternion (sin gimbal lock)
    m = (q.to_matrix() @ b.matrix_local.to_3x3()).to_4x4()
    m.translation = pb.matrix.translation
    pb.matrix = m
    pb.location = (0, 0, 0)


def apply_pose(arm, lms):
    def P(i):
        j = SWAP[i] if (MIRROR and i in SWAP) else i
        return mp_to_blender(lms[j])

    def ok(i):
        return lms[i][3] >= USE_VISIBILITY

    # 1) columna: centro de caderas -> centro de hombros
    if all(ok(i) for i in (11, 12, 23, 24)):
        hips_c = (P(23) + P(24)) / 2
        sh_c = (P(11) + P(12)) / 2
        aim_bone(arm, "spine", sh_c - hips_c)
        bpy.context.view_layer.update()   # los hombros heredan la nueva pose del torso

    # 2) extremidades
    for bone, (a, b) in CHAINS.items():
        if ok(a) and ok(b):
            aim_bone(arm, bone, P(b) - P(a))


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
            while True:                       # vacia el buffer, se queda con el ultimo paquete
                try:
                    data, _ = self._sock.recvfrom(65535)
                except (BlockingIOError, OSError):
                    break
            if data:
                try:
                    pkt = json.loads(data)
                    apply_pose(self._arm, pkt["landmarks"])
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
bpy.ops.wm.udp_teleop()
