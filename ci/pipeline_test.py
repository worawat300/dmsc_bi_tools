"""
End-to-end test of every DMSc Tools workflow on a small synthetic data set, without opening windows.

  python ci/pipeline_test.py [--app <folder with main_launcher.py and tools/>] [--out <work folder>]

Makes a random 3 kb reference and simulated Illumina single-end, Illumina paired-end and Nanopore reads,
then runs the same job code the windows run: QC (FastQC, NanoStat/NanoPlot), trimming (fastp, Porechop),
mapping (minimap2, all three modes) and alignment/consensus (samtools + iVar, all three modes).
Exits 1 if any step fails or the consensus does not match the reference.
"""
import argparse
import gzip
import os
import random
import sys
import time

ap = argparse.ArgumentParser()
ap.add_argument("--app", default=os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
ap.add_argument("--out", default="pipeline-test")
args = ap.parse_args()
sys.path.insert(0, os.path.join(os.path.abspath(args.app), "tools"))

import qc                      # noqa: E402
import map_nanopore_gui        # noqa: E402
import map_illumina_single     # noqa: E402
import map_illumina_pair       # noqa: E402
import Align_gui               # noqa: E402

OUT = os.path.abspath(args.out)
rng = random.Random(42)
COMP = str.maketrans("ACGT", "TGCA")


class FakeTask:
    """Stands in for the window's background task: prints the log and records results."""

    def __init__(self, name):
        self.name, self.cancelled, self.current_proc = name, False, None
        self.ok, self.failed, self.fatal_msg = [], [], None
        self.recent = []                                 # tool output since the last result

    def log(self, msg, level="info"):
        if level in ("muted", "cmd", "info"):
            self.recent = (self.recent + [msg])[-40:]
        if level in ("error", "warning", "success", "header"):
            print(f"    [{level}] {msg}", flush=True)

    def step(self, i, n, text):
        print(f"  {text} ({i}/{n})", flush=True)

    def item_done(self, name, rc):
        if rc != 0:
            print("    --- output of the failed command ---", flush=True)
            for line in self.recent:
                print(f"    | {line}", flush=True)
        self.recent = []
        (self.ok if rc == 0 else self.failed).append(name)
        self.log(f"{name}: {'completed' if rc == 0 else f'failed ({rc})'}", "success" if rc == 0 else "error")

    def fatal(self, msg):
        self.fatal_msg = msg
        self.log(msg, "error")


def mutate(seq, rate):
    out = []
    for b in seq:
        r = rng.random()
        if r < rate / 3:
            continue                                   # deletion
        if r < 2 * rate / 3:
            out.append(rng.choice("ACGT"))             # substitution
        else:
            out.append(b)
        if rng.random() < rate / 3:
            out.append(rng.choice("ACGT"))             # insertion
    return "".join(out)


def write_fastq(path, reads, qual="I"):
    op = gzip.open if path.endswith(".gz") else open
    with op(path, "wt") as fh:
        for i, s in enumerate(reads):
            fh.write(f"@r{i}\n{s}\n+\n{qual * len(s)}\n")


def make_data():
    ref = "".join(rng.choice("ACGT") for _ in range(3000))
    d = {k: os.path.join(OUT, k) for k in ("se", "pe", "ont")}
    for p in d.values():
        os.makedirs(p, exist_ok=True)
    with open(os.path.join(OUT, "ref.fasta"), "w") as fh:
        fh.write(">ref\n" + "\n".join(ref[i:i + 70] for i in range(0, len(ref), 70)) + "\n")
    for sample in ("S1", "S2"):
        se = [ref[p:p + 150] for p in (rng.randrange(0, len(ref) - 150) for _ in range(1500))]
        write_fastq(os.path.join(d["se"], f"{sample}.fastq.gz"), se)
        r1, r2 = [], []
        for _ in range(1500):
            p = rng.randrange(0, len(ref) - 350)
            r1.append(ref[p:p + 150])
            r2.append(ref[p + 200:p + 350][::-1].translate(COMP))
        write_fastq(os.path.join(d["pe"], f"{sample}_R1_001.fastq.gz"), r1)
        write_fastq(os.path.join(d["pe"], f"{sample}_R2_001.fastq.gz"), r2)
        ont = []
        for _ in range(300):
            n = rng.randint(800, 2000)
            p = rng.randrange(0, len(ref) - n)
            s = mutate(ref[p:p + n], 0.03)
            ont.append(s if rng.random() < 0.5 else s[::-1].translate(COMP))
        write_fastq(os.path.join(d["ont"], f"{sample}.fastq"), ont, qual="5")
    return ref, d


def run(label, fn, task_params, expect):
    task = FakeTask(label)
    print(f"\n== {label}", flush=True)
    t0 = time.time()
    fn(task, task_params)
    ok = not task.failed and not task.fatal_msg and len(task.ok) == expect
    print(f"   {'PASS' if ok else 'FAIL'}  {len(task.ok)} ok, {len(task.failed)} failed, "
          f"expected {expect}  ({time.time() - t0:.0f}s)", flush=True)
    return ok


def identity(a, b):
    """Rough identity of consensus b against reference a (consensus may be trimmed at the ends)."""
    import difflib
    b = b.strip("N")
    blocks = difflib.SequenceMatcher(None, a, b, autojunk=False).get_matching_blocks()
    return sum(m.size for m in blocks) / max(len(b), 1)


def main():
    os.makedirs(OUT, exist_ok=True)
    ref, d = make_data()
    refp = os.path.join(OUT, "ref.fasta")
    o = lambda n: os.path.join(OUT, n)  # noqa: E731
    results = {}
    T = 2

    align = object.__new__(Align_gui.AlignApp)          # job code only: no window
    results["QC Illumina (FastQC)"] = run("QC Illumina (FastQC)", qc.QCApp.job.__get__(object.__new__(qc.QCApp)),
        {"input_dir": d["se"], "out_dir": o("qc"), "threads": T, "mode": "qc", "platform": "illumina"}, 2)
    results["QC Nanopore (NanoStat, NanoPlot)"] = run("QC Nanopore", qc.QCApp.job.__get__(object.__new__(qc.QCApp)),
        {"input_dir": d["ont"], "out_dir": o("qc"), "threads": T, "mode": "qc", "platform": "nanopore"}, 2)
    results["Trim Illumina (fastp)"] = run("Trim Illumina", qc.QCApp.job.__get__(object.__new__(qc.QCApp)),
        {"input_dir": d["se"], "out_dir": o("trim"), "threads": T, "mode": "trim", "platform": "illumina"}, 2)
    results["Trim Nanopore (Porechop)"] = run("Trim Nanopore", qc.QCApp.job.__get__(object.__new__(qc.QCApp)),
        {"input_dir": d["ont"], "out_dir": o("trim"), "threads": T, "mode": "trim", "platform": "nanopore"}, 2)

    for label, mod, cls, src, dst in [
        ("Map Nanopore", map_nanopore_gui, "NanoporeMapApp", "ont", "sam_ont"),
        ("Map Illumina single-end", map_illumina_single, "IlluminaSingleApp", "se", "sam_se"),
        ("Map Illumina paired-end", map_illumina_pair, "IlluminaPairedApp", "pe", "sam_pe"),
    ]:
        app = object.__new__(getattr(mod, cls))
        results[label] = run(label, app.job,
                             {"ref": refp, "fastq_dir": d[src], "out_dir": o(dst), "threads": T}, 2)

    cons = {"q": 20, "t": 0.0, "m": 10, "threads": T}
    results["Align + consensus (SE)"] = run("Align + consensus (SE)", align.job,
        dict(cons, mode="both", in_dir=o("sam_se"), out_dir=o("cons_se")), 2)
    results["Align + consensus (PE)"] = run("Align + consensus (PE)", align.job,
        dict(cons, mode="both", in_dir=o("sam_pe"), out_dir=o("cons_pe")), 2)
    results["Alignment only (ONT)"] = run("Alignment only (ONT)", align.job,
        dict(cons, mode="align", in_dir=o("sam_ont"), out_dir=o("bam_ont")), 2)
    results["Consensus only (ONT)"] = run("Consensus only (ONT)", align.job,
        dict(cons, mode="consensus", in_dir=o("bam_ont"), out_dir=o("cons_ont")), 2)

    print("\n== Consensus accuracy", flush=True)
    for folder in ("cons_se", "cons_pe", "cons_ont"):
        for f in sorted(os.listdir(o(folder))):
            if f.endswith(".fasta"):
                seq = "".join(l.strip() for l in open(os.path.join(o(folder), f)) if not l.startswith(">"))
                ident = identity(ref, seq)
                good = ident >= 0.95 and len(seq.strip("N")) >= 0.9 * len(ref)
                results[f"accuracy {folder}/{f}"] = good
                print(f"   {'PASS' if good else 'FAIL'}  {folder}/{f}: {len(seq)} bp, identity {ident:.3f}")

    print("\n== Summary")
    for k, v in results.items():
        print(f"   {'PASS' if v else 'FAIL'}  {k}")
    sys.exit(0 if all(results.values()) else 1)


if __name__ == "__main__":
    main()
