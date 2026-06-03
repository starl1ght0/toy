import os
import sys
import tkinter as tk
from tkinter import ttk

# Руководство по стилю (Прил_3)
MAIN_BG = "#FFFFFF"
ACCENT_BG = "#F5DEB3"
ACCENT_COLOR = "#DEB887"
DISCOUNT_HIGH_BG = "#FFDEAD"  # скидка > 17%

FONT_FAMILY = "Arial"

STORE_NAME = 'ООО «МирИгрушек»'


def get_resource_path(rel_path: str) -> str:
    base_path = getattr(sys, "_MEIPASS", os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    return os.path.join(base_path, rel_path)


def get_import_path(filename: str) -> str:
    return get_resource_path(os.path.join("import", filename))


def _import_dir() -> str:
    if getattr(sys, "frozen", False) and hasattr(sys, "_MEIPASS"):
        return os.path.join(sys._MEIPASS, "import")
    base = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    for candidate in (
        os.path.join(base, "import"),
        os.path.join(base, "Модуль 1", "import"),
    ):
        if os.path.isdir(candidate):
            return candidate
    return os.path.join(base, "import")


def product_card_bg(discount_percent: float) -> str:
    if discount_percent is not None and float(discount_percent) > 17:
        return DISCOUNT_HIGH_BG
    return MAIN_BG


def set_window_icon(window: tk.Tk | tk.Toplevel) -> None:
    for icon_name in ("app_icon.ico", "icon.ico", "Icon.ico"):
        path = os.path.join(_import_dir(), icon_name)
        if os.path.isfile(path):
            try:
                window.iconbitmap(path)
                return
            except Exception:
                pass


def load_logo_photo(master: tk.Widget, max_width: int = 180):
    from .image_loader import load_photo

    for logo_name in ("icon.png", "Icon.png", "icon.jpg", "Icon.jpg", "picture.png"):
        path = os.path.join(_import_dir(), logo_name)
        if os.path.isfile(path):
            photo = load_photo(master, path, (max_width, max_width))
            if photo is not None:
                return photo
    return None


def _find_import_image(image_file: str) -> str | None:
    folder = _import_dir()
    direct = os.path.join(folder, image_file)
    if os.path.isfile(direct):
        return direct
    target = os.path.basename(image_file).lower()
    if os.path.isdir(folder):
        for name in os.listdir(folder):
            if name.lower() == target:
                return os.path.join(folder, name)
    return None


def load_product_photo(master: tk.Widget, image_file: str | None, size: tuple[int, int] = (150, 110)):
    if not image_file:
        return None
    path = _find_import_image(image_file)
    if not path:
        return None
    from .image_loader import load_photo

    return load_photo(master, path, size)


def configure_ttk_style() -> ttk.Style:
    style = ttk.Style()
    try:
        style.theme_use("clam")
    except tk.TclError:
        pass

    style.configure(".", font=(FONT_FAMILY, 12), background=MAIN_BG, foreground="#000000")
    style.configure("Accent.TFrame", background=ACCENT_BG)
    style.configure("Main.TFrame", background=MAIN_BG)

    style.configure(
        "Treeview",
        font=(FONT_FAMILY, 12),
        rowheight=26,
        background=MAIN_BG,
        fieldbackground=MAIN_BG,
        foreground="#000000",
    )
    style.configure(
        "Treeview.Heading",
        font=(FONT_FAMILY, 12, "bold"),
        background=ACCENT_BG,
        foreground="#000000",
    )
    style.map("Treeview", background=[("selected", ACCENT_COLOR)])

    style.configure("TNotebook", background=ACCENT_BG)
    style.configure(
        "TNotebook.Tab",
        font=(FONT_FAMILY, 12, "bold"),
        padding=(14, 8),
        background=ACCENT_BG,
        foreground="#000000",
    )
    style.map("TNotebook.Tab", background=[("selected", ACCENT_COLOR)])

    style.configure(
        "Accent.TButton",
        font=(FONT_FAMILY, 12, "bold"),
        padding=(14, 8),
        background=ACCENT_COLOR,
    )
    style.map("Accent.TButton", background=[("active", ACCENT_COLOR)])

    style.configure("TButton", font=(FONT_FAMILY, 12), padding=(12, 6), background=ACCENT_COLOR)
    style.map("TButton", background=[("active", ACCENT_COLOR)])

    return style


def pack_header(master: tk.Widget, text: str, bg: str = MAIN_BG):
    header = tk.Label(
        master,
        text=text,
        bg=bg,
        fg="#000000",
        font=(FONT_FAMILY, 20, "bold"),
    )
    header.pack(fill="x", padx=14, pady=(12, 4))
    return header


def pack_accent_strip(master: tk.Widget, height: int = 8, color: str = ACCENT_BG):
    strip = tk.Frame(master, bg=color, height=height)
    strip.pack(fill="x")
    return strip


def pack_store_banner(master: tk.Widget, title: str, subtitle: str = ""):
    banner = tk.Frame(master, bg=MAIN_BG)
    banner.pack(fill="x", padx=14, pady=(0, 6))

    photo = load_logo_photo(banner, max_width=200)
    if photo is not None:
        master._logo_photo = photo
        tk.Label(banner, image=photo, bg=MAIN_BG).pack(side="left", padx=(0, 16))

    text_block = tk.Frame(banner, bg=MAIN_BG)
    text_block.pack(side="left", fill="y")
    tk.Label(
        text_block,
        text=title,
        bg=MAIN_BG,
        fg="#000000",
        font=(FONT_FAMILY, 22, "bold"),
        anchor="w",
    ).pack(anchor="w")
    if subtitle:
        tk.Label(
            text_block,
            text=subtitle,
            bg=MAIN_BG,
            fg="#333333",
            font=(FONT_FAMILY, 12),
            anchor="w",
        ).pack(anchor="w", pady=(4, 0))

    return banner
