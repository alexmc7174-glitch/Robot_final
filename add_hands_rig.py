"""
Anade 30 huesos de dedos (5 dedos x 3 falanges x 2 manos) al rig ya reparado.
Las posiciones se derivan de la malla real: la zona de cada mano se divide en
5 bandas en X; cada banda da el centro, la base (muñeca/nudillo) y la punta.
Recalcula TODOS los pesos por cercania a segmento, con maxima 4 influencias.
Uso: blender.exe -b untitled_fixed.blend --python add_hands_rig.py
"""
import bpy
import numpy as np
from mathutils import Vector

OUT = r"C:\Users\DELL\Downloads\files (9)\untitled_hands.blend"
FINGERS = ("thumb", "index", "middle", "ring", "pinky")

arm = bpy.data.objects["Armature"]
mesh = bpy.data.objects["geometry_0"]

# ---------------------------------------------------------------- 0) pose neutra
for pb in arm.pose.bones:
    pb.matrix_basis.identity()
bpy.context.view_layer.update()

N = len(mesh.data.vertices)
co = np.empty(N * 3, dtype=np.float64)
mesh.data.vertices.foreach_get("co", co)
co = co.reshape(N, 3)

# ---------------------------------------------------------------- 1) medir la malla de las manos
# La malla del robot tiene las manos en |x| ~ 0.146..0.205, y ~ -0.09..0.006,
# z ~ -0.080..0. Medimos cada mano por separado; NO usamos numeros fijos a ciegas.
hand_geom = {}
for side in ("L", "R"):
    sg = 1 if side == "L" else -1
    m = ((co[:, 0] * sg > 0.14) & (co[:, 2] < 0.008) &
         (co[:, 2] > -0.10) & (co[:, 1] < 0.01))
    p = co[m]
    xs = p[:, 0] * sg
    lo, hi = float(xs.min()), float(xs.max())
    edges_x = np.linspace(lo, hi, 6)
    centers, bases, tips = [], [], []
    for k in range(5):
        sel = p[(xs >= edges_x[k]) & (xs <= edges_x[k + 1])]
        c = float(np.mean(sel[:, 0] * sg))
        ymax, ymin = float(np.max(sel[:, 1])), float(np.min(sel[:, 1]))
        z_base = float(np.mean(sel[sel[:, 1] > ymax - 0.006, 2]))
        z_tip = float(np.mean(sel[sel[:, 1] < ymin + 0.006, 2]))
        centers.append(c)
        bases.append(Vector((sg * c, ymax, z_base)))
        tips.append(Vector((sg * c, ymin, z_tip)))
    half = (hi - lo) / 10.0
    hand_geom[side] = dict(sign=sg, centers=centers, bases=bases,
                           tips=tips, half=half, xlo=lo, xhi=hi)
    print("MANO %s: |x| %.4f..%.4f, 5 bandas centros=%s, half=%.5f" %
          (side, lo, hi, [round(c, 4) for c in centers], half))
    for k, f in enumerate(FINGERS):
        d = tips[k] - bases[k]
        print("   %-7s base=%s punta=%s long=%.4f" %
              (f, tuple(round(x, 4) for x in bases[k]),
               tuple(round(x, 4) for x in tips[k]), d.length))

# ---------------------------------------------------------------- 2) crear huesos
if bpy.context.object and bpy.context.object.mode != 'OBJECT':
    bpy.ops.object.mode_set(mode='OBJECT')
bpy.context.view_layer.objects.active = arm
bpy.ops.object.mode_set(mode='EDIT')
eb = arm.data.edit_bones
for side in ("L", "R"):
    g = hand_geom[side]
    for k, finger in enumerate(FINGERS):
        base, tip = g["bases"][k], g["tips"][k]
        d = tip - base
        for seg in (1, 2, 3):
            name = "%s.%02d.%s" % (finger, seg, side)
            b = eb.new(name)
            b.head = base + d * ((seg - 1) / 3.0)
            b.tail = base + d * (seg / 3.0)
            b.parent = eb["hand." + side]
            b.use_connect = False
            b.use_deform = True
            b.roll = 0.0
bpy.ops.object.mode_set(mode='OBJECT')

# ---------------------------------------------------------------- 3) pesos de TODA la malla
bones = [b for b in arm.data.bones if b.use_deform]
names = [b.name for b in bones]
M, N = len(bones), len(mesh.data.vertices)
print("Vertices:", N, "| huesos deformantes:", M)

