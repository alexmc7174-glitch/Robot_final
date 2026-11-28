"""
FASE 2 - Rig final sobre COPIA: lee untitled_hands.blend, escribe untitled_final.blend.
- Reposiciona los 30 huesos de dedos usando las bandas reales de la malla de cada mano.
- Reasigna TODOS los pesos: cercania a segmento con limite de distancia (1.5x largo en dedos),
  top-4 y normalizado; suavizado por topologia; cada ISLA suelta se asigna completa
  a un solo hueso padre (sin mezclar) => no hay picos.
Uso: blender.exe -b "untitled_hands.blend" --python fix_final_rig.py
"""
import bpy
import numpy as np

OUT = r"C:\Users\DELL\Downloads\files (9)\untitled_final.blend"
FINGERS = ("thumb", "index", "middle", "ring", "pinky")

arm = next(o for o in bpy.data.objects if o.type == 'ARMATURE')
mesh = bpy.data.objects["geometry_0"]

for pb in arm.pose.bones:
    pb.matrix_basis.identity()
bpy.context.view_layer.update()

N = len(mesh.data.vertices)
raw = np.empty(N * 3, dtype=np.float64)
mesh.data.vertices.foreach_get("co", raw)
raw = raw.reshape(N, 3)
to_arm = arm.matrix_world.inverted() @ mesh.matrix_world
A = np.array([list(r) for r in to_arm], dtype=np.float64)
co = (np.hstack((raw, np.ones((N, 1)))) @ A.T)[:, :3]

