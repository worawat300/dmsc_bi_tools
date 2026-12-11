#!/usr/bin/env python3
import os
import sys
import shutil
import subprocess
import tkinter as tk
from tkinter import messagebox

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
SCRIPT_DIR = os.path.join(BASE_DIR, "tools")
sys.path.insert(0, SCRIPT_DIR)

from dmsc_common import (ctk, C, AUTHOR, make_window, set_theme, is_dark,  # noqa: E402
                         Header, label, hline, button, badge, chip, card, TEXT_SIZES, DEFAULT_TEXT_SCALE,
                         current_text_scale, set_text_scale, bind_text_size_keys)

# คอลัมน์ตามลำดับงาน: (เลขขั้น, ชื่อขั้น, [เครื่องมือ])
# เครื่องมือ: (ตัวย่อ, ชื่อ, คำอธิบาย, โปรแกรมที่ใช้, ไฟล์สคริปต์)
PIPELINE = [
    (1, "Quality control", [
        ("QC", "NGS QC & Trimming",
         "Check read quality or trim adapters and low-quality bases before mapping.",
         ["FastQC", "NanoStat", "NanoPlot", "fastp", "Porechop"], "qc.py"),
    ]),
    (2, "Read mapping", [
        ("ONT", "Nanopore", "Long reads · minimap2 map-ont", [], "map_nanopore_gui.py"),
        ("SE", "Illumina single-end", "Short reads · minimap2 -ax sr", [], "map_illumina_single.py"),
        ("PE", "Illumina paired-end", "Auto-pairs R1/R2 · minimap2 -ax sr", [], "map_illumina_pair.py"),
    ]),
    (3, "Consensus", [
        ("BAM", "Alignment & Consensus",
         "Convert SAM to sorted BAM, build consensus FASTA, or both in one run.",
         ["samtools", "iVar"], "Align_gui.py"),
    ]),
]
REQUIRED_PROGRAMS = ["fastqc", "NanoStat", "NanoPlot", "fastp", "porechop",
                     "minimap2", "samtools", "ivar"]


