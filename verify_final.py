"""
FASE 5a - Tabla de verificacion con malla evaluada (depsgraph).
Uso: blender.exe -b "untitled_final.blend" --python verify_final.py
"""
import bpy, numpy as np

arm = next(o for o in bpy.data.objects if o.type == 'ARMATURE')
mesh = bpy.data.objects["geometry_0"]
N = len(mesh.data.vertices)

def coords_eval():
    dg = bpy.context.evaluated_depsgraph_get(); dg.update()
    ev = mesh.evaluated_get(dg); m = ev.to_mesh()
    a = np.empty(len(m.vertices) * 3, dtype=np.float64)
    m.vertices.foreach_get("co", a); ev.to_mesh_clear()
    return a.reshape(-1, 3)

def owner_ids():
    out = np.empty(N, dtype=np.int32)
    for v in mesh.data.vertices:
        g = max(v.groups, key=lambda x: x.weight) if v.groups else None
        out[v.index] = g.group if g else -1
    return out

names = [g.name for g in mesh.vertex_groups]
own = owner_ids()

def descendants(bname):
    res = {bname}
    changed = True
    while changed:
        changed = False
        for b in arm.data.bones:
            if b.parent and b.parent.name in res and b.name not in res:
                res.add(b.name); changed = True
    return res

def mask_bones(bs):
    return np.isin(own, [names.index(b) for b in bs if b in names])

for pb in arm.pose.bones:
    pb.matrix_basis.identity()
bpy.context.view_layer.update()
base = coords_eval()
raw = np.empty(N * 3, dtype=np.float64); mesh.data.vertices.foreach_get("co", raw)
print("RESTO: max_delta evaluada vs original = %.9f m" %
      float(np.linalg.norm(base - raw.reshape(-1, 3), axis=1).max()))
print("=" * 94)
print("%-13s %6s %8s %8s %8s %8s %8s %7s %s" %
      ("HUESO", "ANG", "LARGO", "DENTROmax", "FUERAmax", "MAX/mov", "MAX/largo", "MOVidos", "ESTADO"))
print("-" * 94)

tests = [
    ("upperArm.L", 0.5), ("lowerArm.L", 0.5), ("upperLeg.L", 0.5),
    ("index.02.L", 0.7), ("thumb.01.R", 0.7),
]
for bn, ang in tests:
    pb = arm.pose.bones[bn]
    inside = mask_bones(descendants(bn))
    outside = ~inside
    old = pb.rotation_mode
    pb.rotation_mode = 'XYZ'
    pb.rotation_euler = (ang, 0.0, 0.0)
    bpy.context.view_layer.update()
    d = np.linalg.norm(coords_eval() - base, axis=1)
    L = arm.data.bones[bn].length
    ratio = float(d.max()) / L
    din = float(d[inside].max()) if inside.any() else -1.0
    dout = float(d[outside].max()) if outside.any() else -1.0
    state = "OK" if (din > 1e-5 and dout < 0.02 and ratio < 4.0) else "REVISAR"
    print("%-13s %6.2f %8.4f %8.5f %8.5f %8.5f %8.2f %7d %s" %
          (bn, ang, L, din, dout, float(d.max()), ratio, int((d > 1e-5).sum()), state))
    pb.rotation_mode = old
    pb.matrix_basis.identity()
    bpy.context.view_layer.update()
print("=" * 94)
print("Dedos con islas asignadas:")
for side in ("L", "R"):
    row = []
    for f in ("thumb", "index", "middle", "ring", "pinky"):
        counts = []
        for s in (1, 2, 3):
            gi = names.index("%s.%02d.%s" % (f, s, side))
            counts.append(str(int((own == gi).sum())))
        row.append("%s=%s" % (f, ",".join(counts)))
    print("   %s: %s" % (side, " | ".join(row)))