to_arm = arm.matrix_world.inverted() @ mesh.matrix_world
A = np.array([list(r) for r in to_arm], dtype=np.float64)
co_a = np.hstack((co, np.ones((N, 1)))) @ A.T
co_a = co_a[:, :3]

heads = np.array([list(b.head_local) for b in bones], dtype=np.float64)
tails = np.array([list(b.tail_local) for b in bones], dtype=np.float64)
seg = tails - heads
seg_len2 = np.einsum("ij,ij->i", seg, seg)

r2 = 0.0004
hips_z = arm.data.bones["hips"].head_local.z
hand_zone = (co_a[:, 1] <= 0.008) & (co_a[:, 2] > -0.10) & (co_a[:, 2] < 0.008)

finger_info = {}
for side in ("L", "R"):
    g = hand_geom[side]
    for k, finger in enumerate(FINGERS):
        for s in (1, 2, 3):
            finger_info["%s.%02d.%s" % (finger, s, side)] = (g["sign"], g["centers"][k], g["half"])

scores = np.empty((N, M), dtype=np.float64)
guards = np.ones((N, M), dtype=np.float64)
for j, b in enumerate(bones):
    v = co_a - heads[j]
    t = np.clip(np.einsum("ij,j->i", v, seg[j]) / seg_len2[j], 0.0, 1.0)
    closest = heads[j] + t[:, None] * seg[j]
    diff = co_a - closest
    dist2 = np.einsum("ij,ij->i", diff, diff)
    sc = 1.0 / (dist2 + r2)
    nm = b.name

    if nm.endswith(".L") or nm.endswith(".R"):
        sg = 1.0 if nm.endswith(".L") else -1.0
        sc *= np.where(co_a[:, 0] * sg > -0.005, 1.0, 0.02)

    # Los huesos del brazo/mano NUNCA deben capturar piernas (debajo de las caderas).
    if nm.startswith(("shoulder", "upperArm", "lowerArm", "hand")):
        sc *= np.where(co_a[:, 2] < hips_z - 0.01, 0.0, 1.0)

    if nm in finger_info:
        sg, center, half = finger_info[nm]
        band = np.abs(co_a[:, 0] * sg - center) <= half * 1.12
        g = np.where(band & hand_zone, 1.0, 0.0)
        guards[:, j] = g
        sc *= g

    if nm.startswith("hand."):
        # palma = parte alta de la mano; los dedos no deben capturar la palma
        palm = co_a[:, 1] > -0.022
        g = np.where(hand_zone, np.where(palm, 1.0, 0.16), 0.0)
        guards[:, j] = g
        sc *= g

    if nm.startswith("lowerArm"):
        sc *= np.where((co_a[:, 1] < -0.015) & (co_a[:, 2] < 0.0), 0.12, 1.0)

    if nm.startswith("upperLeg") or nm.startswith("lowerLeg") or nm.startswith("foot"):
        sc *= np.where(co_a[:, 2] < hips_z + 0.025, 1.0, 0.03)
    if nm in ("head", "neck"):
        sc *= np.where(np.abs(co_a[:, 0]) < 0.13, 1.0, 0.05)
    scores[:, j] = sc

# tope de 4 influencias
def keep_top4(s):
    top = np.argsort(-s, axis=1)[:, :4]
    k = np.zeros_like(s)
    np.put_along_axis(k, top, 1.0, axis=1)
    s = s * k
    return s / np.maximum(s.sum(axis=1, keepdims=True), 1e-12)

scores = keep_top4(scores)

# suavizado por topologia (y reaplicamos guardas para no mezclar dedos)
edges = np.empty(len(mesh.data.edges) * 2, dtype=np.int32)
mesh.data.edges.foreach_get("vertices", edges)
edges = edges.reshape(-1, 2)
deg = np.zeros(N, dtype=np.int32)
np.add.at(deg, edges[:, 0], 1)
np.add.at(deg, edges[:, 1], 1)
flat = np.empty(int(deg.sum()), dtype=np.int32)
pos = np.zeros(N, dtype=np.int64)
for a, b in edges:
    flat[pos[a]] = b
    pos[a] += 1
    flat[pos[b]] = a
    pos[b] += 1

