#!/usr/bin/env python3
import os
import subprocess
import tkinter as tk
from dmsc_common import (ToolApp, PathField, NumberField, Segmented, section, two_columns,
                         threads_field, workers_field, read_workers, label, launch, run_command,
                         stream_process, for_each, threads_each, ctk)

# โหมดการทำงาน: (ชื่อบนปุ่ม, ไฟล์ input ที่ต้องการ, คำอธิบาย)
MODES = {
    "both": ("Alignment + consensus", ".sam",
             "Converts SAM files to sorted, indexed BAM files, then builds a consensus FASTA for each sample."),
    "align": ("Alignment only", ".sam",
              "Converts SAM files to sorted, indexed BAM files. No consensus is built."),
    "consensus": ("Consensus only", ".bam",
                  "Builds a consensus FASTA from existing BAM files. Unsorted BAM files are sorted first."),
}


def bam_base(name):
    """sample_sorted.bam -> sample, sample.bam -> sample"""
    stem = name[:-4]
    return stem[:-len("_sorted")] if stem.endswith("_sorted") else stem


class AlignApp(ToolApp):
    TITLE = "Alignment & Consensus"
    DESCRIPTION = "Convert SAM to sorted BAM and build consensus FASTA with samtools and iVar"
    STEP = "Step 3 · Consensus"
    BADGE = "BAM"
    SIZE = (1060, 880)

    def build_form(self, parent):
        # --- เลือกโหมด ---
        top = ctk.CTkFrame(parent, fg_color="transparent")
        top.pack(fill="x")
        label(top, "Mode", font="small_b", color="muted").pack(side="left", padx=(0, 12))
        self.mode = tk.StringVar(value="both")
        Segmented(top, self.mode, [(m[0], key) for key, m in MODES.items()]).pack(side="left")
        self.mode_desc = label(parent, "", font="small", color="muted")
        self.mode_desc.pack(fill="x", pady=(8, 14))

        cols = ctk.CTkFrame(parent, fg_color="transparent")
        cols.pack(fill="x")
        two_columns(cols)

        # --- input / output ---
        c1, b1 = section(cols, "Input and output")
        c1.grid(row=0, column=0, sticky="nsew", padx=(0, 8))
        self.inp = PathField(b1, "Input folder", "dir", describe=self._describe_input)
        self.inp.pack(fill="x", pady=(0, 8))
        self.out = PathField(b1, "Output folder", "dir", hint="Sorted BAM and FASTA files are saved here")
        self.out.pack(fill="x")
        self.output_field = self.out

        # --- settings ---
        c2, b2 = section(cols, "Settings")
        c2.grid(row=0, column=1, sticky="nsew", padx=(8, 0))
        self.threads = threads_field(b2)
        self.workers = workers_field(b2)
        label(b2, "Consensus (iVar)", font="tiny_b", color="muted").pack(fill="x", pady=(14, 4))
        self.q = NumberField(b2, "Minimum quality score", 0, 60, 1, 20)
        self.t = NumberField(b2, "Frequency threshold", 0.0, 1.0, 0.05, 0.0, fmt="%.2f")
        self.m = NumberField(b2, "Minimum depth", 0, 100000, 1, 10)
        for f in (self.q, self.t, self.m):
            f.pack(fill="x", pady=3)
        self.cons_note = label(b2, "Not used in alignment-only mode", font="tiny", color="muted")

        self.mode.trace_add("write", self._on_mode_change)
        self._on_mode_change()

    def _describe_input(self, path):
        if not os.path.isdir(path):
            return "Folder not found", False
        ext = MODES[self.mode.get()][1]
        n = sum(1 for f in os.listdir(path) if f.endswith(ext))
        return f"{n} {ext} file{'s' if n != 1 else ''} found", n > 0

    def _on_mode_change(self, *_):
        mode = self.mode.get()
        _, ext, desc = MODES[mode]
        self.mode_desc.configure(text=desc)
        self.inp.default_hint = f"Folder containing {ext} files"
        self.inp.refresh_hint()
        for f in (self.q, self.t, self.m):
            f.set_enabled(mode != "align")
        if mode == "align":
            self.cons_note.pack(fill="x", pady=(6, 0))
        else:
            self.cons_note.pack_forget()

    def get_params(self):
        inp, out = self.inp.get(), self.out.get()
        if not inp or not os.path.isdir(inp):
            raise ValueError("Choose an existing input folder.")
        if not out:
            raise ValueError("Choose an output folder.")
        try:
            threads = int(self.threads.get())
            q, m, t = int(self.q.get()), int(self.m.get()), float(self.t.get())
        except ValueError:
            raise ValueError("Threads, quality and depth must be whole numbers; threshold must be a number.")
        if threads < 1:
            raise ValueError("Threads must be 1 or more.")
        if q < 0 or m < 0 or not 0.0 <= t <= 1.0:
            raise ValueError("Quality and depth must be 0 or more; threshold must be between 0 and 1.")
        return {"mode": self.mode.get(), "in_dir": inp, "out_dir": out,
                "threads": threads, "workers": read_workers(self.workers), "q": q, "t": t, "m": m}

    # =========================================================
    def job(self, task, p):
        mode, out = p["mode"], p["out_dir"]
        os.makedirs(out, exist_ok=True)
        ext = MODES[mode][1]
        inputs = sorted(f for f in os.listdir(p["in_dir"]) if f.endswith(ext))
        if not inputs:
            return task.fatal(f"No {ext} files found in the selected input folder.")

        task.log(f"Mode:    {MODES[mode][0]}")
        task.log(f"Input:   {p['in_dir']}  ({len(inputs)} {ext} files)")
        task.log(f"Output:  {out}")
        task.log(f"Threads: {p['threads']}   At once: {p.get('workers', 1)}")

        if mode in ("both", "align"):
            prefix = "Step 1 of 2: " if mode == "both" else ""
            done_bams = self.align_all(task, p, inputs, prefix, count_success=(mode == "align"))
            if task.cancelled or mode == "align":
                return
            # consensus ใช้เฉพาะ BAM ที่สร้างสำเร็จในรอบนี้
            self.consensus_all(task, p, done_bams, "Step 2 of 2: ", sort_if_needed=False)
        else:
            bams = [os.path.join(p["in_dir"], f) for f in inputs]
            self.consensus_all(task, p, bams, "", sort_if_needed=True)

    # ---------- Alignment: SAM -> sorted, indexed BAM ----------
    def align_all(self, task, p, sams, prefix, count_success):
        out, t = p["out_dir"], str(threads_each(p))

        def work(sam):
            base = sam[:-4]
            bam = os.path.join(out, f"{base}.bam")
            sorted_bam = os.path.join(out, f"{base}_sorted.bam")
            with open(os.path.join(out, f"{base}_process.log"), "a") as lf:
                rc = run_command(task, ["samtools", "view", "-@", t, "-bS",
                                        os.path.join(p["in_dir"], sam), "-o", bam], log_fh=lf)
                if rc == 0:
                    rc = run_command(task, ["samtools", "sort", "-@", t, "-o", sorted_bam, bam], log_fh=lf)
                if rc == 0:
                    rc = run_command(task, ["samtools", "index", "-@", t, sorted_bam], log_fh=lf)
            if os.path.exists(bam):
                os.remove(bam)
            if rc == 0:
                if count_success:
                    task.item_done(base, rc)
                else:
                    task.log(f"{base}: BAM ready", "success")
                return sorted_bam
            task.item_done(f"{base} (BAM)", rc)
            return None

        done = for_each(task, [(s[:-4], s) for s in sams], work, p.get("workers", 1), f"{prefix}BAM for ")
        return [b for b in done if b]

    # ---------- Consensus: BAM -> FASTA ----------
    def consensus_all(self, task, p, bams, prefix, sort_if_needed):
        out = p["out_dir"]

        def work(bam):
            base = bam_base(os.path.basename(bam))
            log_path = os.path.join(out, f"{base}_process.log")
            if sort_if_needed:
                bam = self.ensure_sorted(task, bam, base, p, log_path)
                if bam is None:
                    task.item_done(base, 1)
                    return
            out_prefix = os.path.join(out, base)
            rc = self.consensus(task, bam, out_prefix, p, log_path)
            if rc == 0 and os.path.exists(out_prefix + ".fa"):
                os.replace(out_prefix + ".fa", out_prefix + ".fasta")
            task.item_done(base, rc)

        for_each(task, [(bam_base(os.path.basename(b)), b) for b in bams], work,
                 p.get("workers", 1), f"{prefix}consensus for ")

    @staticmethod
    def ensure_sorted(task, bam, base, p, log_path):
        """คืน path ของ BAM ที่เรียงตามตำแหน่งแล้ว ถ้ายังไม่เรียงจะ sort ลงโฟลเดอร์ output ก่อน"""
        try:
            hdr = subprocess.run(["samtools", "view", "-H", bam], capture_output=True,
                                 text=True, errors="replace")
        except FileNotFoundError:
            task.log("Command not found: 'samtools'. Check that it is installed and on PATH.", "error")
            return None
        if hdr.returncode != 0:
            task.log(f"Cannot read BAM header: {hdr.stderr.strip()}", "error")
            return None
        if any(l.startswith("@HD") and "SO:coordinate" in l for l in hdr.stdout.splitlines()):
            return bam
        sorted_bam = os.path.join(p["out_dir"], f"{base}_sorted.bam")
        if os.path.abspath(sorted_bam) == os.path.abspath(bam):
            sorted_bam = os.path.join(p["out_dir"], f"{base}_resorted.bam")
        task.log(f"{os.path.basename(bam)} is not sorted by position; sorting first", "warning")
        with open(log_path, "a") as lf:
            rc = run_command(task, ["samtools", "sort", "-@", threads_each(p), "-o", sorted_bam, bam], log_fh=lf)
        return sorted_bam if rc == 0 else None

    @staticmethod
    def consensus(task, bam, prefix, p, log_path):
        mpileup = ["samtools", "mpileup", "-A", "-d", "0", "-Q", "0", bam]
        ivar = ["ivar", "consensus", "-p", prefix, "-q", str(p["q"]), "-t", str(p["t"]), "-m", str(p["m"])]
        task.log("$ " + " ".join(mpileup) + " | " + " ".join(ivar), "cmd")
        with open(log_path, "a") as lf:
            try:
                pile = subprocess.Popen(mpileup, stdout=subprocess.PIPE, stderr=lf)
            except FileNotFoundError:
                task.log("Command not found: 'samtools'. Check that it is installed and on PATH.", "error")
                return 127
            try:
                iv = subprocess.Popen(ivar, stdin=pile.stdout, stdout=subprocess.DEVNULL,
                                      stderr=subprocess.PIPE, text=True, errors="replace")
            except FileNotFoundError:
                pile.kill()
                pile.stdout.close()
                pile.wait()
                task.log("Command not found: 'ivar'. Check that it is installed and on PATH.", "error")
                return 127
            pile.stdout.close()  # ให้ samtools ได้ SIGPIPE ถ้า ivar หยุดก่อน
            rc = stream_process(task, iv, lf)
            prc = pile.wait()
        return rc or prc


if __name__ == "__main__":
    launch(AlignApp)
