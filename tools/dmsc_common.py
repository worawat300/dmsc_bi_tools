#!/usr/bin/env python3
"""
dmsc_common.py
ส่วนกลางที่ทุกโปรแกรมใช้ร่วมกัน (CustomTkinter):
สี (สว่าง/มืด) ฟอนต์ ส่วนหัว การ์ด ช่องเลือกไฟล์ ช่องตัวเลข ปุ่มเลือกแบบแถบ กล่อง log
และตัวรันงานเบื้องหลัง (หน้าต่างไม่ค้างระหว่างประมวลผล)

ตัวแปรสภาพแวดล้อมที่ใช้ได้:
    DMSC_THEME = light | dark | system   (ค่าเริ่มต้น system: ตามระบบปฏิบัติการ)
    DMSC_SCALE = 1.25 เป็นต้น            (ขยายทั้งหน้าต่าง ใช้บนจอความละเอียดสูงใน Linux/WSL)
"""
import os
import re
import json
import sys
import queue
import shutil
import threading
import traceback
import subprocess
from datetime import datetime
from concurrent.futures import ThreadPoolExecutor
import tkinter as tk
from tkinter import filedialog, messagebox, font as tkfont

try:
    import customtkinter as ctk
except ImportError:
    _r = tk.Tk()
    _r.withdraw()
    messagebox.showerror(
        "Missing package",
        "This program needs the customtkinter package.\n\n"
        "Install it with:\n    conda install -c conda-forge customtkinter",
    )
    sys.exit(1)

AUTHOR = "Developed by Dr. Worawat Dangsagul"
VERSION = "v1.2"

import dmsc_reads as reads_lib  # noqa: E402  (file discovery and joining; plain module)

FASTA_TYPES = [("FASTA files", "*.fa *.fasta *.fna"), ("All files", "*.*")]
FASTQ_EXTS = (".fastq.gz", ".fq.gz", ".fastq", ".fq")
CPU_COUNT = os.cpu_count() or 1

# ============================================================
# สี: (โหมดสว่าง, โหมดมืด) CustomTkinter สลับให้เองเมื่อเปลี่ยนโหมด
# ============================================================
C = {
    "bg":          ("#F5F7FA", "#0B1220"),
    "surface":     ("#FFFFFF", "#121B2C"),
    "border":      ("#E2E8F0", "#24324A"),
    "text":        ("#0F172A", "#E6EDF7"),
    "muted":       ("#475569", "#A3B0C4"),
    "faint":       ("#94A3B8", "#5B6B84"),
    "chip":        ("#EDF1F5", "#1A2639"),
    "input":       ("#F8FAFC", "#0E1626"),
    "accent_soft": ("#E3F2EF", "#143536"),
    "accent_text": ("#0F766E", "#5EEAD4"),
    "btn":         ("#0F766E", "#2DD4BF"),
    "btn_hover":   ("#115E59", "#5EEAD4"),
    "btn_text":    ("#FFFFFF", "#06261F"),
    "btn_off":     ("#CBD5E1", "#2A3850"),
    "danger":      ("#B91C1C", "#F87171"),
    "danger_line": ("#F5C2C2", "#6B3040"),
    "ok":          ("#059669", "#34D399"),
}

# กล่อง log ใช้พื้นเข้มเสมอทั้งสองโหมด สีตัวอักษรจึงคงที่
LOG_BG = ("#0F172A", "#070D18")
LOG_COLORS = {
    "time": "#8392A8", "info": "#E2E8F0", "muted": "#8392A8", "cmd": "#7DB7FF",
    "success": "#4ADE80", "warning": "#FBBF24", "error": "#F87171", "header": "#5EEAD4",
}

FONTS = {}


def _theme_from_env():
    t = os.environ.get("DMSC_THEME", "system").strip().lower()
    return {"darkly": "dark", "flatly": "light"}.get(t, t if t in ("light", "dark", "system") else "system")


def set_theme(mode):
    ctk.set_appearance_mode(mode)


def is_dark():
    return ctk.get_appearance_mode().lower() == "dark"


# ============================================================
# ฟอนต์ (ขนาดเป็นพิกเซล เท่ากันทุกระบบ)
# ============================================================
def _first_font(root, candidates, fallback_named):
    available = {f.lower(): f for f in tkfont.families(root)}
    for name in candidates:
        if name.lower() in available:
            return available[name.lower()]
    return tkfont.nametofont(fallback_named).actual("family")


def init_fonts(root):
    if sys.platform == "darwin":
        # ไม่มี Inter ก็ใช้ฟอนต์ระบบของ Apple (SF Pro) ซึ่งเป็นค่าเริ่มต้นของ Tk บน macOS
        ui_list = ["Inter"]
    else:
        ui_list = ["Inter", "Segoe UI", "Noto Sans", "Ubuntu", "Cantarell", "DejaVu Sans"]
    ui = _first_font(root, ui_list, "TkDefaultFont")
    mono = _first_font(root, ["JetBrains Mono", "Cascadia Mono", "SF Mono", "Menlo", "Consolas",
                              "DejaVu Sans Mono", "Liberation Mono", "Courier New"], "TkFixedFont")
    # ให้หน้าต่างเลือกไฟล์/ข้อความแจ้งเตือนของ Tk ใช้ฟอนต์เดียวกัน
    for named in ("TkDefaultFont", "TkTextFont", "TkMenuFont", "TkHeadingFont"):
        try:
            tkfont.nametofont(named).configure(family=ui)
        except tk.TclError:
            pass

    F = ctk.CTkFont
    FONTS.update(
        title=F(ui, 21, "bold"),
        h2=F(ui, 15, "bold"),
        section=F(ui, 14, "bold"),
        body=F(ui, 14),
        body_b=F(ui, 14, "bold"),
        small=F(ui, 13),
        small_b=F(ui, 13, "bold"),
        tiny=F(ui, 12),
        tiny_b=F(ui, 12, "bold"),
        mono=F(mono, 13),
        mono_small=F(mono, 12),
    )


# ============================================================
# ขนาดตัวอักษร (ใช้กับทุกหน้าต่าง และจำค่าไว้)
# ============================================================
SETTINGS_PATH = os.path.join(os.path.expanduser("~"), ".dmsc-tools", "settings.json")
TEXT_SIZES = [(1.0, "Normal"), (1.15, "Large"), (1.25, "Larger"), (1.5, "Largest")]
DEFAULT_TEXT_SCALE = 1.15
_SCALE = [DEFAULT_TEXT_SCALE]


def load_settings():
    try:
        with open(SETTINGS_PATH, encoding="utf-8") as fh:
            data = json.load(fh)
        return data if isinstance(data, dict) else {}
    except Exception:
        return {}


def save_settings(**values):
    try:
        data = load_settings()
        data.update(values)
        os.makedirs(os.path.dirname(SETTINGS_PATH), exist_ok=True)
        with open(SETTINGS_PATH, "w", encoding="utf-8") as fh:
            json.dump(data, fh, indent=1)
    except Exception:
        pass


def text_scale():
    """DMSC_SCALE (if set) wins; then the saved choice; then the default (115%)."""
    try:
        env = float(os.environ.get("DMSC_SCALE", "0"))
        if env > 0:
            return env
    except ValueError:
        pass
    saved = load_settings().get("text_scale")
    return saved if saved in [s for s, _ in TEXT_SIZES] else DEFAULT_TEXT_SCALE


def set_text_scale(scale, save=True):
    _SCALE[0] = scale
    ctk.set_widget_scaling(scale)
    ctk.set_window_scaling(scale)
    if save:
        save_settings(text_scale=scale)


