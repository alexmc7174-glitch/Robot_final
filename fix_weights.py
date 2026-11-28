"""
Repara el rigging de geometry_0: calcula pesos por cercania a segmentos de hueso,
suaviza sobre la topologia, normaliza y verifica deformations en background.
"""
import bpy
import numpy as np

OUT = r"C:\Users\DELL\Downloads\files (9)\untitled_fixed.blend"

arm = bpy.data.objects["Armature"]
mesh = bpy.data.objects["geometry_0"]

print("=" * 72)
print("REPARANDO RIG")
print("=" * 72)
print("Armature parent:", arm.parent, "| scale:", tuple(round(x, 5) for x in arm.scale))
print("Mesh parent:", mesh.parent.name if mesh.parent else None,
      "| scale:", tuple(round(x, 5) for x in mesh.scale))
print("Mesh matrix_parent_inverse:")
for row in mesh.matrix_parent_inverse:
    print("   ", tuple(round(x, 5) for x in row))
for mod in mesh.modifiers:
    if mod.type == 'ARMATURE':
        print("Modificador:", mod.name, "->", mod.object.name,
              "| use_vertex_groups:", mod.use_vertex_groups,
              "| use_bone_envelopes:", getattr(mod, "use_bone_envelopes", None))

# ---------------------------------------------------------------- 0) pose neutra
# El .blend original tenia los brazos rotados a mano (pruebas del usuario).
# Para teleoperar conviene partir de la pose de reposo.
modes_original = {pb.name: pb.rotation_mode for pb in arm.pose.bones}
for pb in arm.pose.bones:
    pb.matrix_basis.identity()
bpy.context.view_layer.update()

# ---------------------------------------------------------------- 1) huesos deformantes
bones = [b for b in arm.data.bones if b.use_deform]
names = [b.name for b in bones]
M = len(bones)
N = len(mesh.data.vertices)
print("Vertices:", N, "| huesos deformantes:", M)

# ---------------------------------------------------------------- 2) coords malla -> armature
co = np.empty(N * 3, dtype=np.float64)
mesh.data.vertices.foreach_get("co", co)
co = co.reshape(N, 3)
to_arm = arm.matrix_world.inverted() @ mesh.matrix_world
A = np.array([list(r) for r in to_arm], dtype=np.float64)
co_a = np.hstack((co, np.ones((N, 1)))) @ A.T
co_a = co_a[:, :3]

heads = np.array([list(b.head_local) for b in bones], dtype=np.float64)
tails = np.array([list(b.tail_local) for b in bones], dtype=np.float64)
seg = tails - heads
seg_len2 = np.einsum("ij,ij->i", seg, seg)

# ---------------------------------------------------------------- 3) pesos por distancia a segmento
scores = np.empty((N, M), dtype=np.float64)
r2 = 0.0004  # radio de influencia suave ~= 2 cm
hips_z = arm.data.bones["hips"].head_local.z
hand_min_z = min(arm.data.bones["hand.L"].tail_local.z,
                 arm.data.bones["hand.R"].tail_local.z)

for j, b in enumerate(bones):
    v = co_a - heads[j]
    t = np.clip(np.einsum("ij,j->i", v, seg[j]) / seg_len2[j], 0.0, 1.0)
    closest = heads[j] + t[:, None] * seg[j]
    diff = co_a - closest
    dist2 = np.einsum("ij,ij->i", diff, diff)
    s = 1.0 / (dist2 + r2)

    # Guardas anatomicas: evita que un hueso de un lado capture vertices del otro,
    # que las piernas capturen el torso, o que los brazos capturen las piernas.
    nm = b.name
    if nm.endswith(".L") or nm.endswith(".R"):
        sgn = 1.0 if nm.endswith(".L") else -1.0
        s *= np.where(co_a[:, 0] * sgn > -0.005, 1.0, 0.02)
    if nm.startswith("upperLeg") or nm.startswith("lowerLeg") or nm.startswith("foot"):
        s *= np.where(co_a[:, 2] < hips_z + 0.025, 1.0, 0.03)
    if nm in ("head", "neck"):
        s *= np.where(np.abs(co_a[:, 0]) < 0.13, 1.0, 0.05)
    scores[:, j] = s

