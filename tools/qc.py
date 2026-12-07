#!/usr/bin/env python3
import os
import tkinter as tk
from datetime import datetime
from dmsc_common import (ToolApp, PathField, Segmented, section, two_columns, threads_field,
                         read_threads, label, launch, run_command, list_fastq, strip_fastq_ext,
                         describe_files, ctk)

# คำอธิบายสิ่งที่จะรัน แสดงใต้ตัวเลือกให้ผู้ใช้เห็นก่อนกด Run
ACTIONS = {
    ("qc", "illumina"): "Runs FastQC on each FASTQ file and saves one HTML report per file.",
    ("qc", "nanopore"): "Runs NanoStat and NanoPlot on each FASTQ file, with one folder per sample.",
    ("trim", "illumina"): "Trims adapters and low-quality bases with fastp. Saves trimmed_<file> plus a fastp report.",
    ("trim", "nanopore"): "Removes adapters with Porechop. Saves trimmed_<file>.",
}
STEP_LABEL = {"qc": "Checking", "trim": "Trimming"}


class QCApp(ToolApp):
    TITLE = "NGS QC & Trimming"
    DESCRIPTION = "Check read quality or trim reads before mapping"
    STEP = "Step 1 · Quality control"
    BADGE = "QC"
    SIZE = (1040, 820)

    def build_form(self, parent):
        two_columns(parent)

        c1, b1 = section(parent, "Input and output")
        c1.grid(row=0, column=0, sticky="nsew", padx=(0, 8))
        self.inp = PathField(b1, "FASTQ folder", "dir", describe=describe_files(list_fastq, "FASTQ"))
        self.inp.pack(fill="x", pady=(0, 8))
        self.out = PathField(b1, "Output folder", "dir",
                             hint="Results go into a new dated subfolder here")
        self.out.pack(fill="x")
        self.output_field = self.out

        c2, b2 = section(parent, "What to run")
        c2.grid(row=0, column=1, sticky="nsew", padx=(8, 0))
        self.mode = tk.StringVar(value="qc")
        self.platform = tk.StringVar(value="nanopore")
        grid = ctk.CTkFrame(b2, fg_color="transparent")
        grid.pack(fill="x")
        for r, (name, var, opts) in enumerate([
            ("Task", self.mode, [("Quality check", "qc"), ("Trim reads", "trim")]),
            ("Platform", self.platform, [("Illumina", "illumina"), ("Nanopore", "nanopore")]),
        ]):
            label(grid, name, font="small").grid(row=r, column=0, sticky="w", padx=(0, 12), pady=4)
            Segmented(grid, var, opts).grid(row=r, column=1, sticky="w", pady=4)

        self.action_lbl = label(b2, "", font="small", color="muted", wraplength=330)
        self.action_lbl.pack(fill="x", pady=(10, 14))
        self.threads = threads_field(b2)

        self.mode.trace_add("write", self._update_action)
        self.platform.trace_add("write", self._update_action)
        self._update_action()

    def _update_action(self, *_):
        self.action_lbl.configure(text=ACTIONS[(self.mode.get(), self.platform.get())])

    def get_params(self):
        inp, out = self.inp.get(), self.out.get()
        if not inp or not os.path.isdir(inp):
            raise ValueError("Choose an existing FASTQ folder.")
        if not out:
            raise ValueError("Choose an output folder.")
        return {"input_dir": inp, "out_dir": out, "threads": read_threads(self.threads),
                "mode": self.mode.get(), "platform": self.platform.get()}

    # ---------------------------------------------------------
    def job(self, task, p):
        files = list_fastq(p["input_dir"])
        if not files:
            return task.fatal("No FASTQ files (.fastq, .fq, .gz) found in the selected folder.")

        mode, platform = p["mode"], p["platform"]
        stamp = datetime.now().strftime("%Y_%m_%d_%H%M")
        result = os.path.join(p["out_dir"], f"{mode}_{stamp}")
        os.makedirs(result, exist_ok=True)
        log_path = os.path.join(result, "process_log.txt")

        task.log(f"Task:     {'Quality check' if mode == 'qc' else 'Trim reads'} ({platform.capitalize()})")
        task.log(f"Input:    {p['input_dir']}")
        task.log(f"Output:   {result}")
        task.log(f"Files:    {len(files)}   Threads: {p['threads']}")

        with open(log_path, "a") as log:
            log.write(f"=== {mode.upper()} pipeline for {platform.capitalize()} ===\n"
                      f"Input: {p['input_dir']}\nOutput: {result}\n")
            for i, name in enumerate(files, 1):
                if task.cancelled:
                    break
                base = strip_fastq_ext(name)
                task.step(i, len(files), f"{STEP_LABEL[mode]} {base}")
                log.write(f"\n==== {name} ====\n")
                rc = self.process(task, p, os.path.join(p["input_dir"], name), name, base, result, log)
                log.write(f"{name}: {'done' if rc == 0 else f'failed (exit code {rc})'}\n")
                task.item_done(base, rc)

        task.log(f"Results saved in {result}")
        task.log(f"Log saved to {log_path}")

    @staticmethod
    def process(task, p, src, name, base, result, log):
        mode, platform, t = p["mode"], p["platform"], str(p["threads"])

        if mode == "qc" and platform == "illumina":
            return run_command(task, ["fastqc", "--outdir", result, "--threads", t, src], log_fh=log, merge_output=True)

        if mode == "qc":  # nanopore
            sample = os.path.join(result, base)
            nanostat, nanoplot = os.path.join(sample, "nanostat"), os.path.join(sample, "nanoplot")
            os.makedirs(nanostat, exist_ok=True)
            os.makedirs(nanoplot, exist_ok=True)
            rc1 = run_command(task, ["NanoStat", "--fastq", src, "-t", t, "-o", nanostat,
                                     "-n", f"{base}_NanoStats.txt"], log_fh=log, merge_output=True)
            rc2 = run_command(task, ["NanoPlot", "--fastq", src, "-t", t, "-o", nanoplot],
                              log_fh=log, merge_output=True)
            return rc1 or rc2

        out_path = os.path.join(result, f"trimmed_{name}")
        if platform == "illumina":
            return run_command(task, ["fastp", "-i", src, "-o", out_path, "-w", min(p["threads"], 16),
                                      "-h", os.path.join(result, f"{base}_fastp.html"),
                                      "-j", os.path.join(result, f"{base}_fastp.json")],
                               log_fh=log, merge_output=True)
        return run_command(task, ["porechop", "-i", src, "-o", out_path, "-t", t],
                           log_fh=log, merge_output=True)


if __name__ == "__main__":
    launch(QCApp)