class MainLauncher:
    def __init__(self, root):
        self.root = root
        root.title("DMSc Bioinformatics Tools")

        Header(root, "DMSc Bioinformatics Tools",
               "Quality control, read mapping and consensus building for Illumina and Nanopore data",
               badge_text="BI", logo=True, right=self._header_controls).pack(fill="x")

        # แถบสถานะด้านล่าง
        status = ctk.CTkFrame(root, fg_color=C["surface"], corner_radius=0)
        status.pack(fill="x", side="bottom")
        hline(status).pack(fill="x")
        srow = ctk.CTkFrame(status, fg_color="transparent")
        srow.pack(fill="x", padx=28, pady=6)
        self.status_lbl = label(srow, "Choose a tool to open", font="tiny", color="muted")
        self.status_lbl.pack(side="left")
        label(srow, AUTHOR, font="tiny", color="muted").pack(side="right")

        body = ctk.CTkFrame(root, fg_color="transparent")
        body.pack(fill="both", expand=True, padx=28, pady=(20, 14))

        # สถานะโปรแกรมที่ต้องใช้
        env = ctk.CTkFrame(body, fg_color="transparent")
        env.pack(fill="x", side="bottom", pady=(16, 0))
        hline(env).pack(fill="x", pady=(0, 12))
        row = ctk.CTkFrame(env, fg_color="transparent")
        row.pack(fill="x")
        label(row, "Environment", font="small_b", color="muted").pack(side="left", padx=(0, 10))
        missing = 0
        for prog in REQUIRED_PROGRAMS:
            found = shutil.which(prog) is not None
            missing += not found
            item = ctk.CTkFrame(row, fg_color="transparent", corner_radius=12, border_width=1,
                                border_color=C["border"])
            item.pack(side="left", padx=(0, 6))
            label(item, "●", font="tiny", color="ok" if found else "danger").pack(side="left", padx=(8, 4))
            label(item, prog, font="mono_small").pack(side="left", padx=(0, 9), pady=2)
        if missing:
            self.status_lbl.configure(
                text=f"{missing} required program{'s are' if missing > 1 else ' is'} missing (marked red)",
                text_color=C["danger"])

        # สามคอลัมน์ตามขั้นตอน
        cols = ctk.CTkFrame(body, fg_color="transparent")
        cols.pack(fill="both", expand=True)
        for i, w in enumerate((4, 5, 4)):
            cols.grid_columnconfigure(i, weight=w, uniform="col")
        cols.grid_rowconfigure(0, weight=1)

        for col, (num, name, tools) in enumerate(PIPELINE):
            colf = ctk.CTkFrame(cols, fg_color="transparent")
            colf.grid(row=0, column=col, sticky="nsew",
                      padx=(0 if col == 0 else 9, 0 if col == len(PIPELINE) - 1 else 9))
            head = ctk.CTkFrame(colf, fg_color="transparent")
            head.pack(fill="x", pady=(0, 10))
            ctk.CTkLabel(head, text=str(num), width=22, height=22, corner_radius=11,
                         fg_color=C["btn"], text_color=C["btn_text"],
                         font=ctk.CTkFont(size=11, weight="bold")).pack(side="left", padx=(0, 8))
            label(head, name.upper(), font="tiny_b", color="muted").pack(side="left")
            for tool in tools:
                if len(tools) == 1:
                    self._big_card(colf, *tool)
                else:
                    self._row_card(colf, *tool)

    # ---------------------------------------------------------
    def _header_controls(self, parent):
        self._theme_switch(parent)
        self._text_size_button(parent)

    def _theme_switch(self, parent):
        self.dark = tk.BooleanVar(value=is_dark())
        ctk.CTkSwitch(parent, text="Dark", variable=self.dark, command=self._toggle_theme,
                      progress_color=C["btn"], button_color=C["surface"], button_hover_color=C["chip"],
                      fg_color=C["btn_off"], text_color=C["muted"],
                      font=ctk.CTkFont(size=13)).pack(side="left", padx=(0, 14))

    def _size_text(self, scale):
        return f"Aa  {round(scale * 100)}%"

    def _text_size_button(self, parent):
        self.size_btn = button(parent, self._size_text(current_text_scale()), self._open_size_menu,
                               kind="secondary", height=36, font="small_b")
        self.size_btn.pack(side="left", padx=(0, 14))
        self.size_var = tk.DoubleVar(value=current_text_scale())
        self.size_menu = tk.Menu(self.root, tearoff=0)
        for scale, name in TEXT_SIZES:
            extra = "  (default)" if scale == DEFAULT_TEXT_SCALE else ""
            self.size_menu.add_radiobutton(label=f"{name}   {round(scale * 100)}%{extra}", variable=self.size_var,
                                           value=scale, command=lambda s=scale: self._set_size(s))
        self.size_menu.add_separator()
        self.size_menu.add_command(label="Used by every window · Ctrl + / Ctrl −", state="disabled")
        bind_text_size_keys(self.root, on_change=self._size_changed)

    def _open_size_menu(self):
        b = self.size_btn
        try:
            self.size_menu.tk_popup(b.winfo_rootx(), b.winfo_rooty() + b.winfo_height())
        finally:
            self.size_menu.grab_release()

    def _set_size(self, scale):
        set_text_scale(scale)
        self._size_changed(scale)

    def _size_changed(self, scale):
        self.size_var.set(scale)
        self.size_btn.configure(text=self._size_text(scale))
        self.status_lbl.configure(text=f"Text size {round(scale * 100)}% · tools opened from now on use it too",
                                  text_color=C["muted"])

    def _toggle_theme(self):
        set_theme("dark" if self.dark.get() else "light")

    def _big_card(self, parent, short, title, desc, progs, script):
        c = card(parent)
        c.pack(fill="both", expand=True)
        inner = ctk.CTkFrame(c, fg_color="transparent")
        inner.pack(fill="both", expand=True, padx=20, pady=20)
        button(inner, "Open  →", lambda: self.run_script(script, title), kind="primary",
               width=110).pack(anchor="w", side="bottom")
        badge(inner, short, size=40).pack(anchor="w")
        label(inner, title, font="h2").pack(fill="x", pady=(12, 4))
        label(inner, desc, font="small", color="muted", wraplength=250).pack(fill="x")
        for i in range(0, len(progs), 3):
            line = ctk.CTkFrame(inner, fg_color="transparent")
            line.pack(fill="x", pady=(8, 0))
            for p in progs[i:i + 3]:
                chip(line, p).pack(side="left", padx=(0, 6))

    def _row_card(self, parent, short, title, desc, _progs, script):
        c = card(parent)
        c.pack(fill="both", expand=True, pady=(0, 10))
        inner = ctk.CTkFrame(c, fg_color="transparent")
        inner.pack(fill="both", expand=True, padx=16, pady=14)
        badge(inner, short, size=40).pack(side="left", padx=(0, 14))
        button(inner, "Open", lambda: self.run_script(script, title), kind="secondary",
               width=70, height=36).pack(side="right")
        text = ctk.CTkFrame(inner, fg_color="transparent")
        text.pack(side="left", fill="x", expand=True)
        label(text, title, font="section").pack(fill="x")
        label(text, desc, font="tiny", color="muted").pack(fill="x", pady=(2, 0))

    def run_script(self, script_name, title):
        script_path = os.path.join(SCRIPT_DIR, script_name)
        if not os.path.exists(script_path):
            messagebox.showerror("Script not found", f"Cannot find:\n{script_path}", parent=self.root)
            return
        try:
            # ส่งโหมดสว่าง/มืดที่เลือกไปให้โปรแกรมย่อย
            env = dict(os.environ, DMSC_THEME="dark" if is_dark() else "light")
            subprocess.Popen([sys.executable, script_path], env=env)
            self.status_lbl.configure(text=f"Opened {title}", text_color=C["muted"])
        except Exception as e:
            messagebox.showerror("Cannot open tool", str(e), parent=self.root)


if __name__ == "__main__":
    root = make_window("DMSc Bioinformatics Tools", size=(1060, 720), minsize=(920, 620))
    MainLauncher(root)
    root.mainloop()