# ---------------------------------------------------------------- 1) dedos desde la malla
geo = {}
for side in ("L", "R"):
    sg = 1 if side == "L" else -1
    m = ((co[:, 0] * sg > 0.14) & (co[:, 1] < 0.010) &
         (co[:, 2] < 0.010) & (co[:, 2] > -0.10))
    p = co[m]
    xs = p[:, 0] * sg
    edges = np.linspace(float(xs.min()), float(xs.max()), 6)
    centers, half = [], (xs.max() - xs.min()) / 10.0
    geo[side] = dict(sign=sg, centers=centers, half=half, cuts=[], edges=list(edges))
    for k in range(5):
        band = p[(xs >= edges[k]) & (xs <= edges[k + 1])]
        centers.append(float(np.mean(band[:, 0] * sg)))
        ys = np.sort(band[:, 1])[::-1]           # y mayor = base (muneca)
        span = float(ys[0] - ys[-1])
        win = max(0.003, span * 0.035)
        cuts = []
        for q in (1.0, 2.0 / 3.0, 1.0 / 3.0, 0.0):  # 4 cortes -> 3 falanges
            lev = float(np.quantile(ys, q))
            sel = band[np.abs(band[:, 1] - lev) <= win]
            if len(sel) < 3:
                sel = band[np.argsort(np.abs(band[:, 1] - lev))[:max(3, len(band) // 12)]]
            cuts.append(np.median(sel, axis=0))
        geo[side]["cuts"].append(cuts)
    print("MANO %s bandas=%s half=%.5f" %
          (side, [round(c, 4) for c in centers], half))

def snap(point, cloud):
    """Punto real de la malla mas cercano: garantiza que el hueso este dentro de la mano."""
    d = np.linalg.norm(cloud - point, axis=1)
    return cloud[int(np.argmin(d))].copy()

bpy.context.view_layer.objects.active = arm
if bpy.context.object and bpy.context.object.mode != 'OBJECT':
    bpy.ops.object.mode_set(mode='OBJECT')
bpy.ops.object.mode_set(mode='EDIT')
eb = arm.data.edit_bones
for side in ("L", "R"):
    sg, half = geo[side]["sign"], geo[side]["half"]
    cloud = co[((co[:, 0] * sg > 0.14) & (co[:, 1] < 0.010) &
                (co[:, 2] < 0.010) & (co[:, 2] > -0.10))]
    for k, finger in enumerate(FINGERS):
        cuts = sorted((snap(c, cloud) for c in geo[side]["cuts"][k]),
                      key=lambda v: -v[1])   # y descendente: base -> punta
        geo[side]["cuts"][k] = [tuple(float(x) for x in c) for c in cuts]
        print("   %-7s.%s cortes Y=%s" % (finger, side,
              [round(float(c[1]), 4) for c in cuts]))
        for seg in (1, 2, 3):
            b = eb["%s.%02d.%s" % (finger, seg, side)]
            b.head, b.tail = cuts[seg - 1], cuts[seg]
            b.parent = eb["hand." + side]
            b.use_connect = False
            b.use_deform = True
bpy.ops.object.mode_set(mode='OBJECT')
print("Dedos reposicionados con vertices reales de la malla.")

# ---------------------------------------------------------------- 2) puntuaciones por cercania
bones = [b for b in arm.data.bones if b.use_deform]
names = [b.name for b in bones]
M = len(bones)
heads = np.array([list(b.head_local) for b in bones], dtype=np.float64)
tails = np.array([list(b.tail_local) for b in bones], dtype=np.float64)
seg = tails - heads
lengths = np.sqrt(np.einsum("ij,ij->i", seg, seg))
len2 = np.maximum(lengths ** 2, 1e-12)

finger_info = {}
for side in ("L", "R"):
    g = geo[side]
    for k, finger in enumerate(FINGERS):
        for s in (1, 2, 3):
            finger_info["%s.%02d.%s" % (finger, s, side)] = (g["sign"], g["centers"][k], g["half"])

hand_zone = (np.abs(co[:, 0]) > 0.14) & (co[:, 1] < 0.010) & (co[:, 2] < 0.010) & (co[:, 2] > -0.10)
hips_z = arm.data.bones["hips"].head_local.z
palm = co[:, 1] > -0.015

scores = np.zeros((N, M), dtype=np.float64)
for j, b in enumerate(bones):
    nm = b.name
    v = co - heads[j]
    t = np.clip(np.einsum("ij,j->i", v, seg[j]) / len2[j], 0.0, 1.0)
    diff = co - (heads[j] + t[:, None] * seg[j])
    dist = np.sqrt(np.einsum("ij,ij->i", diff, diff))
    cap = lengths[j] * (1.5 if nm in finger_info else 2.5)
    sc = np.where(dist <= cap, 1.0 / (dist + 0.004), 0.0)

    if nm.endswith(".L") or nm.endswith(".R"):
        sg = 1.0 if nm.endswith(".L") else -1.0
        sc *= np.where(co[:, 0] * sg > -0.005, 1.0, 0.0)
    if nm.startswith(("shoulder", "upperArm", "lowerArm", "hand")):
        sc *= np.where(co[:, 2] < hips_z - 0.01, 0.0, 1.0)
    if nm.startswith(("upperLeg", "lowerLeg", "foot")):
        sc *= np.where(co[:, 2] < hips_z + 0.025, 1.0, 0.0)
    if nm in ("head", "neck"):
        sc *= np.where(np.abs(co[:, 0]) < 0.13, 1.0, 0.0)

    if nm in finger_info:
        sg, center, half = finger_info[nm]
        band = np.abs(co[:, 0] * sg - center) <= half * 1.15
        sc *= np.where(hand_zone & band & ~palm, 1.0, 0.0)
    if nm.startswith("hand."):
        sc *= np.where(hand_zone, np.where(palm, 3.0, 0.35), 0.0)
    scores[:, j] = sc

def top4(s):
    idx = np.argsort(-s, axis=1)[:, :4]
    k = np.zeros_like(s)
    np.put_along_axis(k, idx, 1.0, axis=1)
    s = s * k
    return s / np.maximum(s.sum(axis=1, keepdims=True), 1e-12)

# suavizado por topologia (dentro de cada isla, porque las islas no comparten aristas)
edges = np.empty(len(mesh.data.edges) * 2, dtype=np.int32)
mesh.data.edges.foreach_get("vertices", edges)
edges = edges.reshape(-1, 2)
deg = np.zeros(N, dtype=np.int32)
np.add.at(deg, edges[:, 0], 1)
np.add.at(deg, edges[:, 1], 1)
flat = np.empty(int(deg.sum()), dtype=np.int32)
pos = np.zeros(N, dtype=np.int64)
for a, b in edges:
    flat[pos[a]] = b; pos[a] += 1
    flat[pos[b]] = a; pos[b] += 1
scores = top4(scores)
for _ in range(2):
    s = np.zeros_like(scores)
    np.add.at(s, flat, scores[flat])
    scores = top4(0.7 * scores + 0.3 * s / np.maximum(deg[:, None], 1))

# ---------------------------------------------------------------- 3) islas -> un solo hueso
parent = np.arange(N)
def find(a):
    while parent[a] != a:
        parent[a] = parent[parent[a]]
        a = parent[a]
    return a
for a, b in edges:
    ra, rb = find(a), find(b)
    if ra != rb:
        parent[rb] = ra
island = np.array([find(v) for v in range(N)])
uniq, inv = np.unique(island, return_inverse=True)
tot = np.zeros((len(uniq), M), dtype=np.float64)
np.add.at(tot, inv, scores)
owner = np.argmax(tot, axis=1)
chosen = owner[inv]
# --- separacion explicita palma / dedos por isla ---
# Una isla ancha (abarca varias bandas en X) es PALMA -> mano.
# Una isla estrecha dentro de una banda es DEDO -> la falange con mas cercania.
for ui in range(len(uniq)):
    ids = np.flatnonzero(inv == ui)
    q = co[ids]
    c = q.mean(axis=0)
    if not (abs(c[0]) > 0.14 and c[1] < 0.010 and -0.10 < c[2] < 0.010):
        continue
    sg = 1 if c[0] > 0 else -1
    xr = q[:, 0] * sg
    side = "L" if sg > 0 else "R"
    g = geo[side]
    xmed = float(np.median(xr))
    bi = int(np.clip(np.searchsorted(np.array(g["edges"]), xmed) - 1, 0, 4))
    if c[1] > -0.015:                 # palma / muneca (zona comun a las 5 bandas)
        chosen[ids] = names.index("hand." + side)
        continue
    finger = FINGERS[bi]
    # el dedo avanza en -Y: cada falange recibe las islas entre sus dos cortes Y
    cy = g["cuts"][bi]
    s = 1
    while s < 3 and c[1] < cy[s][1]:
        s += 1
    chosen[ids] = names.index("%s.%02d.%s" % (finger, s, side))

# --- equilibrado: ninguna falange se queda sin geometria ---
cent = np.array([co[np.flatnonzero(inv == ui)].mean(axis=0) for ui in range(len(uniq))])
per_island = chosen[np.array([np.flatnonzero(inv == ui)[0] for ui in range(len(uniq))])]
counts = np.bincount(chosen, minlength=M)
icounts = np.bincount(per_island, minlength=M)
for side in ("L", "R"):
    sg = geo[side]["sign"]
    for k, finger in enumerate(FINGERS):
        for s in (1, 2, 3):
            nm = "%s.%02d.%s" % (finger, s, side)
            gi = names.index(nm)
            if counts[gi] > 0:
                continue
            h, t = heads[gi], tails[gi]
            v = t - h
            u = np.clip(((cent - h) @ v) / max(float(v @ v), 1e-12), 0.0, 1.0)
            d = np.linalg.norm(cent - (h + u[:, None] * v), axis=1)
            band = (cent[:, 0] * sg >= geo[side]["edges"][k]) & \
                   (cent[:, 0] * sg <= geo[side]["edges"][k + 1]) & \
                   (cent[:, 1] < -0.015) & (cent[:, 2] > -0.10)
            cand = np.flatnonzero(band)
            order = cand[np.argsort(d[cand])]
            taken = 0
            for ui in order:
                old = per_island[ui]
                if icounts[old] <= 1:     # no quitarle su ultima isla a otro hueso
                    continue
                per_island[ui] = gi
                counts[old] -= 1
                counts[gi] += 1
                icounts[old] -= 1
                icounts[gi] += 1
                taken += 1
                if taken == 4:
                    break
# devolver el resultado equilibrado a los vertices
chosen = per_island[inv]

# si una isla quedo sin puntuacion, se queda con el hueso mas cercano a su centro
empty = tot.sum(axis=1) <= 1e-12
if empty.any():
    for ui in np.flatnonzero(empty):
        ids = np.flatnonzero(inv == ui)
        c = co[ids].mean(axis=0)
        if abs(c[0]) > 0.14 and c[1] < 0.010 and -0.10 < c[2] < 0.010:
            continue                      # la mano ya tiene asignacion geometrica
        d0 = np.sqrt(((co[ids, None, :] - heads[None, :, :]) ** 2).sum(axis=2))
        chosen[ids] = int(np.argmin(d0.mean(axis=0)))
print("Islas: %d | asignadas a %d huesos distintos" % (len(uniq), len(np.unique(chosen))))

# ---------------------------------------------------------------- 4) escribir grupos
for g in list(mesh.vertex_groups):
    mesh.vertex_groups.remove(g)
groups = [mesh.vertex_groups.new(name=n) for n in names]
for j, g in enumerate(groups):
    ids = np.flatnonzero(chosen == j)
    if ids.size:
        g.add(ids.tolist(), 1.0, "REPLACE")
for mod in mesh.modifiers:
    if mod.type == 'ARMATURE':
        mod.object = arm
        mod.use_vertex_groups = True
        mod.use_bone_envelopes = False

infl = np.array([len([g for g in v.groups if g.weight > 1e-6]) for v in mesh.data.vertices])
print("Pesos finales: influencias max=%d | suma min=%.6f max=%.6f | vertices=%d" %
      (infl.max(), min(sum(g.weight for g in v.groups) for v in mesh.data.vertices),
       max(sum(g.weight for g in v.groups) for v in mesh.data.vertices), N))

bpy.ops.wm.save_as_mainfile(filepath=OUT)
print("GUARDADO:", OUT)