def current_text_scale():
    return _SCALE[0]


def bind_text_size_keys(root, on_change=None):
    """Ctrl + / Ctrl − / Ctrl 0 (Cmd on Mac) step through the text sizes in this window."""
    levels = [s for s, _ in TEXT_SIZES]

    def step(direction):
        cur = current_text_scale()
        if direction == 0:
            new = DEFAULT_TEXT_SCALE
        else:
            i = min(range(len(levels)), key=lambda k: abs(levels[k] - cur))
            new = levels[max(0, min(len(levels) - 1, i + direction))]
        if new != cur:
            set_text_scale(new)
            if on_change:
                on_change(new)
        return "break"

    mods = ["Control"] + (["Command"] if sys.platform == "darwin" else [])
    for mod in mods:
        for key, d in (("plus", 1), ("equal", 1), ("KP_Add", 1), ("minus", -1), ("KP_Subtract", -1), ("0", 0)):
            try:
                root.bind_all(f"<{mod}-{key}>", lambda e, d=d: step(d))
            except tk.TclError:
                pass


def make_window(title, size=(1040, 800), minsize=(860, 640)):
    set_theme(_theme_from_env())
    scale = text_scale()
    set_text_scale(scale, save=False)
    root = ctk.CTk(fg_color=C["bg"])
    set_window_icon(root)
    root.title(title)
    sw, sh = root.winfo_screenwidth(), root.winfo_screenheight()
    fit = min((sh - 110) / minsize[1], (sw - 60) / minsize[0])
    if scale > fit and not os.environ.get("DMSC_SCALE"):
        # this screen is too small for the chosen size: use the largest size that fits (the choice is kept)
        scale = max([s_ for s_, _ in TEXT_SIZES if s_ <= fit] or [1.0])
        set_text_scale(scale, save=False)
    init_fonts(root)
    # keep the window on the screen (sizes here are before scaling)
    w = min(size[0], int((sw - 60) / scale))
    h = min(size[1], int((sh - 110) / scale))
    root.geometry(f"{w}x{h}")
    root.minsize(min(minsize[0], w), min(minsize[1], h))
    # CustomTkinter re-applies the window size shortly after a scale change: set ours again afterwards
    root.after(200, lambda: root.winfo_exists() and root.geometry(f"{w}x{h}"))
    bind_text_size_keys(root)
    return root


# ============================================================
# เปิดโฟลเดอร์ด้วย file manager ของระบบ
# ============================================================
def _is_wsl():
    if os.environ.get("WSL_DISTRO_NAME"):
        return True
    try:
        with open("/proc/version") as f:
            return "microsoft" in f.read().lower()
    except OSError:
        return False


def open_path(path):
    """รองรับ Windows, macOS, Linux และ WSL"""
    quiet = {"stdout": subprocess.DEVNULL, "stderr": subprocess.DEVNULL}
    try:
        if sys.platform.startswith("win"):
            os.startfile(path)  # type: ignore[attr-defined]
        elif sys.platform == "darwin":
            subprocess.Popen(["open", path], **quiet)
        elif _is_wsl():
            # WSL: แปลง /mnt/d/... เป็น D:\... แล้วเปิดด้วย Windows Explorer
            win_path = subprocess.run(["wslpath", "-w", os.path.abspath(path)],
                                      capture_output=True, text=True, check=True).stdout.strip()
            subprocess.Popen(["explorer.exe", win_path], **quiet)
        else:
            for opener in (["xdg-open"], ["gio", "open"]):
                if shutil.which(opener[0]):
                    subprocess.Popen(opener + [path], **quiet)
                    return
            raise FileNotFoundError("No file manager launcher found (xdg-open or gio).")
    except Exception as e:
        messagebox.showerror("Cannot open folder", f"{e}\n\nFolder:\n{path}")


# ============================================================
# ชิ้นส่วนหน้าจอ
# ============================================================
def label(parent, text="", font="body", color="text", **kw):
    kw.setdefault("anchor", "w")
    kw.setdefault("justify", "left")
    return ctk.CTkLabel(parent, text=text, font=FONTS[font], text_color=C[color], **kw)


def hline(parent):
    return ctk.CTkFrame(parent, height=1, corner_radius=0, fg_color=C["border"])


def button(parent, text, command=None, kind="primary", width=0, height=40, font="body_b"):
    """kind: primary | secondary | danger | ghost"""
    styles = {
        "primary":   dict(fg_color=C["btn"], hover_color=C["btn_hover"], text_color=C["btn_text"],
                          text_color_disabled=C["btn_off"], border_width=0),
        "secondary": dict(fg_color=C["surface"], hover_color=C["chip"], text_color=C["text"],
                          text_color_disabled=C["faint"], border_width=1, border_color=C["border"]),
        "danger":    dict(fg_color="transparent", hover_color=C["chip"], text_color=C["danger"],
                          text_color_disabled=C["faint"], border_width=1, border_color=C["danger_line"]),
        "ghost":     dict(fg_color="transparent", hover_color=C["chip"], text_color=C["muted"],
                          text_color_disabled=C["faint"], border_width=0),
    }[kind]
    return ctk.CTkButton(parent, text=text, command=command, width=width, height=height,
                         corner_radius=8, font=FONTS[font], **styles)


def badge(parent, text, size=40, font="tiny_b"):
    """ไอคอนสี่เหลี่ยมมุมโค้งที่มีตัวย่อ เช่น QC, ONT, PE"""
    return ctk.CTkLabel(parent, text=text, width=size, height=size, corner_radius=9,
                        fg_color=C["accent_soft"], text_color=C["accent_text"], font=FONTS[font])


def pill(parent, text):
    return ctk.CTkLabel(parent, text=text, height=24, width=50, corner_radius=12,
                        fg_color=C["accent_soft"], text_color=C["accent_text"], font=FONTS["tiny_b"])


def chip(parent, text):
    return ctk.CTkLabel(parent, text=f" {text} ", height=22, corner_radius=5,
                        fg_color=C["chip"], text_color=C["muted"], font=FONTS["mono_small"])


def card(parent):
    return ctk.CTkFrame(parent, fg_color=C["surface"], corner_radius=10,
                        border_width=1, border_color=C["border"])


def section(parent, title):
    """การ์ดพร้อมหัวข้อ คืนค่า (การ์ด, พื้นที่ใส่เนื้อหา)"""
    c = card(parent)
    label(c, title, font="section").pack(fill="x", padx=18, pady=(14, 10))
    body = ctk.CTkFrame(c, fg_color="transparent")
    body.pack(fill="both", expand=True, padx=18, pady=(0, 16))
    return c, body


# ============================================================
# Logo and window icon (PNG files in tools/assets; Tk reads PNG itself, no Pillow needed)
# ============================================================
ASSETS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "assets")
_images = []        # keep PhotoImage objects alive


def logo_label(parent, size):
    """The DMSc-BI logo at `size` points (scaled with the text size); None if the files are missing."""
    import warnings
    want = round(size * current_text_scale())
    try:
        files = {int(f[5:-4]): f for f in os.listdir(ASSETS) if f.startswith("logo-") and f.endswith(".png")}
    except OSError:
        return None
    if not files:
        return None
    px = min(files, key=lambda p: (abs(p - want), -p))
    try:
        img = tk.PhotoImage(master=parent, file=os.path.join(ASSETS, files[px]))
    except tk.TclError:
        return None
    _images.append(img)
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")      # a plain PhotoImage is fine here; CTkImage would need Pillow
        return ctk.CTkLabel(parent, text="", image=img, width=px, height=px, fg_color="transparent")