for _ in range(3):
    sums = np.zeros_like(scores)
    np.add.at(sums, flat, scores[flat])
    mean = sums / np.maximum(deg[:, None], 1)
    scores = (0.65 * scores + 0.35 * mean) * guards
    scores = keep_top4(scores)

scores[scores < 0.0015] = 0.0
scores = keep_top4(scores)
print("Pesos: suma min %.6f max %.6f" %
      (float(scores.sum(axis=1).min()), float(scores.sum(axis=1).max())))

# ---------------------------------------------------------------- 4) escribir grupos
for g in list(mesh.vertex_groups):
    mesh.vertex_groups.remove(g)
groups = [mesh.vertex_groups.new(name=n) for n in names]
Q = 1024
q = np.rint(scores * Q).astype(np.int32)
q[np.arange(N), q.argmax(axis=1)] += Q - q.sum(axis=1)
for j, g in enumerate(groups):
    col = q[:, j]
    for val in np.unique(col):
        if val <= 0:
            continue
        g.add(np.flatnonzero(col == val).tolist(), float(val) / Q, "REPLACE")

for mod in mesh.modifiers:
    if mod.type == 'ARMATURE':
        mod.object = arm
        mod.use_vertex_groups = True
        mod.use_bone_envelopes = False
        mod.show_viewport = True
        mod.show_render = True
max_inf = max(sum(1 for x in v.groups if x.weight > 0) for v in mesh.data.vertices)
print("Grupos:", len(mesh.vertex_groups), "| max influencias por vertice:", max_inf)

# ---------------------------------------------------------------- 5) verificacion depsgraph
def eval_coords():
    dg = bpy.context.evaluated_depsgraph_get()
    dg.update()
    ev = mesh.evaluated_get(dg)
    m = ev.to_mesh()
    arr = np.empty(len(m.vertices) * 3, dtype=np.float64)
    m.vertices.foreach_get("co", arr)
    ev.to_mesh_clear()
    return arr.reshape(-1, 3)

base = eval_coords()

def hand_region(side, k):
    sg, center, half = hand_geom[side]["sign"], hand_geom[side]["centers"][k], hand_geom[side]["half"]
    return ((co_a[:, 0] * sg > 0) & (np.abs(co_a[:, 0] * sg - center) <= half * 0.9) &
            hand_zone)

def other_fingers_than(side, k):
    m = np.zeros(N, dtype=bool)
    for sd in ("L", "R"):
        for kk in range(5):
            if sd == side and kk == k:
                continue
            m |= hand_region(sd, kk)
    return m

palm_region = hand_zone & (co_a[:, 1] > -0.018)
right_side_legs = (co_a[:, 0] < -0.12) | (co_a[:, 2] < -0.20)

print("-" * 78)
print("VERIFICACION (malla evaluada con depsgraph)")
print("-" * 78)
tests = [
    ("index.02.L", 0.9, hand_region("L", 1),
     other_fingers_than("L", 1) | palm_region),
    ("thumb.01.R", 0.9, hand_region("R", 0),
     other_fingers_than("R", 0) | palm_region),
    ("upperArm.L", 0.7, (co_a[:, 0] > 0.12) & (co_a[:, 2] > -0.12),
     right_side_legs),
]
for bname, ang, inside, outside in tests:
    pb = arm.pose.bones[bname]
    old_mode = pb.rotation_mode
    pb.rotation_mode = 'XYZ'
    pb.rotation_euler = (ang, 0.0, 0.0)
    bpy.context.view_layer.update()
    d = np.linalg.norm(eval_coords() - base, axis=1)
    print("Rota %-12s %.2f rad -> dentro: max=%.6f mean=%.6f mov=%d/%d | "
          "fuera: max=%.6f mean=%.6f mov=%d/%d" %
          (bname, ang, float(d[inside].max()), float(d[inside].mean()),
           int((d[inside] > 1e-5).sum()), int(inside.sum()),
           float(d[outside].max()), float(d[outside].mean()),
           int((d[outside] > 1e-5).sum()), int(outside.sum())))
    pb.rotation_mode = old_mode
    pb.matrix_basis.identity()
    bpy.context.view_layer.update()

for pb in arm.pose.bones:
    pb.matrix_basis.identity()
bpy.context.view_layer.update()
print("Tras restaurar: max_delta=%.9f" %
      float(np.linalg.norm(eval_coords() - base, axis=1).max()))

bpy.ops.wm.save_as_mainfile(filepath=OUT)
print("GUARDADO:", OUT)
