"""
FASE 5b - Prueba sin camara: paquetes pose_v2 falsos por UDP + renders.
Uso: blender.exe -b "untitled_final.blend" --python test_udp.py
Salida: test_out\\00_rest.png, 01_arm_up.png, 02_fist_right.png, 03_legs_invisible.png
"""
import bpy, socket, json, os, math
import numpy as np
from mathutils import Vector

BASE = r"C:\Users\DELL\Downloads\files (9)"
OUTDIR = os.path.join(BASE, "test_out")
os.makedirs(OUTDIR, exist_ok=True)
arm = next(o for o in bpy.data.objects if o.type == 'ARMATURE')
mesh = bpy.data.objects["geometry_0"]

# importar el receptor REAL
REC = os.path.join(BASE, "blender_receiver.py")
ns = {}
exec(compile(open(REC, encoding="utf-8").read(), REC, "exec"), ns)
apply_pose = ns["apply_pose"]
print("Receptor: VIS=%.2f BLEND=%.2f MAX_ARM=%.1fdeg MAX_FINGER=%.1fdeg WRIST=%.2fm" %
      (ns["USE_VISIBILITY"], ns["BLEND"], math.degrees(ns["MAX_ARM_ANGLE"]),
       math.degrees(ns["MAX_FINGER_ANGLE"]), ns["HAND_WRIST_MAX"]))

def lm(x, y, z, v=1.0):
    return [round(x, 4), round(y, 4), round(z, 4), v]

def pose(arm_up=False, legs_visible=True):
    L = [lm(0, 0, 0, 0.0) for _ in range(33)]
    lv = 1.0 if legs_visible else 0.2
    L[11] = lm(.13, -.34, 0); L[12] = lm(-.13, -.34, 0)
    if arm_up:
        L[13] = lm(.13, -.52, 0); L[15] = lm(.13, -.68, 0)
    else:
        L[13] = lm(.19, -.13, 0); L[15] = lm(.22, .04, 0)
    L[14] = lm(-.19, -.13, 0); L[16] = lm(-.22, .04, 0)
    L[23] = lm(.05, -.02, 0, lv); L[24] = lm(-.05, -.02, 0, lv)
    L[25] = lm(.06, .22, 0, lv); L[26] = lm(-.06, .22, 0, lv)
    L[27] = lm(.06, .45, 0, lv); L[28] = lm(-.06, .45, 0, lv)
    return L

def fist_at(wrist):
    """21 puntos de Hands; muñeca coincidente con el pose para pasar el filtro 0.15 m."""
    p = [list(wrist) for _ in range(21)]
    wx, wy, wz = wrist[0], wrist[1], wrist[2]
    for base, name in ((1, "thumb"), (5, "index"), (9, "middle"), (13, "ring"), (17, "pinky")):
        dx = {1: .01, 5: .02, 9: .0, 13: -.02, 17: -.035}[base]
        p[base] = lm(wx + dx, wy - .04, wz)
        p[base + 1] = lm(wx + dx, wy - .065, wz - .005)
        p[base + 2] = lm(wx + dx * .7, wy - .052, wz - .022)
        p[base + 3] = lm(wx + dx * .4, wy - .032, wz - .028)
    return p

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

# camara de prueba (delante del robot, que mira a -Y)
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

# ref = longitud de la cadena que puede moverse (para comparar el desplazamiento)
tests = [
    ("01_arm_up.png", "brazo izquierdo arriba",
     pose(arm_up=True), None, None, 0.45),
    ("02_fist_right.png", "puño derecho cerrado",
     pose(), None, fist_at(pose()[16]), 0.07),
    ("03_legs_invisible.png", "piernas invisibles",
     pose(arm_up=True, legs_visible=False), None, None, 0.45),
]

print("=" * 92)
print("%-22s %10s %10s %9s %9s %s" %
      ("PRUEBA", "MAX_D(m)", "MAX/largo", "ARM_max", "FING_max", "ESTADO"))
print("-" * 92)
all_ok = True
for filename, label, lms, lh, rh, ref in tests:
    pkt = {"schema": "pose_v2", "seq": 1, "t": 1.0, "landmarks": lms,
           "left_hand": lh, "right_hand": rh, "in_frame": [True] * 33}
    got = send_recv(pkt)
    reset()
    for _ in range(10):
        apply_pose(arm, got["landmarks"], got.get("left_hand"),
                   got.get("right_hand"), got.get("schema"), got.get("in_frame"))
    bpy.context.view_layer.update()
    d = np.linalg.norm(eval_coords() - base, axis=1)
    ang = {p.name: p.matrix_basis.to_quaternion().angle for p in arm.pose.bones}
    amax = max([ang[n] for n in ("upperArm.L", "lowerArm.L", "upperArm.R", "lowerArm.R")
                if n in ang] or [0.0])
    fmax = max([v for n, v in ang.items() if ".0" in n and n.split(".")[0] in
                ("thumb", "index", "middle", "ring", "pinky")] or [0.0])
    ratio = float(d.max()) / ref
    spike = d.max() > 2.2 * ref
    over = amax > ns["MAX_ARM_ANGLE"] + 1e-3 or fmax > ns["MAX_FINGER_ANGLE"] + 1e-3
    if filename.startswith("03"):
        twist = ang.get("spine", 0.0) > 0.01 or ang.get("upperLeg.L", 0.0) > 0.01
    else:
        twist = False
    ok = not (spike or over or twist)
    all_ok = all_ok and ok
    print("%-22s %10.5f %10.2f %9.1f %9.1f %s" %
          (label, float(d.max()), ratio, math.degrees(amax),
           math.degrees(fmax), "OK" if ok else "FALLO"))
    render(filename)
print("=" * 92)

# comprobaciones extra de ejes / MIRROR y dedos
reset()
for _ in range(10):
    apply_pose(arm, pose(arm_up=True), None, None, "pose_v2")
p = arm.pose.bones["upperArm.L"]
d = (p.tail - p.head).normalized()
print("EJES: upperArm.L dir=%s dot(+Z)=%.3f | muñeca usuario L x=+0.22 -> robot X=+ (MIRROR=%s)" %
      (tuple(round(float(x), 3) for x in d), d.dot(Vector((0, 0, 1))), ns["MIRROR"]))
print("RESULTADO GLOBAL:", "TODO OK" if all_ok else "REVISAR")
