"""
Prueba completa sin camara: paquetes pose_v2 falsos por UDP + renders.
Uso: blender.exe -b "avatar_humanoide.blend" --python test_udp_fullbody.py
Salida: test_out\\fullbody\\*.png
"""
import bpy, socket, json, os, math, copy
import numpy as np

BASE = os.path.dirname(os.path.abspath(__file__))
OUTDIR = os.path.join(BASE, "test_out", "fullbody")
os.makedirs(OUTDIR, exist_ok=True)
arm = next(o for o in bpy.data.objects if o.type == 'ARMATURE')
mesh = bpy.data.objects["geometry_0"]

# importar el receptor REAL
REC = os.path.join(BASE, "blender_consumer_modal.py")
ns = {}
exec(compile(open(REC, encoding="utf-8").read(), REC, "exec"), ns)
apply_pose = ns["apply_pose"]


def lm_b(x, y, z, v=1.0):
    """Coordenadas YA en Blender -> formato MediaPipe que espera mp_to_blender."""
    return [round(x, 4), round(-z, 4), round(y, 4), round(v, 3)]


def put(L, i, xyz, v=1.0):
    L[i] = lm_b(xyz[0], xyz[1], xyz[2], v)


def pose(mode="neutral", legs_visible=True):
    """33 landmarks. mode='full' mueve TODO el cuerpo de forma asimetrica."""
    L = [lm_b(0, 0, 0, 0.0) for _ in range(33)]
    lv = 1.0 if legs_visible else 0.2

    hip_l, hip_r = (+0.05, 0.00, 0.02), (-0.05, 0.00, 0.02)
    sh_l,  sh_r  = (+0.13, 0.00, 0.32), (-0.13, 0.00, 0.32)
    el_l,  el_r  = (+0.19, 0.00, 0.13), (-0.19, 0.00, 0.13)
    wr_l,  wr_r  = (+0.22, 0.00,-0.04), (-0.22, 0.00,-0.04)
    kn_l,  kn_r  = (+0.06, 0.00,-0.22), (-0.06, 0.00,-0.22)
    an_l,  an_r  = (+0.06, 0.00,-0.45), (-0.06, 0.00,-0.45)
    to_l,  to_r  = (+0.06,-0.08,-0.48), (-0.06,-0.08,-0.48)
    ear_l, ear_r = (+0.06, 0.00, 0.40), (-0.06, 0.00, 0.40)
    eyo_l, eyo_r = (+0.03,-0.02, 0.43), (-0.03,-0.02, 0.43)
    eyi_l, eyi_r = (+0.015,-0.02,0.43), (-0.015,-0.02,0.43)
    nose = (0.0, -0.07, 0.40)

    if mode == "full":
        # cadera girada, torso inclinado, un hombro arriba, cabeza girada
        hip_l, hip_r = (+0.04,+0.03, 0.02), (-0.04,-0.03, 0.02)
        sh_l,  sh_r  = (+0.13,-0.06, 0.34), (-0.13,-0.06, 0.30)
        el_l,  el_r  = (+0.08,-0.14, 0.30), (-0.22, 0.02, 0.16)
        wr_l,  wr_r  = (+0.03,-0.24, 0.26), (-0.25, 0.06, 0.02)
        kn_l,  kn_r  = (+0.10,-0.06,-0.20), (-0.05, 0.04,-0.22)
        an_l,  an_r  = (+0.12,-0.10,-0.42), (-0.05, 0.08,-0.44)
        to_l,  to_r  = (+0.12,-0.19,-0.44), (-0.05, 0.02,-0.48)
        ear_l, ear_r = (+0.07,-0.05, 0.42), (+0.03,-0.01, 0.40)
        eyo_l, eyo_r = (+0.05,-0.06, 0.44), (+0.01,-0.02, 0.42)
        eyi_l, eyi_r = (+0.04,-0.06, 0.44), (+0.00,-0.02, 0.42)
        nose = (+0.02, -0.10, 0.41)

    put(L, 0, nose)
    put(L, 1, eyi_l); put(L, 2, eyi_l); put(L, 3, eyo_l)
    put(L, 4, eyi_r); put(L, 5, eyi_r); put(L, 6, eyo_r)
    put(L, 7, ear_l); put(L, 8, ear_r)
    put(L, 11, sh_l); put(L, 12, sh_r)
    put(L, 13, el_l); put(L, 14, el_r)
    put(L, 15, wr_l); put(L, 16, wr_r)
    put(L, 23, hip_l, lv); put(L, 24, hip_r, lv)
    put(L, 25, kn_l, lv);  put(L, 26, kn_r, lv)
    put(L, 27, an_l, lv);  put(L, 28, an_r, lv)
    put(L, 29, (an_l[0], an_l[1]+0.07, an_l[2]-0.01), lv)
    put(L, 30, to_l, lv)
    put(L, 31, (an_r[0], an_r[1]+0.07, an_r[2]-0.01), lv)
    put(L, 32, to_r, lv)
    return L


