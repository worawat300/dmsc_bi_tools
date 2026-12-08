"""
Benchmark: the current one-sample-at-a-time processing versus several samples at once.

  python ci/benchmark.py --app <folder with tools/> --samples 20 --out <work folder> [--workers 2,4]

Simulates a 30 kb viral genome with N Illumina paired-end samples and N Nanopore samples, then runs
each workflow step with the program's own job code:
  * sequential: as DMSc Tools v1.1 does now: one sample after another, each using every CPU thread
  * parallel W: W samples at the same time, each with CPU/W threads
Writes benchmark.md (a table) and benchmark.json, and checks that both ways give identical consensus FASTA.
"""
import argparse
import gzip
import json
import os
import random
import shutil
import sys
import time
from concurrent.futures import ThreadPoolExecutor

ap = argparse.ArgumentParser()
ap.add_argument("--app", required=True)
ap.add_argument("--samples", type=int, default=20)
ap.add_argument("--out", default="bench")
ap.add_argument("--workers", default="2,4")
ap.add_argument("--pe-pairs", type=int, default=50000)
ap.add_argument("--ont-reads", type=int, default=4000)
args = ap.parse_args()
sys.path.insert(0, os.path.join(os.path.abspath(args.app), "tools"))

import qc                      # noqa: E402
import map_nanopore_gui        # noqa: E402
import map_illumina_pair       # noqa: E402
import Align_gui               # noqa: E402

CPU = os.cpu_count() or 1
OUT = os.path.abspath(args.out)
N = args.samples
rng = random.Random(7)
COMP = str.maketrans("ACGT", "TGCA")


class Task:
    def __init__(self):
        self.cancelled, self.current_proc, self.ok, self.failed, self.fatal_msg = False, None, [], [], None
        self.recent = []

    def log(self, msg, level="info"):
        if level in ("muted", "cmd", "info"):
            self.recent = (self.recent + [msg])[-20:]

    def step(self, *a):
        pass

    def item_done(self, name, rc):
        (self.ok if rc == 0 else self.failed).append(name)
        if rc:
            print(f"   FAILED {name} ({rc})\n   " + "\n   ".join(self.recent), flush=True)

    def fatal(self, msg):
        self.fatal_msg = msg
        print("   FATAL", msg, flush=True)


# ------------------------------------------------------------------ data
def rc(s):
    return s[::-1].translate(COMP)


def ont_read(ref):
    n = rng.randint(800, 2500)
    p = rng.randrange(0, len(ref) - n)
    s = list(ref[p:p + n])
    for _ in range(int(n * 0.04)):                     # ~4% substitutions and indels
        i = rng.randrange(len(s))
        r = rng.random()
        if r < 0.5:
            s[i] = rng.choice("ACGT")
        elif r < 0.75:
            s[i] = ""
        else:
            s[i] += rng.choice("ACGT")
    s = "".join(s)
    return s if rng.random() < 0.5 else rc(s)


def make_data():
    ref = "".join(rng.choice("ACGT") for _ in range(30000))
    os.makedirs(OUT, exist_ok=True)
    with open(os.path.join(OUT, "ref.fasta"), "w") as fh:
        fh.write(">virus\n" + "\n".join(ref[i:i + 70] for i in range(0, len(ref), 70)) + "\n")
    pe, ont = os.path.join(OUT, "pe"), os.path.join(OUT, "ont")
    os.makedirs(pe, exist_ok=True)
    os.makedirs(ont, exist_ok=True)
    q150 = "I" * 150
    for k in range(1, N + 1):
        # each sample differs from the reference at a few positions, like real isolates
        var = list(ref)
        for _ in range(30):
            i = rng.randrange(len(var))
            var[i] = rng.choice("ACGT")
        var = "".join(var)
        with gzip.open(os.path.join(pe, f"S{k:02d}_R1_001.fastq.gz"), "wt", compresslevel=1) as f1, \
             gzip.open(os.path.join(pe, f"S{k:02d}_R2_001.fastq.gz"), "wt", compresslevel=1) as f2:
            for j in range(args.pe_pairs):
                p = rng.randrange(0, len(var) - 400)
                f1.write(f"@r{j}/1\n{var[p:p + 150]}\n+\n{q150}\n")
                f2.write(f"@r{j}/2\n{rc(var[p + 250:p + 400])}\n+\n{q150}\n")
        with gzip.open(os.path.join(ont, f"O{k:02d}.fastq.gz"), "wt", compresslevel=1) as fo:
            for j in range(args.ont_reads):
                s = ont_read(var)
                fo.write(f"@o{j}\n{s}\n+\n{'5' * len(s)}\n")
        print(f"  sample {k}/{N}", flush=True)
    return pe, ont


