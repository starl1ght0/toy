"""Создаёт настоящий .ico из icon.png (файл icon.ico в import — это PNG)."""
import os
import subprocess
import sys

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(BASE, "import", "icon.png")
DST = os.path.join(BASE, "import", "app_icon.ico")

ps = f"""
Add-Type -AssemblyName System.Drawing
$bmp = [System.Drawing.Bitmap]::FromFile('{SRC.replace("'", "''")}')
$icon = [System.Drawing.Icon]::FromHandle($bmp.GetHicon())
$fs = [System.IO.File]::Create('{DST.replace("'", "''")}')
$icon.Save($fs)
$fs.Close()
$bmp.Dispose()
$icon.Dispose()
"""
subprocess.check_call(["powershell", "-NoProfile", "-Command", ps])
print("Created", DST, "size", os.path.getsize(DST))
