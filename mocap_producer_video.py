"""
Atajo para que el avatar imite el video enviado por la estudiante.

Uso:
  python mocap_producer_video.py

Antes debe estar Blender abierto con blender_consumer_modal.py ejecutado.
"""
import os
import mocap_producer as productor

BASE = os.path.dirname(os.path.abspath(__file__))
productor.VIDEO_SOURCE = os.path.join(BASE, "video_demostrativo_mocap.mp4")
productor.main()
