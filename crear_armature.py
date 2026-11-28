"""
Crea un esqueleto humanoide para el robot que ya esta en la escena y lo une a la malla
con pesos automaticos. Los huesos tienen los nombres que usa blender_receiver.py.
Uso: Blender -> Scripting -> Text > Open -> Run Script (con el robot en la escena, en Object Mode).
Supone que el robot mira hacia el frente (-Y), de pie sobre Z, con los brazos algo abiertos.
"""
import bpy
from mathutils import Vector

# 1) Encontrar la malla del robot (la mas grande, sin contar la Icosphere auxiliar)
meshes = [o for o in bpy.data.objects if o.type == 'MESH' and o.name != 'Icosphere'
          and o.visible_get()]
if not meshes:
    raise RuntimeError("No encuentro la malla del robot")


def bbox_world(o):
    pts = [o.matrix_world @ Vector(c) for c in o.bound_box]
    mn = Vector((min(p.x for p in pts), min(p.y for p in pts), min(p.z for p in pts)))
    mx = Vector((max(p.x for p in pts), max(p.y for p in pts), max(p.z for p in pts)))
    return mn, mx


mesh = max(meshes, key=lambda o: (bbox_world(o)[1] - bbox_world(o)[0]).z)
mn, mx = bbox_world(mesh)
H = mx.z - mn.z
cx, cy, z0 = (mn.x + mx.x) / 2, (mn.y + mx.y) / 2, mn.z
print("Malla:", mesh.name, "altura:", round(H, 3))


def P(x, z, y=0.0):
    """x,z,y como fraccion de la altura H, relativo al centro del robot."""
    return Vector((cx + x * H, cy + y * H, z0 + z * H))


# 2) Crear el armature
if bpy.context.object and bpy.context.object.mode != 'OBJECT':
    bpy.ops.object.mode_set(mode='OBJECT')
arm_data = bpy.data.armatures.new("Armature")
arm = bpy.data.objects.new("Armature", arm_data)
bpy.context.scene.collection.objects.link(arm)
bpy.context.view_layer.objects.active = arm
arm.select_set(True)
bpy.ops.object.mode_set(mode='EDIT')
eb = arm_data.edit_bones


def bone(name, head, tail, parent=None, connect=False):
    b = eb.new(name)
    b.head, b.tail = head, tail
    if parent:
        b.parent = eb[parent]
        b.use_connect = connect
    return b


# Columna y cabeza
bone("hips",   P(0, 0.52), P(0, 0.58))
bone("spine",  P(0, 0.58), P(0, 0.68), "hips", True)
bone("chest",  P(0, 0.68), P(0, 0.84), "spine", True)
bone("neck",   P(0, 0.84), P(0, 0.88), "chest", True)
bone("head",   P(0, 0.88), P(0, 0.98), "neck", True)

# Brazos (L = +X, R = -X). Ajusta estos numeros si tu robot tiene otras proporciones.
for s, side in ((1, "L"), (-1, "R")):
    bone(f"shoulder.{side}",  P(0.02 * s, 0.82), P(0.13 * s, 0.82), "chest")
    bone(f"upperArm.{side}",  P(0.13 * s, 0.82), P(0.19 * s, 0.63), f"shoulder.{side}", True)
    bone(f"lowerArm.{side}",  P(0.19 * s, 0.63), P(0.22 * s, 0.46), f"upperArm.{side}", True)
    bone(f"hand.{side}",      P(0.22 * s, 0.46), P(0.23 * s, 0.39), f"lowerArm.{side}", True)

# Piernas
for s, side in ((1, "L"), (-1, "R")):
    bone(f"upperLeg.{side}",  P(0.05 * s, 0.52), P(0.06 * s, 0.28), "hips")
    bone(f"lowerLeg.{side}",  P(0.06 * s, 0.28), P(0.06 * s, 0.05), f"upperLeg.{side}", True)
    bone(f"foot.{side}",      P(0.06 * s, 0.05), P(0.06 * s, 0.02, -0.08), f"lowerLeg.{side}", True)

bpy.ops.object.mode_set(mode='OBJECT')

# 3) Unir la malla al esqueleto con pesos automaticos
bpy.ops.object.select_all(action='DESELECT')
mesh.select_set(True)
arm.select_set(True)
bpy.context.view_layer.objects.active = arm
try:
    bpy.ops.object.parent_set(type='ARMATURE_AUTO')
    print("Pesos automaticos OK")
except RuntimeError as e:
    print("Pesos automaticos fallaron, uso envolventes:", e)
    bpy.ops.object.parent_set(type='ARMATURE_ENVELOPE')

arm.show_in_front = True
print("Listo. Ahora corre blender_receiver.py")