def set_window_icon(root):
    """Program icon in the title bar / taskbar / Dock, for this window and every window opened after it."""
    try:
        imgs = [tk.PhotoImage(master=root, file=os.path.join(ASSETS, f"icon-{p}.png")) for p in (256, 48)]
        root.iconphoto(True, *imgs)
        _images.extend(imgs)
    except (tk.TclError, OSError):
        pass


# ============================================================
# About: version, developer, bundled software
# ============================================================
APP_NAME = "DMSc Bioinformatics Tools"
APP_URL = "https://github.com/worawat300/dmsc_bi_tools"
DEVELOPER = "Dr. Worawat Dangsagul, Ph.D."
ORGANISATION = "National Institute of Health, Department of Medical Sciences, Thailand"
CONTACT = "worawat.d@dmsc.mail.go.th"
ABOUT_SOFTWARE = [("FastQC", "fastqc"), ("fastp", "fastp"), ("NanoStat", "nanostat"), ("NanoPlot", "nanoplot"),
                  ("Porechop", "porechop"), ("minimap2", "minimap2"), ("samtools", "samtools"), ("iVar", "ivar"),
                  ("Python", "python"), ("CustomTkinter", "customtkinter")]


def version_number():
    return VERSION.lstrip("v")


def software_versions():
    """Versions of the bundled programs, read from the conda environment (fast, no programs started)."""
    found = {}
    meta = os.path.join(sys.prefix, "conda-meta")
    try:
        for f in os.listdir(meta):
            if f.endswith(".json"):
                name, ver = f[:-5].rsplit("-", 2)[:2]
                found[name.lower()] = ver
    except (OSError, ValueError):
        pass
    found.setdefault("python", ".".join(map(str, sys.version_info[:3])))
    if "customtkinter" not in found:
        found["customtkinter"] = getattr(ctk, "__version__", "")
    return [(label_, found.get(pkg, "")) for label_, pkg in ABOUT_SOFTWARE]


def platform_text():
    if sys.platform == "darwin":
        import platform
        return f"macOS {platform.mac_ver()[0]} ({platform.machine()})".replace(" ()", "")
    if sys.platform.startswith("win"):
        return "Windows"
    return "Linux (WSL on Windows)" if _is_wsl() else "Linux"


def open_url(url):
    quiet = {"stdout": subprocess.DEVNULL, "stderr": subprocess.DEVNULL}
    try:
        if sys.platform == "darwin":
            subprocess.Popen(["open", url], **quiet)
        elif _is_wsl():
            subprocess.Popen(["cmd.exe", "/c", "start", "", url], **quiet)
        elif sys.platform.startswith("win"):
            os.startfile(url)  # type: ignore[attr-defined]
        elif shutil.which("xdg-open"):
            subprocess.Popen(["xdg-open", url], **quiet)
        else:
            import webbrowser
            webbrowser.open(url)
    except Exception as e:
        messagebox.showerror("Cannot open link", f"{e}\n\n{url}")