def split(folder, key):
    """One sub-folder per sample (links to the files), so each sample can run as its own job."""
    groups = {}
    for f in sorted(os.listdir(folder)):
        if f.startswith("_"):
            continue
        groups.setdefault(key(f), []).append(f)
    out = {}
    for name, files in groups.items():
        d = os.path.join(folder, "_split", name)
        os.makedirs(d, exist_ok=True)
        for f in files:
            dst = os.path.join(d, f)
            if not os.path.exists(dst):
                os.symlink(os.path.join(folder, f), dst)
        out[name] = d
    return out


# ------------------------------------------------------------------ steps
STEPS = [
    # name, input kind, build params(in_dir, out_dir, threads)
    ("FastQC (Illumina PE)", "pe",
     lambda i, o, t: (object.__new__(qc.QCApp).job,
                      {"input_dir": i, "out_dir": o, "threads": t, "mode": "qc", "platform": "illumina"})),
    ("fastp trim (Illumina)", "pe",
     lambda i, o, t: (object.__new__(qc.QCApp).job,
                      {"input_dir": i, "out_dir": o, "threads": t, "mode": "trim", "platform": "illumina"})),
    ("NanoStat + NanoPlot", "ont",
     lambda i, o, t: (object.__new__(qc.QCApp).job,
                      {"input_dir": i, "out_dir": o, "threads": t, "mode": "qc", "platform": "nanopore"})),
    ("Porechop trim (Nanopore)", "ont",
     lambda i, o, t: (object.__new__(qc.QCApp).job,
                      {"input_dir": i, "out_dir": o, "threads": t, "mode": "trim", "platform": "nanopore"})),
    ("minimap2 mapping (Illumina PE)", "pe",
     lambda i, o, t: (object.__new__(map_illumina_pair.IlluminaPairedApp).job,
                      {"ref": REF, "fastq_dir": i, "out_dir": o, "threads": t})),
    ("minimap2 mapping (Nanopore)", "ont",
     lambda i, o, t: (object.__new__(map_nanopore_gui.NanoporeMapApp).job,
                      {"ref": REF, "fastq_dir": i, "out_dir": o, "threads": t})),
    ("BAM + consensus (Illumina PE)", "sam_pe",
     lambda i, o, t: (object.__new__(Align_gui.AlignApp).job,
                      {"mode": "both", "in_dir": i, "out_dir": o, "threads": t, "q": 20, "t": 0.0, "m": 10})),
    ("BAM + consensus (Nanopore)", "sam_ont",
     lambda i, o, t: (object.__new__(Align_gui.AlignApp).job,
                      {"mode": "both", "in_dir": i, "out_dir": o, "threads": t, "q": 20, "t": 0.0, "m": 10})),
]


def run_sequential(step, in_dir, out_dir):
    fn, p = step(in_dir, out_dir, CPU)
    t = Task()
    t0 = time.time()
    fn(t, p)
    return time.time() - t0, len(t.ok), len(t.failed)