def send_recv(pkt):
    rx = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    rx.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    rx.bind(("127.0.0.1", 5005)); rx.settimeout(3.0)
    tx = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    tx.sendto(json.dumps(pkt, separators=(",", ":")).encode(), ("127.0.0.1", 5005))
    data, _ = rx.recvfrom(65535)
    rx.close(); tx.close()
    return json.loads(data)


def eval_coords():
    dg = bpy.context.evaluated_depsgraph_get(); dg.update()
    ev = mesh.evaluated_get(dg); m = ev.to_mesh()
    a = np.empty(len(m.vertices) * 3, dtype=np.float64)
    m.vertices.foreach_get("co", a); ev.to_mesh_clear()
    return a.reshape(-1, 3)


def reset():
    for pb in arm.pose.bones:
        pb.matrix_basis.identity()
    bpy.context.view_layer.update()


def angles():
    return {p.name: p.matrix_basis.to_quaternion().angle for p in arm.pose.bones}


ARMS_LEGS = ["upperArm.L", "lowerArm.L", "upperArm.R", "lowerArm.R",
             "upperLeg.L", "lowerLeg.L", "upperLeg.R", "lowerLeg.R"]
HANDS_FEET = ["hand.L", "hand.R", "foot.L", "foot.R"] + [
    "%s.%02d.%s" % (f, s, side)
    for side in ("L", "R")
    for f in ("thumb", "index", "middle", "ring", "pinky")
    for s in (1, 2, 3)]
CORE = ["hips", "spine", "chest", "neck", "head", "shoulder.L", "shoulder.R"]
CAPS = {}
for n in ARMS_LEGS:
    CAPS[n] = ns["MAX_ARM_ANGLE"]
for n in HANDS_FEET:
    CAPS[n] = ns["MAX_FOOT_ANGLE"] if n.startswith("foot") else ns["MAX_FINGER_ANGLE"]
for n in CORE:
    CAPS[n] = ns["MAX_TORSO_ANGLE"]

# camara y render
from mathutils import Vector
cam = bpy.data.objects.get("Camera")
cam.location = (0.0, -1.65, 0.05)
cam.data.lens = 28
cam.rotation_euler = (Vector((0, 0, 0)) - cam.location).to_track_quat('-Z', 'Y').to_euler()
sc = bpy.context.scene
sc.render.engine = 'BLENDER_WORKBENCH'
sc.display.shading.light = 'STUDIO'
sc.display.shading.color_type = 'MATERIAL'
sc.render.resolution_x = 720; sc.render.resolution_y = 720
sc.render.resolution_percentage = 100
sc.render.image_settings.file_format = 'PNG'


def render(name):
    sc.render.filepath = os.path.join(OUTDIR, name)
    bpy.ops.render.render(write_still=True)
    print("   render ->", sc.render.filepath)


reset()
base = eval_coords()
render("00_rest.png")

results = []


