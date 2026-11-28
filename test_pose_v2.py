"""
Prueba sin camara: construye un paquete pose_v2 falso, lo envia por UDP a 5005,
lo recibe y lo aplica con las funciones reales de blender_receiver.py, y comprueba
huesos + malla evaluada (depsgraph).

Uso: blender.exe -b untitled_hands.blend --python test_pose_v2.py
"""
import bpy, socket, json
import numpy as np
from mathutils import Vector

arm = bpy.data.objects["Armature"]
mesh = bpy.data.objects["geometry_0"]

# ---------------------------------------------------------------- 1) importar receptor real
REC = r"C:\Users\DELL\Downloads\files (9)\blender_receiver.py"
ns = {}
exec(compile(open(REC, encoding="utf-8").read(), REC, "exec"), ns)
apply_pose = ns["apply_pose"]
print("Receptor importado. FINGER_CHAINS:", len(ns["FINGER_CHAINS"]),
      "| ejemplo:", ns["FINGER_CHAINS"]["index.02.R"])

# ---------------------------------------------------------------- 2) paquete pose_v2 falso
def lm(x, y, z, v=1.0):
    return [x, y, z, v]

lms = [lm(0.0, 0.0, 0.0, 0.0) for _ in range(33)]
# brazos
lms[11] = lm(0.13, -0.34, 0.0)      # hombro L
lms[12] = lm(-0.13, -0.34, 0.0)     # hombro R
lms[13] = lm(0.13, -0.52, 0.0)      # codo L ARRIBA
lms[15] = lm(0.13, -0.68, 0.0)      # muneca L ARRIBA
lms[14] = lm(-0.19, -0.13, 0.0)     # codo R
lms[16] = lm(-0.22, 0.04, 0.0)      # muneca R
# piernas INVISIBLES a proposito
for i in (23, 24, 25, 26, 27, 28):
    lms[i] = lm(0.05 if i % 2 else -0.05, -0.02, 0.0, 0.0)

# mano derecha cerrada en puno (21 puntos, coordenadas hand world de MediaPipe)
def fist():
    p = [lm(0, 0, 0) for _ in range(21)]  # 0 muneca
    # pulgar 1-4
    p[1], p[2], p[3], p[4] = lm(0.01, -0.02, 0.0), lm(0.02, -0.04, 0.005), lm(0.01, -0.055, 0.015), lm(0.005, -0.04, 0.025)
    # indice 5-8
    p[5], p[6], p[7], p[8] = lm(0.02, -0.05, 0.0), lm(0.02, -0.07, -0.005), lm(0.02, -0.055, -0.02), lm(0.02, -0.035, -0.025)
    # medio 9-12
    p[9], p[10], p[11], p[12] = lm(0.0, -0.055, 0.0), lm(0.0, -0.075, -0.005), lm(0.0, -0.06, -0.02), lm(0.0, -0.04, -0.025)
    # anular 13-16
    p[13], p[14], p[15], p[16] = lm(-0.02, -0.05, 0.0), lm(-0.02, -0.07, -0.005), lm(-0.02, -0.055, -0.02), lm(-0.02, -0.035, -0.025)
    # menique 17-20
    p[17], p[18], p[19], p[20] = lm(-0.035, -0.04, 0.0), lm(-0.035, -0.06, -0.005), lm(-0.035, -0.045, -0.018), lm(-0.035, -0.028, -0.022)
    return p

pkt = {"schema": "pose_v2", "seq": 1, "t": 1234.0,
       "landmarks": lms, "left_hand": None, "right_hand": fist()}

# ---------------------------------------------------------------- 3) ida y vuelta por UDP
rx = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
rx.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
rx.bind(("127.0.0.1", 5005))
rx.settimeout(3.0)
tx = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
wire = json.dumps(pkt, separators=(",", ":")).encode()
tx.sendto(wire, ("127.0.0.1", 5005))
data, _ = rx.recvfrom(65535)
got = json.loads(data)
rx.close(); tx.close()
print("UDP recibido: schema=%s left_hand=%s right_hand=%d puntos" %
      (got["schema"], got["left_hand"], len(got["right_hand"])))

# ---------------------------------------------------------------- 4) malla base y aplicacion
def eval_coords():
    dg = bpy.context.evaluated_depsgraph_get()
    dg.update()
    ev = mesh.evaluated_get(dg)
    m = ev.to_mesh()
    arr = np.empty(len(m.vertices) * 3, dtype=np.float64)
    m.vertices.foreach_get("co", arr)
    ev.to_mesh_clear()
    return arr.reshape(-1, 3)

for pb in arm.pose.bones:
    pb.matrix_basis.identity()
bpy.context.view_layer.update()
base = eval_coords()

# 10 ticks como si llegaran 10 frames seguidos (el blending converge)
for _ in range(10):
    apply_pose(arm, got["landmarks"], got.get("left_hand"),
               got.get("right_hand"), got.get("schema"))
bpy.context.view_layer.update()
after = eval_coords()
d = np.linalg.norm(after - base, axis=1)

def dirw(name):
    p = arm.pose.bones[name]
    return (p.tail - p.head).normalized()

print("-" * 78)
print("RESULTADOS")
print("-" * 78)
ua = dirw("upperArm.L")
print("upperArm.L apunta ARRIBA: dir=%s dot(+Z)=%.3f %s" %
      (tuple(round(x, 3) for x in ua), ua.dot(Vector((0, 0, 1))),
       "OK" if ua.dot(Vector((0, 0, 1))) > 0.9 else "FALLO"))

sp = dirw("spine")
print("spine (piernas invisibles) debe seguir arriba: dot(+Z)=%.3f %s" %
      (sp.dot(Vector((0, 0, 1))), "OK" if sp.dot(Vector((0, 0, 1))) > 0.95 else "FALLO"))

def basis_angle(name):
    return arm.pose.bones[name].matrix_basis.to_quaternion().angle

print("dedos IZQUIERDOS ( mano null ) -> angulo de pose propio (debe ser ~0):")
print("   index.02.L=%.4f  thumb.01.L=%.4f" %
      (basis_angle("index.02.L"), basis_angle("thumb.01.L")))
print("dedos DERECHOS ( puno ) -> angulo de pose propio (debe ser > 0):")
for bn in ("index.02.R", "index.03.R", "thumb.01.R", "middle.02.R", "ring.02.R", "pinky.02.R"):
    print("   %-13s %.4f" % (bn, basis_angle(bn)))

co = np.empty(len(mesh.data.vertices) * 3, dtype=np.float64)
mesh.data.vertices.foreach_get("co", co)
co = co.reshape(-1, 3)
right_hand = (co[:, 0] < -0.14) & (co[:, 1] < -0.01) & (co[:, 2] < 0.006)
legs = co[:, 2] < -0.20
left_leg = legs & (co[:, 0] > 0)
print("malla: mano der max=%.6f m mov=%d/%d | piernas max=%.6f m mov=%d/%d" %
      (float(d[right_hand].max()), int((d[right_hand] > 1e-5).sum()), int(right_hand.sum()),
       float(d[legs].max()), int((d[legs] > 1e-5).sum()), int(legs.sum())))
print("pierna izq max=%.6f" % float(d[left_leg].max()))
print("=" * 78)
