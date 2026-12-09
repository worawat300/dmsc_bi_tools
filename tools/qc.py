#!/usr/bin/env python3
import os
import tkinter as tk
from datetime import datetime
from dmsc_common import (ToolApp, PathField, Segmented, section, two_columns, threads_field,
                         read_threads, workers_field, read_workers, label, launch, run_command,
                         ReadsOptions, prepare_reads, remove_joined, for_each, threads_each, ctk)

# คำอธิบายสิ่งที่จะรัน แสดงใต้ตัวเลือกให้ผู้ใช้เห็นก่อนกด Run
ACTIONS = {
    ("qc", "illumina"): "Runs FastQC on each FASTQ file and saves one HTML report per file.",
    ("qc", "nanopore"): "Runs NanoStat and NanoPlot on each FASTQ file, with one folder per sample.",
    ("trim", "illumina"): "Trims adapters and low-quality bases with fastp. R1/R2 files are trimmed together as pairs. Saves trimmed_<file> plus a fastp report.",
    ("trim", "nanopore"): "Removes adapters with Porechop. Saves trimmed_<file>.",
}
STEP_LABEL = {"qc": "Checking", "trim": "Trimming"}


class QCApp(ToolApp):
    TITLE = "NGS QC & Trimming"
    DESCRIPTION = "Check read quality or trim reads before mapping"
    STEP = "Step 1 · Quality control"
    BADGE = "QC"
    SIZE = (1100, 880)

    def build_form(self, parent):
        two_columns(parent)
        self.mode = tk.StringVar(value="qc")
        self.platform = tk.StringVar(value="nanopore")

        c1, b1 = section(parent, "Input and output")
        c1.grid(row=0, column=0, sticky="nsew", padx=(0, 8))
        self.inp = PathField(b1, "FASTQ folder", "dir")
        self.inp.pack(fill="x", pady=(0, 6))
        self.reads = ReadsOptions(b1, self.inp, paired=lambda: self.platform.get() == "illumina")
        self.reads.pack(fill="x", pady=(0, 10))
        self.out = PathField(b1, "Output folder", "dir",
                             hint="Results go into a new dated subfolder here")
        self.out.pack(fill="x")
        self.output_field = self.out

        c2, b2 = section(parent, "What to run")
        c2.grid(row=0, column=1, sticky="nsew", padx=(8, 0))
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
        self.workers = workers_field(b2)

        self.mode.trace_add("write", self._update_action)
        self.platform.trace_add("write", self._update_action)
        self.platform.trace_add("write", self.reads.changed)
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
                "workers": read_workers(self.workers), "mode": self.mode.get(), "platform": self.platform.get(),
                **self.reads.get()}

    # ---------------------------------------------------------
    def job(self, task, p):
        mode, platform = p["mode"], p["platform"]
        stamp = datetime.now().strftime("%Y_%m_%d_%H%M")
        result = os.path.join(p["out_dir"], f"{mode}_{stamp}")
        os.makedirs(result, exist_ok=True)
        log_path = os.path.join(result, "process_log.txt")

        # one item per sample; Illumina R1/R2 pairs stay together (fastp trims them as pairs)
        paired = platform == "illumina"
        samples, singles, cleanup = prepare_reads(task, p, p["input_dir"], paired, allow_singles=True)
        items = [(name, ("pair",) + tuple(rp)) if paired else (name, ("single", rp)) for name, rp in samples]
        items += [(name, ("single", f)) for name, f in singles]
        if not items:
            return task.fatal("No FASTQ files (.fastq, .fq, .gz) found with the chosen 'Files per sample' layout.")
        files = [f for _, it in items for f in it[1:]]
        if paired and mode == "trim" and samples:
            task.log(f"{len(samples)} R1/R2 pairs are trimmed together")

        task.log(f"Task:     {'Quality check' if mode == 'qc' else 'Trim reads'} ({platform.capitalize()})")
        task.log(f"Input:    {p['input_dir']}")
        task.log(f"Output:   {result}")
        task.log(f"Files:    {len(files)}   Threads: {p['threads']}   At once: {p.get('workers', 1)}")

        with open(log_path, "a") as log:
            log.write(f"=== {mode.upper()} pipeline for {platform.capitalize()} ===\n"
                      f"Input: {p['input_dir']}\nOutput: {result}\n")

            def work(entry):
                base, item = entry
                log.write(f"\n==== {base} ====\n")
                rc = self.process(task, p, item, base, result, log)
                log.write(f"{base}: {'done' if rc == 0 else f'failed (exit code {rc})'}\n")
                task.item_done(base, rc)

            for_each(task, [(base, (base, item)) for base, item in items], work,
                     p.get("workers", 1), f"{STEP_LABEL[mode]} ")
        remove_joined(task, cleanup)

        task.log(f"Results saved in {result}")
        task.log(f"Log saved to {log_path}")

    @staticmethod
    def process(task, p, item, base, result, log):
        mode, platform, t = p["mode"], p["platform"], str(threads_each(p))
        out_name = lambda f: os.path.join(result, "trimmed_" + os.path.basename(f))  # noqa: E731

        if item[0] == "pair":
            _, r1, r2 = item
            if mode == "qc":   # FastQC report for each read file
                rc1 = run_command(task, ["fastqc", "--outdir", result, "--threads", t, r1], log_fh=log, merge_output=True)
                rc2 = run_command(task, ["fastqc", "--outdir", result, "--threads", t, r2], log_fh=log, merge_output=True)
                return rc1 or rc2
            return run_command(task, ["fastp", "-i", r1, "-I", r2, "-o", out_name(r1), "-O", out_name(r2),
                                      "-w", min(int(t), 16),
                                      "-h", os.path.join(result, f"{base}_fastp.html"),
                                      "-j", os.path.join(result, f"{base}_fastp.json")],
                               log_fh=log, merge_output=True)

        src = item[1]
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

        if platform == "illumina":
            return run_command(task, ["fastp", "-i", src, "-o", out_name(src), "-w", min(int(t), 16),
                                      "-h", os.path.join(result, f"{base}_fastp.html"),
                                      "-j", os.path.join(result, f"{base}_fastp.json")],
                               log_fh=log, merge_output=True)
        return run_command(task, ["porechop", "-i", src, "-o", out_name(src), "-t", t],
                           log_fh=log, merge_output=True)


if __name__ == "__main__":
    launch(QCApp)