def run(label, lms, filename, expect_move=None, frozen=None, mirror=False):
    pkt = {"schema": "pose_v2", "seq": 1, "t": 1.0, "landmarks": lms,
           "left_hand": None, "right_hand": None, "in_frame": [True] * 33}
    got = send_recv(pkt)
    ns["MIRROR"] = mirror
    reset()
    for _ in range(24):                  # BLEND=0.5: 24 iteraciones convergen
        apply_pose(arm, got["landmarks"], got.get("left_hand"),
                   got.get("right_hand"), got.get("schema"), got.get("in_frame"))
    bpy.context.view_layer.update()
    d = np.linalg.norm(eval_coords() - base, axis=1)
    a = angles()
    over = [(n, math.degrees(a[n])) for n, cap in CAPS.items()
            if a.get(n, 0.0) > cap + math.radians(1.0)]
    spike = float(d.max()) > 1.2
    moved_fail = []
    if expect_move:
        moved_fail = [n for n in expect_move if a.get(n, 0.0) <= math.radians(0.5)]
    frozen_fail = []
    if frozen:
        frozen_fail = [n for n in frozen if a.get(n, 0.0) >= math.radians(0.5)]
    ok = not (spike or over or moved_fail or frozen_fail)
    results.append(ok)
    print("%-24s %9.5f %9.2f %5d %-22s %s" %
          (label, float(d.max()), math.degrees(max(a.values())),
           int((d > 1e-5).sum()), str(over[:2]), "OK" if ok else "FALLO"))
    if moved_fail:
        print("      sin mover:", moved_fail)
    if frozen_fail:
        print("      deberian estar quietos:", frozen_fail)
    render(filename)
    return a


print("=" * 96)
print("%-24s %9s %9s %5s %-22s %s" %
      ("PRUEBA", "MAX_D(m)", "MAX_ang", "MOVv", "FUERA_DE_TOPE", "ESTADO"))
print("-" * 96)

# 1) pose neutra: no debe mover apenas nada
run("neutro (referencia)", pose("neutral"), "01_neutral.png")

# 2) cuerpo completo: todos los grupos deben moverse
full_expect = ["hips", "spine", "chest", "neck", "head",
               "upperArm.L", "lowerArm.R",
               "upperLeg.L", "lowerLeg.R", "foot.L", "foot.R"]
run("cuerpo completo", pose("full"), "02_full_body.png", expect_move=full_expect)
# Los hombros se mueven sobre todo por herencia del pecho; comprobamos la punta,
# no solo el angulo local del hueso.
tip_ok = True
for n in ("shoulder.L", "shoulder.R"):
    rest_tail = arm.data.bones[n].tail_local.copy()
    delta = (arm.pose.bones[n].tail - rest_tail).length
    tip_ok = tip_ok and delta > 0.01
    print("      %s punta desplazada %.4f m" % (n, delta))
results.append(tip_ok)

# 3) piernas invisibles: torso bajo / piernas y pies quietos; brazos/cabeza siguen vivos
run("piernas invisibles", pose("full", legs_visible=False), "03_no_legs.png",
    expect_move=["upperArm.L", "neck", "head", "shoulder.L"],
    frozen=["hips", "spine", "chest", "upperLeg.L", "lowerLeg.R", "foot.L", "foot.R"])

# 4) espejo: mano/brazo derecho del usuario pasa al lado .L del robot
mirror_angles = run("MIRROR=True", pose("full"), "04_mirror.png",
                    expect_move=["upperArm.L", "upperArm.R"], mirror=True)
ns["MIRROR"] = False
dL = arm.pose.bones["upperArm.L"].tail - arm.pose.bones["upperArm.L"].head
print("      MIRROR upperArm.L dir=%s (X debe ser +)" %
      (tuple(round(float(x), 3) for x in dL.normalized()),))

# 5) fuera de encuadre: el brazo conserva su ultima pose
reset()
valid = pose("full")
for _ in range(24):
    apply_pose(arm, valid, None, None, "pose_v2", [True] * 33)
before = angles()["upperArm.L"]
invalid = copy.deepcopy(valid)
invalid[13] = lm_b(0, 0, 0, 0.0)          # codo izquierdo invisible
for _ in range(10):
    apply_pose(arm, invalid, None, None, "pose_v2", [True] * 33)
after = angles()["upperArm.L"]
keep_ok = abs(before - after) < 1e-6
results.append(keep_ok)
print("%-24s before=%.6f after=%.6f %s" %
      ("fuera de encuadre", before, after, "OK" if keep_ok else "FALLO"))

print("=" * 96)
print("RESULTADO GLOBAL:", "TODO OK" if all(results) else "REVISAR")
