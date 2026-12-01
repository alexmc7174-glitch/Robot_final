"""
Extrae telemetria articular de retargeting_humanoide.blend y genera un CSV
listo para reproduccion en controladores ROS 2.

Uso:
  blender.exe -b retargeting_humanoide.blend --python extract_telemetry_ros.py

Salida: joint_telemetry_ros.csv
"""
import bpy, csv, os

BASE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(BASE, "joint_telemetry_ros.csv")
arm = next(o for o in bpy.data.objects if o.type == 'ARMATURE')
sc = bpy.context.scene
DT = 1.0 / 30.0

names = [p.name.replace(".", "_").lower() for p in arm.pose.bones]
rows = []
prev = {n: 0.0 for n in names}

for frame in range(sc.frame_start, sc.frame_end + 1):
    sc.frame_set(frame)
    bpy.context.view_layer.update()
    t = frame * DT
    for pb in arm.pose.bones:
        name = pb.name.replace(".", "_").lower()
        pos = float(pb.matrix_basis.to_quaternion().angle)
        vel = (pos - prev[name]) / DT
        prev[name] = pos
        rows.append([
            "%.6f" % t, "base_link", name, "%.6f" % pos,
            "%.6f" % vel, "0.000000",
        ])

with open(OUT, "w", newline="", encoding="utf-8") as f:
    w = csv.writer(f)
    w.writerow(["stamp_sec", "frame_id", "joint", "position_rad",
                "velocity_rad_s", "effort"])
    w.writerows(rows)

print("CSV ROS 2:", OUT, "filas:", len(rows))