# Solo los 4 huesos mas cercanos aportan (evita ruido de huesos lejanos)
top = np.argsort(-scores, axis=1)[:, :4]
keep = np.zeros_like(scores)
np.put_along_axis(keep, top, 1.0, axis=1)
scores *= keep
scores /= scores.sum(axis=1, keepdims=True)

# ---------------------------------------------------------------- 4) suavizado por topologia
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
    scores = 0.65 * scores + 0.35 * mean

scores[scores < 0.0015] = 0.0
scores /= scores.sum(axis=1, keepdims=True)
print("Pesos calculados. rango suma:", round(float(scores.sum(axis=1).min()), 5),
      round(float(scores.sum(axis=1).max()), 5))

# ---------------------------------------------------------------- 5) escribir vertex groups
for g in list(mesh.vertex_groups):
    mesh.vertex_groups.remove(g)
groups = [mesh.vertex_groups.new(name=n) for n in names]

Q = 1024
q = np.rint(scores * Q).astype(np.int32)
diff = Q - q.sum(axis=1)
q[np.arange(N), q.argmax(axis=1)] += diff

for j, g in enumerate(groups):
    col = q[:, j]
    for val in np.unique(col):
        if val <= 0:
            continue
        idx = np.flatnonzero(col == val).tolist()
        g.add(idx, float(val) / Q, "REPLACE")

print("Grupos escritos:", len(mesh.vertex_groups))
for g in mesh.vertex_groups:
    cnt = sum(1 for v in mesh.data.vertices
              for m in v.groups if m.group == g.index and m.weight > 0)
    print("   %-18s verts=%d" % (g.name, cnt))

for mod in mesh.modifiers:
    if mod.type == 'ARMATURE':
        mod.object = arm
        mod.use_vertex_groups = True
        mod.use_bone_envelopes = False
        mod.show_viewport = True
        mod.show_render = True

# ---------------------------------------------------------------- 6) verificacion
def eval_coords():
    dg = bpy.context.evaluated_depsgraph_get()
    dg.update()
    ev = mesh.evaluated_get(dg)
    m = ev.to_mesh()
    arr = np.empty(len(m.vertices) * 3, dtype=np.float64)
    m.vertices.foreach_get("co", arr)
    ev.to_mesh_clear()
    return arr.reshape(-1, 3)


bpy.context.view_layer.update()
base = eval_coords()
print("-" * 72)
print("VERIFICACION (malla evaluada con depsgraph)")
print("-" * 72)

for bname, axis, ang in (("upperArm.L", 0, 0.8), ("upperLeg.L", 0, 0.6)):
    pb = arm.pose.bones[bname]
    pb.rotation_mode = 'XYZ'
    pb.rotation_euler = (0.0, 0.0, 0.0)
    pb.rotation_euler[axis] = ang
    bpy.context.view_layer.update()
    after = eval_coords()
    d = np.linalg.norm(after - base, axis=1)
    j = names.index(bname)
    region = scores[:, j] > 0.3
    print("Rota %-12s %.2f rad eje %d -> max_delta=%.6f m | verts movidos=%d/%d | "
          "delta medio en su region=%.6f m" %
          (bname, ang, axis, float(d.max()), int((d > 1e-5).sum()), N,
           float(d[region].mean()) if region.any() else -1))
    pb.rotation_euler = (0.0, 0.0, 0.0)
    bpy.context.view_layer.update()

# prueba conjunta
for bname, axis, ang in (("upperArm.L", 0, 0.8), ("upperLeg.L", 0, 0.6)):
    pb = arm.pose.bones[bname]
    pb.rotation_mode = 'XYZ'
    pb.rotation_euler = (0.0, 0.0, 0.0)
    pb.rotation_euler[axis] = ang
bpy.context.view_layer.update()
after = eval_coords()
d = np.linalg.norm(after - base, axis=1)
print("Rotacion conjunta -> max_delta=%.6f m | verts movidos=%d/%d" %
      (float(d.max()), int((d > 1e-5).sum()), N))

# restaurar pose neutra y modos de rotacion originales
for pb in arm.pose.bones:
    pb.rotation_mode = modes_original[pb.name]
    pb.matrix_basis.identity()
bpy.context.view_layer.update()
after_restore = eval_coords()
print("Tras restaurar pose -> max_delta vs inicial=%.9f m" %
      float(np.linalg.norm(after_restore - base, axis=1).max()))

bpy.ops.wm.save_as_mainfile(filepath=OUT)
print("GUARDADO:", OUT)