class AboutDialog(ctk.CTkToplevel):
    """Program name and version, developer, and the versions of the bundled programs."""

    _open = None

    def __new__(cls, master):
        if cls._open is not None:
            try:
                if cls._open.winfo_exists():
                    cls._open.lift()
                    cls._open.focus_force()
                    return cls._open
            except tk.TclError:
                pass
        return super().__new__(cls)

    def __init__(self, master):
        if getattr(self, "_built", False):
            return
        self._built = True
        super().__init__(master, fg_color=C["bg"])
        AboutDialog._open = self
        self.title(f"About {APP_NAME}")
        self.resizable(False, False)
        self.transient(master)

        top = ctk.CTkFrame(self, fg_color=C["surface"], corner_radius=0)
        top.pack(fill="x")
        inner = ctk.CTkFrame(top, fg_color="transparent")
        inner.pack(fill="x", padx=26, pady=(22, 18))
        (logo_label(inner, 64) or badge(inner, "BI", size=52, font="small_b")).pack(side="left", padx=(0, 16))
        text = ctk.CTkFrame(inner, fg_color="transparent")
        text.pack(side="left", fill="x", expand=True)
        label(text, APP_NAME, font="h2").pack(fill="x")
        row = ctk.CTkFrame(text, fg_color="transparent")
        row.pack(fill="x", pady=(6, 0))
        pill(row, f"Version {version_number()}").pack(side="left")
        label(row, "   DMSc-BI", font="small", color="muted").pack(side="left")
        hline(top).pack(fill="x", side="bottom")

        body = ctk.CTkFrame(self, fg_color="transparent")
        body.pack(fill="both", expand=True, padx=26, pady=(16, 6))
        label(body, "Point-and-click tools for viral and bacterial NGS data from Illumina and Oxford Nanopore: "
                    "quality control, read mapping and consensus sequences.",
              font="small", color="muted", wraplength=440).pack(fill="x")

        label(body, "DEVELOPER", font="tiny_b", color="muted").pack(fill="x", pady=(16, 2))
        label(body, DEVELOPER, font="body_b").pack(fill="x")
        label(body, ORGANISATION, font="small", color="muted", wraplength=440).pack(fill="x")
        label(body, CONTACT, font="small", color="muted").pack(fill="x")

        label(body, "INCLUDED SOFTWARE", font="tiny_b", color="muted").pack(fill="x", pady=(16, 4))
        grid = ctk.CTkFrame(body, fg_color=C["surface"], corner_radius=10, border_width=1, border_color=C["border"])
        grid.pack(fill="x")
        self.versions = software_versions()
        half = (len(self.versions) + 1) // 2
        for i, (name, ver) in enumerate(self.versions):
            r, c = i % half, (i // half) * 2
            label(grid, name, font="small").grid(row=r, column=c, sticky="w", padx=(14, 8), pady=3)
            label(grid, ver or "–", font="mono_small", color="muted").grid(row=r, column=c + 1, sticky="w", padx=(0, 18), pady=3)
        grid.grid_columnconfigure((1, 3), weight=1)
        label(body, f"Running on {platform_text()}", font="tiny", color="muted").pack(fill="x", pady=(8, 0))

        foot = ctk.CTkFrame(self, fg_color="transparent")
        foot.pack(fill="x", padx=26, pady=(12, 20))
        button(foot, "Close", self.destroy, kind="primary", height=36, width=90, font="small_b").pack(side="right")
        self.copy_btn = button(foot, "Copy version info", self.copy_info, kind="secondary", height=36, font="small_b")
        self.copy_btn.pack(side="right", padx=(0, 8))
        button(foot, "Website and user guide", lambda: open_url(APP_URL), kind="ghost", height=36,
               font="small_b").pack(side="left")
        self.bind("<Escape>", lambda e: self.destroy())
        self._grab_id = self.after(150, self._grab)

    def info_text(self):
        lines = [f"{APP_NAME} {version_number()}", f"Platform: {platform_text()}"]
        lines += [f"{n} {v}" for n, v in self.versions if v]
        return "\n".join(lines)

    def copy_info(self):
        self.clipboard_clear()
        self.clipboard_append(self.info_text())
        self.copy_btn.configure(text="Copied")
        self.after(1500, lambda: self.winfo_exists() and self.copy_btn.configure(text="Copy version info"))

    def _grab(self):
        try:
            self.grab_set()
            self.focus_force()
        except tk.TclError:
            pass

    def destroy(self):
        try:
            self.after_cancel(self._grab_id)
        except Exception:
            pass
        AboutDialog._open = None
        super().destroy()


class Header(ctk.CTkFrame):
    """แถบหัวหน้าต่าง: ไอคอนตัวย่อ, ขั้นตอน, ชื่อ, คำอธิบาย และปุ่ม About (เลขเวอร์ชันอยู่ในหน้า About)"""

    def __init__(self, parent, title, description="", step="", badge_text="", right=None, logo=False):
        super().__init__(parent, fg_color=C["surface"], corner_radius=0)
        inner = ctk.CTkFrame(self, fg_color="transparent")
        inner.pack(fill="x", padx=28, pady=(18, 16))
        inner.grid_columnconfigure(1, weight=1)
        mark = logo_label(inner, 60) if logo else None
        if mark is None and badge_text:
            mark = badge(inner, badge_text, size=44)
        if mark is not None:
            mark.grid(row=0, column=0, rowspan=3, sticky="w", padx=(0, 14))
        r = 0
        if step:
            label(inner, step.upper(), font="tiny_b", color="muted").grid(row=r, column=1, sticky="w")
            r += 1
        label(inner, title, font="title").grid(row=r, column=1, sticky="w")
        r += 1
        if description:
            label(inner, description, font="small", color="muted").grid(row=r, column=1, sticky="w", pady=(2, 0))
        side = ctk.CTkFrame(inner, fg_color="transparent")
        side.grid(row=0, column=2, rowspan=3, sticky="e")
        if right:
            right(side)
        button(side, "About", lambda: AboutDialog(self.winfo_toplevel()), kind="secondary",
               height=36, width=84, font="small_b").pack(side="right")
        self.winfo_toplevel().bind("<F1>", lambda e: AboutDialog(self.winfo_toplevel()), add="+")
        hline(self).pack(fill="x", side="bottom")


class PathField(ctk.CTkFrame):
    """ป้ายชื่อ / ช่อง path + ปุ่ม Browse / ข้อความบอกสถานะใต้ช่อง

    describe: ฟังก์ชันรับ path คืนข้อความใต้ช่อง (เช่น จำนวนไฟล์ที่พบ)
    """

    def __init__(self, parent, text, kind="dir", filetypes=None, hint="", describe=None):
        super().__init__(parent, fg_color="transparent")
        self.kind = kind
        self.filetypes = filetypes or [("All files", "*.*")]
        self.default_hint = hint
        self.describe = describe
        self.var = tk.StringVar()

        label(self, text, font="small_b").pack(fill="x")
        row = ctk.CTkFrame(self, fg_color="transparent")
        row.pack(fill="x", pady=(6, 4))
        self.entry = ctk.CTkEntry(row, textvariable=self.var, height=40, corner_radius=8,
                                  font=FONTS["mono"], fg_color=C["input"], border_color=C["border"],
                                  border_width=1, text_color=C["text"])
        self.entry.pack(side="left", fill="x", expand=True)
        button(row, "Browse", self.browse, kind="secondary", width=92).pack(side="left", padx=(8, 0))
        self.hint = label(self, hint, font="tiny", color="muted")
        self.hint.pack(fill="x")
        self.var.trace_add("write", lambda *_: self.refresh_hint())

    def browse(self):
        current = self.get()
        start = current if os.path.isdir(current) else (os.path.dirname(current) or None)
        if self.kind == "file":
            path = filedialog.askopenfilename(filetypes=self.filetypes, initialdir=start)
        else:
            path = filedialog.askdirectory(initialdir=start)
        if path:
            self.var.set(path)

    def refresh_hint(self):
        text, color = self.default_hint, "muted"
        path = self.get()
        if path and self.describe:
            try:
                text, ok = self.describe(path)
                color = "ok" if ok else "danger"
            except Exception:
                pass
        self.hint.configure(text=text, text_color=C[color])

    def get(self):
        return self.var.get().strip()


def checkbox(parent, text, var):
    return ctk.CTkCheckBox(parent, text=text, variable=var, onvalue=True, offvalue=False, font=FONTS["small"],
                           text_color=C["text"], fg_color=C["btn"], hover_color=C["btn_hover"],
                           border_color=C["faint"], checkmark_color=C["btn_text"], corner_radius=4,
                           border_width=2, checkbox_width=20, checkbox_height=20)


class ReadsOptions(ctk.CTkFrame):
    """'Files per sample' under a FASTQ folder box: layout, sub-folders, joined files, and the sample list."""
    LAYOUTS = [("One file per sample", "file"), ("One folder per sample", "folder"), ("Join by file name", "name")]

    def __init__(self, parent, path_field, paired=False):
        super().__init__(parent, fg_color=C["input"], corner_radius=8, border_width=1, border_color=C["border"])
        self.path_field, self.paired, self.selection = path_field, paired, {}
        self.layout = tk.StringVar(value="file")
        self.sub, self.keep, self.uncl = tk.BooleanVar(value=False), tk.BooleanVar(value=True), tk.BooleanVar(value=False)

        top = ctk.CTkFrame(self, fg_color="transparent")
        top.pack(fill="x", padx=12, pady=(10, 2))
        label(top, "Files per sample", font="small_b").pack(side="left", padx=(0, 10))
        self._by_label = {lbl: key for lbl, key in self.LAYOUTS}
        self._by_key = {key: lbl for lbl, key in self.LAYOUTS}
        self.menu = ctk.CTkOptionMenu(top, values=[lbl for lbl, _ in self.LAYOUTS], width=220, height=32,
                                      corner_radius=8, font=FONTS["small"], dropdown_font=FONTS["small"],
                                      fg_color=C["surface"], button_color=C["chip"], button_hover_color=C["border"],
                                      text_color=C["text"], dropdown_fg_color=C["surface"],
                                      dropdown_text_color=C["text"], dropdown_hover_color=C["chip"],
                                      command=lambda lbl: self.layout.set(self._by_label[lbl]))
        self.menu.set(self._by_key["file"])
        self.menu.pack(side="left")
        self.help = label(self, "", font="tiny", color="muted")
        self.help.pack(fill="x", padx=12, pady=(2, 2))
        row = ctk.CTkFrame(self, fg_color="transparent")
        row.pack(fill="x", padx=12, pady=(4, 4))
        checkbox(row, "Look inside sub-folders too", self.sub).pack(side="left", padx=(0, 16))
        self.keep_cb = checkbox(row, "Keep joined files", self.keep)
        self.uncl_cb = checkbox(row, "Include 'unclassified'", self.uncl)
        foot = ctk.CTkFrame(self, fg_color="transparent")
        foot.pack(fill="x", padx=12, pady=(2, 10))
        button(foot, "Show samples…", self.show_samples, kind="secondary", height=30, font="small_b").pack(side="left")
        label(foot, "untick, rename or load a sample sheet", font="tiny", color="muted").pack(side="left", padx=(10, 0))
        self.row = row
        for v in (self.layout, self.sub, self.uncl):
            v.trace_add("write", self.changed)
        path_field.describe = self.describe
        path_field.var.trace_add("write", lambda *_: self.selection.clear())
        self.changed()

    def is_paired(self):
        return self.paired() if callable(self.paired) else bool(self.paired)

    def scan(self):
        return reads_lib.discover(self.path_field.get(), self.layout.get(), self.sub.get(), self.is_paired(),
                                  self.uncl.get())

    def describe(self, path):
        if not os.path.isdir(path):
            return "Folder not found", False
        samples, unused = self.scan()
        if self.selection:
            samples = reads_lib.apply_selection(samples, self.selection)
        return reads_lib.summary(samples, unused, self.is_paired())

    HELP = {"file": "Each FASTQ file, or R1/R2 pair, is one sample.",
            "folder": "Each sub-folder is one sample, e.g. MinKNOW fastq_pass/barcode01/; its files are joined.",
            "name": "Files that differ only in lane (L001–L004) are joined into one sample."}

    def changed(self, *_):
        layout = self.layout.get()
        if self.menu.get() != self._by_key[layout]:
            self.menu.set(self._by_key[layout])
        self.help.configure(text=self.HELP[layout])
        self.keep_cb.pack_forget()
        self.uncl_cb.pack_forget()
        if layout != "file" or self.sub.get():
            self.keep_cb.pack(side="left", padx=(0, 16))
        if layout == "folder":
            self.uncl_cb.pack(side="left", padx=(0, 16))
        self.selection = {}
        self.path_field.refresh_hint()

    def get(self):
        return {"layout": self.layout.get(), "subfolders": self.sub.get(), "keep_joined": self.keep.get(),
                "include_unclassified": self.uncl.get(), "selection": dict(self.selection)}

    def show_samples(self):
        if not os.path.isdir(self.path_field.get()):
            messagebox.showinfo("Samples", "Choose an existing FASTQ folder first.", parent=self.winfo_toplevel())
            return
        SamplesDialog(self.winfo_toplevel(), self)


class SamplesDialog(ctk.CTkToplevel):
    """Every sample found: untick to leave out, type a new name, or load a sample sheet."""

    def __init__(self, master, opts):
        super().__init__(master, fg_color=C["bg"])
        self.opts = opts
        self.title("Samples")
        self.geometry("820x560")
        self.transient(master)
        samples, unused = opts.scan()
        folder = opts.path_field.get()

        head = ctk.CTkFrame(self, fg_color="transparent")
        head.pack(fill="x", padx=20, pady=(16, 8))
        text = f"{len(samples)} samples in {folder}"
        if unused:
            text += f"  ·  {len(unused)} files not used with this layout"
        label(head, text, font="small_b").pack(side="left")
        tools = ctk.CTkFrame(self, fg_color="transparent")
        tools.pack(fill="x", padx=20, pady=(0, 8))
        button(tools, "Load sample sheet (CSV)…", self.load_sheet, kind="secondary", height=32,
               font="small_b").pack(side="left")
        button(tools, "Tick all", lambda: self._tick(True), kind="ghost", height=32, font="small").pack(side="left", padx=(8, 0))
        button(tools, "Untick all", lambda: self._tick(False), kind="ghost", height=32, font="small").pack(side="left")
        self.sheet_note = label(tools, "Sample sheet: two columns, e.g.  barcode01,Flu_H3_01", font="tiny", color="muted")
        self.sheet_note.pack(side="left", padx=(12, 0))

        table = ctk.CTkScrollableFrame(self, fg_color=C["surface"], corner_radius=10, border_width=1,
                                       border_color=C["border"])
        table.pack(fill="both", expand=True, padx=20)
        cols = [("Use", 50), ("Sample name", 200), ("Found in", 170), ("Files", 60), ("Size", 80), ("Note", 200)]
        for c, (name, w) in enumerate(cols):
            table.grid_columnconfigure(c, minsize=w, weight=1 if name in ("Sample name", "Note") else 0)
            label(table, name, font="tiny_b", color="muted").grid(row=0, column=c, sticky="w", padx=6, pady=(6, 4))
        self.rows = []
        sel = opts.selection
        for r, s_ in enumerate(samples, start=1):
            orig = s_["name"]
            use = tk.BooleanVar(value=not (orig in sel and sel[orig] is None))
            name = tk.StringVar(value=sel.get(orig) or orig)
            ctk.CTkCheckBox(table, text="", variable=use, width=24, fg_color=C["btn"], hover_color=C["btn_hover"],
                            border_color=C["faint"], checkmark_color=C["btn_text"], corner_radius=4,
                            border_width=2, checkbox_width=20, checkbox_height=20).grid(row=r, column=0, padx=6, pady=3)
            ctk.CTkEntry(table, textvariable=name, height=30, font=FONTS["small"], fg_color=C["input"],
                         border_color=C["border"], text_color=C["text"]).grid(row=r, column=1, sticky="ew", padx=6, pady=3)
            label(table, s_["source"], font="mono_small", color="muted").grid(row=r, column=2, sticky="w", padx=6)
            label(table, str(s_["files"]), font="mono_small").grid(row=r, column=3, sticky="e", padx=6)
            label(table, reads_lib.human_size(s_["size"]), font="mono_small").grid(row=r, column=4, sticky="e", padx=6)
            label(table, s_["note"], font="tiny", color="danger" if s_["note"] else "muted").grid(
                row=r, column=5, sticky="w", padx=6)
            self.rows.append((orig, use, name))

        foot = ctk.CTkFrame(self, fg_color="transparent")
        foot.pack(fill="x", padx=20, pady=14)
        button(foot, "Use these samples", self.ok, kind="primary", width=170).pack(side="right")
        button(foot, "Cancel", self.destroy, kind="ghost", width=90).pack(side="right", padx=(0, 8))
        self._grab_id = self.after(150, self._grab)

    def destroy(self):
        try:
            self.after_cancel(self._grab_id)
        except Exception:
            pass
        super().destroy()

    def _grab(self):
        try:
            self.grab_set()
            self.focus_force()
        except tk.TclError:
            pass

    def _tick(self, on):
        for _, use, _ in self.rows:
            use.set(on)

    def load_sheet(self):
        path = filedialog.askopenfilename(parent=self, filetypes=[("Sample sheet", "*.csv *.tsv *.txt"), ("All files", "*.*")])
        if not path:
            return
        try:
            mapping = reads_lib.read_sample_sheet(path)
        except Exception as e:
            messagebox.showerror("Sample sheet", f"Cannot read the file:\n{e}", parent=self)
            return
        hits = 0
        for orig, _, name in self.rows:
            if orig in mapping:
                name.set(mapping[orig])
                hits += 1
        self.sheet_note.configure(text=f"{hits} of {len(self.rows)} samples renamed from {os.path.basename(path)}",
                                  text_color=C["ok"] if hits else C["danger"])

    def ok(self):
        sel = {}
        for orig, use, name in self.rows:
            new = name.get().strip()
            if not use.get():
                sel[orig] = None
            elif new and new != orig:
                sel[orig] = new
        self.opts.selection = sel
        self.opts.path_field.refresh_hint()
        self.destroy()


class NumberField(ctk.CTkFrame):
    """ป้ายชื่อ ............ [ − ค่า + ]"""

    def __init__(self, parent, text, from_, to, step, value, fmt=None):
        super().__init__(parent, fg_color="transparent")
        self.from_, self.to, self.step, self.fmt = from_, to, step, fmt
        self.var = tk.StringVar(value=self._fmt(value))
        self.lbl = label(self, text, font="small")
        self.lbl.pack(side="left", fill="x", expand=True)
        box = ctk.CTkFrame(self, fg_color=C["input"], corner_radius=8, border_width=1,
                           border_color=C["border"])
        box.pack(side="right")
        mk = dict(width=30, height=32, corner_radius=6, fg_color="transparent", hover_color=C["chip"],
                  text_color=C["muted"], text_color_disabled=C["faint"], font=FONTS["body_b"])
        self.minus = ctk.CTkButton(box, text="−", command=lambda: self._bump(-1), **mk)
        self.minus.pack(side="left", padx=(2, 0), pady=2)
        self.entry = ctk.CTkEntry(box, textvariable=self.var, width=62, height=32, border_width=0,
                                  fg_color=C["input"], text_color=C["text"], justify="center",
                                  font=FONTS["mono"])
        self.entry.pack(side="left")
        self.plus = ctk.CTkButton(box, text="+", command=lambda: self._bump(1), **mk)
        self.plus.pack(side="left", padx=(0, 2), pady=2)

    def _fmt(self, v):
        return self.fmt % v if self.fmt else str(int(v))

    def _bump(self, direction):
        try:
            v = float(self.var.get())
        except ValueError:
            v = self.from_
        v = min(max(v + direction * self.step, self.from_), self.to)
        self.var.set(self._fmt(round(v, 6)))

    def get(self):
        return self.var.get().strip()

    def set_enabled(self, on):
        state = "normal" if on else "disabled"
        for w in (self.minus, self.entry, self.plus):
            w.configure(state=state)
        self.lbl.configure(text_color=C["text"] if on else C["faint"])


class Segmented(ctk.CTkFrame):
    """ปุ่มเลือกแบบแถบติดกัน: ปุ่มที่เลือกเป็นพื้นขาวตัวหนา ที่เหลือโปร่งใส

    options: [(ข้อความบนปุ่ม, ค่า), ...]  var: tk.StringVar เก็บค่าที่เลือก
    """

    def __init__(self, parent, var, options):
        super().__init__(parent, fg_color=C["chip"], corner_radius=9)
        self.var = var
        self.buttons = {}
        for i, (text, value) in enumerate(options):
            b = ctk.CTkButton(self, text=text, height=34, width=0, corner_radius=7,
                              command=lambda v=value: self.var.set(v))
            b.pack(side="left", padx=(4 if i == 0 else 2, 4 if i == len(options) - 1 else 2), pady=4)
            self.buttons[value] = b
        var.trace_add("write", lambda *_: self._paint())
        self._paint()

    def _paint(self):
        for value, b in self.buttons.items():
            if value == self.var.get():
                b.configure(fg_color=C["surface"], hover_color=C["surface"], text_color=C["text"],
                            font=FONTS["small_b"])
            else:
                b.configure(fg_color="transparent", hover_color=C["border"], text_color=C["muted"],
                            font=FONTS["small"])


class LogConsole(ctk.CTkFrame):
    """การ์ด log: หัวข้อ + ปุ่ม Clear + กล่องข้อความพื้นเข้มแยกสีตามระดับข้อความ"""
    INDENT = " " * len("00:00:00  ")

    def __init__(self, parent):
        super().__init__(parent, fg_color=C["surface"], corner_radius=10, border_width=1,
                         border_color=C["border"])
        head = ctk.CTkFrame(self, fg_color="transparent")
        head.pack(fill="x", padx=(16, 8), pady=(6, 4))
        label(head, "Log", font="small_b").pack(side="left")
        button(head, "Clear", self.clear, kind="ghost", height=28, font="tiny").pack(side="right")
        self.text = ctk.CTkTextbox(self, fg_color=LOG_BG, text_color=LOG_COLORS["info"],
                                   font=FONTS["mono"], corner_radius=8, border_width=0, wrap="word")
        self.text.pack(fill="both", expand=True, padx=2, pady=(0, 2))
        for tag, color in LOG_COLORS.items():
            self.text.tag_config(tag, foreground=color)
        self.text.configure(state="disabled")

    def write(self, msg, level="info"):
        t = self.text
        t.configure(state="normal")
        if level in ("muted", "cmd"):
            t.insert("end", self.INDENT + msg + "\n", level)
        else:
            if level == "header" and t.get("1.0", "end").strip():
                t.insert("end", "\n")
            t.insert("end", datetime.now().strftime("%H:%M:%S  "), "time")
            t.insert("end", msg + "\n", level)
        t.configure(state="disabled")
        t.see("end")

    def clear(self):
        self.text.configure(state="normal")
        self.text.delete("1.0", "end")
        self.text.configure(state="disabled")


# ============================================================
# Background task (งานหนักรันใน thread แยก ส่งข้อความกลับผ่าน queue)
# ============================================================
class BackgroundTask:
    def __init__(self, app):
        self.app = app
        self.q = queue.Queue()
        self.cancelled = False
        self.current_proc = None
        self.procs = set()          # every external program running now (several samples at once)
        self.ok, self.failed = [], []
        self.fatal_msg = None

    # ---- เรียกจาก worker thread ได้อย่างปลอดภัย ----
    def log(self, msg, level="info"):
        self.q.put(("log", (msg, level)))

    def step(self, i, n, text):
        self.q.put(("step", (i, n, text)))

    def item_done(self, name, returncode):
        ok = returncode == 0
        (self.ok if ok else self.failed).append(name)
        if ok:
            self.log(f"{name}: completed", "success")
        else:
            self.log(f"{name}: failed (exit code {returncode})", "error")

    def fatal(self, msg):
        self.fatal_msg = msg
        self.log(msg, "error")

    # ---- เรียกจาก UI thread ----
    def start(self, job, params):
        threading.Thread(target=self._run, args=(job, params), daemon=True).start()
        self.app.root.after(80, self._poll)

    def cancel(self):
        self.cancelled = True
        for proc in list(self.procs) + [self.current_proc]:
            if proc is not None and proc.poll() is None:
                try:
                    proc.terminate()
                except Exception:
                    pass

    def _run(self, job, params):
        try:
            job(self, params)
        except Exception as e:
            self.fatal_msg = str(e)
            self.log(f"Unexpected error: {e}", "error")
            self.log(traceback.format_exc().rstrip(), "muted")
        finally:
            self.q.put(("done", None))

    def _poll(self):
        done = False
        try:
            while True:
                kind, data = self.q.get_nowait()
                if kind == "log":
                    self.app.console.write(*data)
                elif kind == "step":
                    self.app.set_progress(*data)
                elif kind == "done":
                    done = True
        except queue.Empty:
            pass
        if done:
            self.app.on_task_finished(self)
        else:
            self.app.root.after(80, self._poll)


def stream_process(task, proc, log_fh=None, echo=True, stream=None):
    """อ่านข้อความของโปรเซสทีละบรรทัด (ค่าเริ่มต้นคือ stderr) เขียนลงไฟล์ log และแสดงในหน้าจอ"""
    task.current_proc = proc
    procs = getattr(task, "procs", None)
    if procs is not None:
        procs.add(proc)
    for line in (stream or proc.stderr):
        if log_fh:
            log_fh.write(line)
        if echo and line.strip():
            task.log(line.rstrip(), "muted")
    rc = proc.wait()
    task.current_proc = None
    if procs is not None:
        procs.discard(proc)
    if log_fh:
        log_fh.flush()
    return rc


def run_command(task, cmd, stdout=None, stdin=None, log_fh=None, echo=True, merge_output=False):
    """รันคำสั่งภายนอก
    merge_output=True: รวม stdout กับ stderr แล้วแสดงทั้งหมดใน log (สำหรับโปรแกรมที่พิมพ์ผลออก stdout)
    """
    cmd = [str(c) for c in cmd]
    task.log("$ " + " ".join(cmd), "cmd")
    if merge_output:
        out, err = subprocess.PIPE, subprocess.STDOUT
    else:
        out = stdout if stdout is not None else subprocess.DEVNULL
        err = subprocess.PIPE
    try:
        proc = subprocess.Popen(cmd, stdin=stdin, stdout=out, stderr=err, text=True, errors="replace")
    except FileNotFoundError:
        task.log(f"Command not found: '{cmd[0]}'. Check that it is installed and on PATH.", "error")
        return 127
    return stream_process(task, proc, log_fh, echo,
                          stream=proc.stdout if merge_output else proc.stderr)


def default_workers():
    """Samples at once: up to 4, never more than the CPU threads."""
    return max(1, min(4, CPU_COUNT))


def threads_each(p):
    """CPU threads for one sample when p["workers"] samples run at the same time."""
    return max(1, int(p["threads"]) // max(1, int(p.get("workers", 1))))


def for_each(task, items, work, workers=1, label=""):
    """Run work(item) for every (name, item), up to `workers` samples at the same time.
    Shows progress; work() reports its own result. Returns the results in order (None if stopped)."""
    n, lock, started = len(items), threading.Lock(), [0]

    def one(entry):
        name, item = entry
        if task.cancelled:
            return None
        with lock:
            started[0] += 1
            i = started[0]
        task.step(i, n, f"{label}{name}")
        return work(item)

    if workers <= 1 or n <= 1:
        return [one(e) for e in items]
    with ThreadPoolExecutor(max_workers=workers) as ex:
        return list(ex.map(one, items))


def list_fastq(folder):
    return sorted(f for f in os.listdir(folder) if f.lower().endswith(FASTQ_EXTS))


def strip_fastq_ext(name):
    return re.sub(r"\.(fastq|fq)(\.gz)?$", "", name, flags=re.IGNORECASE)


def prepare_reads(task, p, folder, paired, allow_singles=False):
    """Find each sample's FASTQ files with the chosen layout and join a sample's files when it has several.
    Returns (items, singles, cleanup):
      items   [(name, path)] or, when paired, [(name, (r1, r2))]
      singles files that are not part of a complete sample (only filled when allow_singles)
      cleanup joined files to delete after the run (when "Keep joined files" is off)"""
    layout, sub = p.get("layout", "file"), p.get("subfolders", False)
    samples, unused = reads_lib.discover(folder, layout, sub, paired, p.get("include_unclassified", False))
    samples = reads_lib.apply_selection(samples, p.get("selection"))
    names = {"file": "one file per sample", "folder": "one folder per sample", "name": "join by file name"}
    if layout != "file" or sub or p.get("selection"):
        task.log(f"Files per sample: {names.get(layout, layout)}{' · sub-folders included' if sub else ''}"
                 f" · {len(samples)} samples")

    items, singles = [], []
    for s_ in samples:
        if paired and (not s_["reads"].get("R1") or not s_["reads"].get("R2")):
            if allow_singles:
                singles += [f for v in s_["reads"].values() for f in v]
            else:
                task.log(f"{s_['name']}: R1 or R2 missing, skipped", "warning")
            continue
        items.append(s_)
    for f in unused:
        if allow_singles:
            singles.append(f)
        else:
            task.log(f"Not used: {os.path.relpath(f, folder)} (cannot tell which sample or read it is)", "warning")

    merged = os.path.join(p["out_dir"], "merged_fastq")
    joined, lock = [], threading.Lock()
    keys = ("R1", "R2") if paired else ("",)

    def payload(s_):
        try:
            return _payload(s_)
        except Exception as e:
            task.log(f"{s_['name']}: could not join its files ({e})", "error")
            task.item_done(s_["name"], 1)
            return None

    def _payload(s_):
        parts = []
        for key in keys:
            files = s_["reads"][key]
            if len(files) == 1:
                parts.append(files[0])
                continue
            os.makedirs(merged, exist_ok=True)
            dest = os.path.join(merged, f"{s_['name']}{'_' + key if key else ''}.fastq.gz")
            reads_lib.join_files(files, dest)
            task.log(f"{s_['name']}{' ' + key if key else ''} ← {len(files)} files joined "
                     f"({reads_lib.human_size(os.path.getsize(dest))})", "success")
            with lock:
                joined.append(dest)
            parts.append(dest)
        return tuple(parts) if paired else parts[0]

    need = [s_ for s_ in items if any(len(v) > 1 for v in s_["reads"].values())]
    done = {}
    if need:
        task.log(f"Joining the files of {len(need)} sample(s) into {merged}")
        results = for_each(task, [(s_["name"], s_) for s_ in need], payload, p.get("workers", 1), "Joining files: ")
        done = {s_["name"]: r for s_, r in zip(need, results) if r is not None}
    out = [(s_["name"], done[s_["name"]] if s_["name"] in done else payload(s_))
           for s_ in items if s_ not in need or s_["name"] in done]
    single_items = [(reads_lib.safe_name(reads_lib.strip_ext(os.path.basename(f))), f) for f in singles]
    return out, single_items, ([] if p.get("keep_joined", True) else joined)


def remove_joined(task, paths):
    removed = 0
    for f in paths:
        try:
            os.remove(f)
            removed += 1
        except OSError:
            pass
    if removed:
        task.log(f"Removed {removed} joined file(s) (Keep joined files is off)")


def describe_files(lister, kind):
    """สร้างฟังก์ชันสำหรับ PathField: บอกจำนวนไฟล์ที่พบในโฟลเดอร์"""
    def _describe(path):
        if not os.path.isdir(path):
            return "Folder not found", False
        n = len(lister(path))
        return (f"{n} {kind} file{'s' if n != 1 else ''} found", n > 0)
    return _describe


def describe_reference(path):
    if not os.path.isfile(path):
        return "File not found", False
    return f"{os.path.getsize(path) / 1024:,.0f} KB", True


# ============================================================
# หน้าต่างเครื่องมือ (โครงร่วม)
# ============================================================
class ToolApp:
    TITLE = "DMSc Tool"
    DESCRIPTION = ""
    STEP = ""
    BADGE = ""
    SIZE = (1040, 800)

    def __init__(self, root):
        self.root = root
        self.task = None
        self.output_field = None
        root.title(self.TITLE)
        root.protocol("WM_DELETE_WINDOW", self.on_close)

        Header(root, self.TITLE, self.DESCRIPTION, self.STEP, self.BADGE).pack(fill="x")

        # แถบสถานะด้านล่าง (pack ก่อนเนื้อหา เพื่อไม่ให้ถูกบังเมื่อหน้าต่างเล็ก)
        status = ctk.CTkFrame(root, fg_color=C["surface"], corner_radius=0)
        status.pack(fill="x", side="bottom")
        hline(status).pack(fill="x")
        srow = ctk.CTkFrame(status, fg_color="transparent")
        srow.pack(fill="x", padx=28, pady=6)
        self.status_lbl = label(srow, "Ready", font="tiny", color="muted")
        self.status_lbl.pack(side="left")
        label(srow, AUTHOR, font="tiny", color="muted").pack(side="right")

        body = ctk.CTkFrame(root, fg_color="transparent")
        body.pack(fill="both", expand=True, padx=28, pady=(18, 14))

        form = ctk.CTkFrame(body, fg_color="transparent")
        form.pack(fill="x")
        self.build_form(form)

        # แถบปุ่มควบคุม + ความคืบหน้า
        bar = ctk.CTkFrame(body, fg_color="transparent")
        bar.pack(fill="x", pady=(16, 14))
        self.run_btn = button(bar, "Run", self.start, kind="primary", width=110, height=42)
        self.run_btn.pack(side="left")
        self.stop_btn = button(bar, "Stop", self.stop, kind="danger", width=80, height=42)
        self.stop_btn.pack(side="left", padx=(8, 0))
        self.stop_btn.configure(state="disabled")
        button(bar, "Open output folder", self.open_output, kind="ghost", height=42,
               font="body").pack(side="left", padx=(4, 0))

        prog = ctk.CTkFrame(bar, fg_color="transparent")
        prog.pack(side="left", fill="x", expand=True, padx=(18, 0))
        top = ctk.CTkFrame(prog, fg_color="transparent")
        top.pack(fill="x")
        self.prog_title = label(top, "Ready to run", font="small_b")
        self.prog_title.pack(side="left")
        self.prog_count = label(top, "", font="small", color="muted")
        self.prog_count.pack(side="right")
        self.progress = ctk.CTkProgressBar(prog, height=6, corner_radius=3, fg_color=C["chip"],
                                           progress_color=C["btn"])
        self.progress.pack(fill="x", pady=(6, 0))
        self.progress.set(0)

        self.console = LogConsole(body)
        self.console.pack(fill="both", expand=True)

    # ---- ให้ subclass เขียนทับ ----
    def build_form(self, parent):
        raise NotImplementedError

    def get_params(self):
        """อ่านค่าจากฟอร์ม (UI thread) คืนค่า dict หรือ raise ValueError"""
        raise NotImplementedError

    def job(self, task, params):
        """งานหลัก รันใน background thread ห้ามแตะ widget โดยตรง ให้ใช้ task.log()"""
        raise NotImplementedError

    # ---- การควบคุม ----
    def set_status(self, text):
        self.status_lbl.configure(text=text)

    def start(self):
        if self.task:
            return
        try:
            params = self.get_params()
        except ValueError as e:
            messagebox.showwarning("Check inputs", str(e), parent=self.root)
            return
        self.run_btn.configure(state="disabled")
        self.stop_btn.configure(state="normal")
        self.progress.set(0)
        self.prog_title.configure(text="Starting")
        self.prog_count.configure(text="")
        self.console.write(f"{self.TITLE}: started", "header")
        self.set_status("Running")
        self.task = BackgroundTask(self)
        self.task.start(self.job, params)

    def stop(self):
        if self.task:
            self.console.write("Stopping after the current command ends", "warning")
            self.set_status("Stopping")
            self.stop_btn.configure(state="disabled")
            self.task.cancel()

    def set_progress(self, i, n, text):
        n = max(n, 1)
        self.progress.set((i - 1) / n)
        self.prog_title.configure(text=text)
        self.prog_count.configure(text=f"{i} of {n}")
        self.set_status(f"Running · {text}")
        self.console.write(f"{text}  ({i}/{n})", "header")

    def on_task_finished(self, task):
        self.task = None
        self.run_btn.configure(state="normal")
        self.stop_btn.configure(state="disabled")

        if task.cancelled:
            summary = f"Stopped: {len(task.ok)} completed before stopping"
            self.prog_title.configure(text="Stopped")
            self.console.write(summary, "warning")
            self.set_status(summary)
            return

        if task.fatal_msg and not task.ok and not task.failed:
            self.prog_title.configure(text="Error")
            self.set_status("Error")
            messagebox.showerror("Error", task.fatal_msg, parent=self.root)
            return

        self.progress.set(1)
        summary = f"Finished: {len(task.ok)} completed, {len(task.failed)} failed"
        self.prog_title.configure(text="Finished")
        if task.failed:
            self.console.write("Failed: " + ", ".join(task.failed), "error")
        self.console.write(summary, "error" if task.failed else "success")
        self.set_status(summary)
        self.root.bell()
        (messagebox.showwarning if task.failed else messagebox.showinfo)("Done", summary, parent=self.root)

    def open_output(self):
        path = self.output_field.get() if self.output_field else ""
        if path and os.path.isdir(path):
            open_path(path)
        else:
            messagebox.showinfo("Output folder", "Choose an existing output folder first.", parent=self.root)

    def on_close(self):
        if self.task:
            if not messagebox.askyesno("Job running", "A job is still running. Stop it and close?",
                                       parent=self.root):
                return
            self.task.cancel()
        self.root.destroy()


def two_columns(parent):
    """ตั้งคอลัมน์ฟอร์ม: ซ้ายกว้างกว่าขวา"""
    parent.grid_columnconfigure(0, weight=3, uniform="form")
    parent.grid_columnconfigure(1, weight=2, uniform="form")


def threads_field(parent):
    f = NumberField(parent, "Threads", 1, CPU_COUNT, 1, CPU_COUNT)
    f.pack(fill="x")
    label(parent, f"{CPU_COUNT} CPU threads available on this computer", font="tiny",
          color="muted").pack(fill="x", pady=(4, 0))
    return f


def workers_field(parent):
    f = NumberField(parent, "Samples at once", 1, max(1, CPU_COUNT), 1, default_workers())
    f.pack(fill="x", pady=(8, 0))
    label(parent, "Threads are shared between the samples that run together", font="tiny",
          color="muted").pack(fill="x", pady=(4, 0))
    return f


def read_workers(field):
    try:
        w = int(field.get())
        if w < 1:
            raise ValueError
    except ValueError:
        raise ValueError("Samples at once must be a whole number of 1 or more.")
    return w


def read_threads(field):
    try:
        threads = int(field.get())
        if threads < 1:
            raise ValueError
    except ValueError:
        raise ValueError("Threads must be a whole number of 1 or more.")
    return threads


class MappingApp(ToolApp):
    """ฟอร์มที่ใช้ร่วมกันสำหรับโปรแกรม mapping ทั้ง 3 ตัว"""
    STEP = "Step 2 · Read mapping"
    OUTPUT_LABEL = "Output folder"
    OUTPUT_HINT = "One SAM file per sample is saved here"
    PAIRED = False
    SIZE = (1100, 860)

    def build_form(self, parent):
        two_columns(parent)
        c1, b1 = section(parent, "Input and output")
        c1.grid(row=0, column=0, sticky="nsew", padx=(0, 8))
        self.ref = PathField(b1, "Reference FASTA", "file", FASTA_TYPES, describe=describe_reference)
        self.ref.pack(fill="x", pady=(0, 8))
        self.fastq = PathField(b1, "FASTQ folder", "dir")
        self.fastq.pack(fill="x", pady=(0, 6))
        self.reads = ReadsOptions(b1, self.fastq, paired=self.PAIRED)
        self.reads.pack(fill="x")

        c2, b2 = section(parent, "Output and settings")
        c2.grid(row=0, column=1, sticky="nsew", padx=(8, 0))
        self.out = PathField(b2, self.OUTPUT_LABEL, "dir", hint=self.OUTPUT_HINT)
        self.out.pack(fill="x", pady=(0, 8))
        self.output_field = self.out
        self.threads = threads_field(b2)
        self.workers = workers_field(b2)

    def get_params(self):
        ref, fq, out = self.ref.get(), self.fastq.get(), self.out.get()
        if not ref:
            raise ValueError("Choose a reference FASTA file.")
        if not os.path.isfile(ref):
            raise ValueError(f"Reference file not found:\n{ref}")
        if not fq or not os.path.isdir(fq):
            raise ValueError("Choose an existing FASTQ folder.")
        if not out:
            raise ValueError("Choose an output folder.")
        return {"ref": ref, "fastq_dir": fq, "out_dir": out, "threads": read_threads(self.threads),
                "workers": read_workers(self.workers), **self.reads.get()}


def launch(app_cls):
    root = make_window(app_cls.TITLE, app_cls.SIZE, getattr(app_cls, "MIN_SIZE", (860, 700)))
    app_cls(root)
    root.mainloop()