def run_parallel(step, groups, out_dir, workers):
    threads = max(1, CPU // workers)

    def one(item):
        name, d = item
        fn, p = step(d, os.path.join(out_dir, name), threads)
        t = Task()
        fn(t, p)
        return len(t.ok), len(t.failed)

    t0 = time.time()
    with ThreadPoolExecutor(workers) as ex:
        res = list(ex.map(one, groups.items()))
    return time.time() - t0, sum(r[0] for r in res), sum(r[1] for r in res)


def consensus(folder):
    seqs = {}
    for root, _, files in os.walk(folder):
        for f in files:
            if f.endswith(".fasta"):
                seqs[f] = "".join(l.strip() for l in open(os.path.join(root, f)) if not l.startswith(">"))
    return seqs


def main():
    global REF
    print(f"CPU threads: {CPU}; samples: {N} Illumina PE ({args.pe_pairs} pairs) + {N} Nanopore "
          f"({args.ont_reads} reads)", flush=True)
    t0 = time.time()
    pe, ont = make_data()
    REF = os.path.join(OUT, "ref.fasta")
    print(f"data made in {time.time() - t0:.0f}s", flush=True)

    modes = ["sequential"] + [f"parallel {w}" for w in map(int, args.workers.split(","))]
    results = {m: {} for m in modes}
    inputs = {m: {"pe": pe, "ont": ont} for m in modes}

    for name, kind, step in STEPS:
        for m in modes:
            src = inputs[m][kind]
            out = os.path.join(OUT, m.replace(" ", "_"), name.split(" (")[0].replace(" ", "_") + "_" + kind)
            shutil.rmtree(out, ignore_errors=True)
            if m == "sequential":
                sec, ok, bad = run_sequential(step, src, out)
            else:
                w = int(m.split()[1])
                key = (lambda f: f.split("_R")[0]) if kind == "pe" else (lambda f: f.split(".")[0].split("_sorted")[0])
                sec, ok, bad = run_parallel(step, split(src, key), out, w)
            results[m][name] = {"seconds": round(sec, 1), "ok": ok, "failed": bad}
            print(f"  {name:32s} {m:11s} {sec:7.1f}s  ok={ok} failed={bad}", flush=True)
            # mapping output feeds the consensus step of the same mode
            if name.startswith("minimap2"):
                sams = os.path.join(OUT, m.replace(" ", "_"), "sams_" + kind)
                os.makedirs(sams, exist_ok=True)
                for root, _, files in os.walk(out):
                    for f in files:
                        if f.endswith(".sam"):
                            os.replace(os.path.join(root, f), os.path.join(sams, f))
                inputs[m]["sam_" + kind] = sams

    # same answers?
    same = True
    for kind in ("Illumina PE", "Nanopore"):
        ref_c = None
        for m in modes:
            c = consensus(os.path.join(OUT, m.replace(" ", "_"),
                                       "BAM_+_consensus_" + ("sam_pe" if kind == "Illumina PE" else "sam_ont")))
            if ref_c is None:
                ref_c = c
            elif c != ref_c:
                same = False
                print(f"  DIFFERENT consensus for {kind} in {m}", flush=True)
        print(f"  {kind}: {len(ref_c)} consensus FASTA files", flush=True)

    # table
    lines = [f"### DMSc Tools benchmark: {N} samples each, {CPU} CPU threads", "",
             "| Step | " + " | ".join(modes) + " |", "|---|" + "---:|" * len(modes)]
    totals = {m: 0.0 for m in modes}
    for name, _, _ in STEPS:
        base = results["sequential"][name]["seconds"]
        cells = []
        for m in modes:
            s = results[m][name]["seconds"]
            totals[m] += s
            cells.append(f"{s:.0f} s" + ("" if m == "sequential" else f" ({base / s:.1f}×)"))
        lines.append(f"| {name} | " + " | ".join(cells) + " |")
    tb = totals["sequential"]
    lines.append("| **Total** | " + " | ".join(
        f"**{totals[m] / 60:.1f} min**" + ("" if m == "sequential" else f" **({tb / totals[m]:.1f}×)**")
        for m in modes) + " |")
    lines += ["", f"Consensus identical in every mode: **{'yes' if same else 'NO'}**",
              f"Failed items: {sum(v['failed'] for m in modes for v in results[m].values())}"]
    md = "\n".join(lines)
    print("\n" + md)
    open(os.path.join(OUT, "benchmark.md"), "w").write(md + "\n")
    json.dump({"cpu": CPU, "samples": N, "results": results, "same_consensus": same},
              open(os.path.join(OUT, "benchmark.json"), "w"), indent=1)


if __name__ == "__main__":
    main()
