"""Загрузка изображений для Tkinter (PNG через stdlib, JPG через System.Drawing на Windows)."""
from __future__ import annotations

import os
import subprocess
import sys
import tempfile
import tkinter as tk
from tkinter import PhotoImage


def _try_pillow(master: tk.Widget, path: str, size: tuple[int, int]):
    try:
        from PIL import Image, ImageTk

        img = Image.open(path)
        img.thumbnail(size, Image.Resampling.LANCZOS)
        return ImageTk.PhotoImage(img, master=master)
    except Exception:
        return None


def _jpg_via_powershell(path: str, size: tuple[int, int]) -> str | None:
    if sys.platform != "win32":
        return None
    out = os.path.join(tempfile.gettempdir(), f"mir_igr_{os.getpid()}_{os.path.basename(path)}.png")
    w, h = size
    ps = (
        f"Add-Type -AssemblyName System.Drawing; "
        f"$img=[System.Drawing.Image]::FromFile('{path.replace(chr(39), chr(39)+chr(39))}'); "
        f"$thumb=$img.GetThumbnailImage({w},{h},$null,[IntPtr]::Zero); "
        f"$thumb.Save('{out.replace(chr(39), chr(39)+chr(39))}', "
        f"[System.Drawing.Imaging.ImageFormat]::Png); "
        f"$img.Dispose(); $thumb.Dispose()"
    )
    try:
        subprocess.run(
            ["powershell", "-NoProfile", "-Command", ps],
            check=True,
            capture_output=True,
            timeout=15,
        )
        if os.path.isfile(out):
            return out
    except Exception:
        pass
    return None


def load_photo(master: tk.Widget, path: str | None, size: tuple[int, int] = (150, 110)):
    if not path or not os.path.isfile(path):
        return None

    photo = _try_pillow(master, path, size)
    if photo is not None:
        return photo

    ext = os.path.splitext(path)[1].lower()
    load_path = path
    temp_png = None
    if ext in (".jpg", ".jpeg"):
        temp_png = _jpg_via_powershell(path, size)
        if temp_png:
            load_path = temp_png

    if os.path.splitext(load_path)[1].lower() == ".png":
        try:
            img = PhotoImage(master=master, file=load_path)
            if img.width() > size[0] or img.height() > size[1]:
                factor = max(img.width() // size[0], img.height() // size[1], 1)
                img = img.subsample(factor, factor)
            return img
        except Exception:
            pass
    return None
