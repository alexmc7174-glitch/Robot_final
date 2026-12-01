@echo off
cd /d "%~dp0"
echo Imitando video en Blender. Presiona q en la ventana del emisor para salir.
python mocap_producer_video.py
pause
