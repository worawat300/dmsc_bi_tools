"""
Compare two versions of the program on the same simulated data and the same tools.

  python ci/benchmark_compare.py --base <app folder> --new <app folder> --samples 20 --workers 2,4 --out <folder>

Runs, one after another:  base (the released version, one sample at a time),
                          new with Samples at once = 1, and new with each value in --workers.
Each run happens in its own Python process (the two versions have the same module names) and uses the
program's own job code. Writes compare.md and compare.json, and checks that every run gives identical
consensus FASTA.
"""
import argparse
import gzip
import json
import os
import random
import subprocess
import sys
import time

COMP = str.maketrans("ACGT", "TGCA")
STEPS = [
    # label, input, module, class, params
    ("FastQC (Illumina PE)", "pe", "qc", "QCApp", {"mode": "qc", "platform": "illumina"}),
    ("fastp trim (Illumina PE)", "pe", "qc", "QCApp", {"mode": "trim", "platform": "illumina"}),
    ("NanoStat + NanoPlot", "ont", "qc", "QCApp", {"mode": "qc", "platform": "nanopore"}),
    ("Porechop trim (Nanopore)", "ont", "qc", "QCApp", {"mode": "trim", "platform": "nanopore"}),
    ("minimap2 mapping (Illumina PE)", "pe", "map_illumina_pair", "IlluminaPairedApp", {}),
    ("minimap2 mapping (Nanopore)", "ont", "map_nanopore_gui", "NanoporeMapApp", {}),
    ("BAM + consensus (Illumina PE)", "sam_pe", "Align_gui", "AlignApp", {"mode": "both", "q": 20, "t": 0.0, "m": 10}),
    ("BAM + consensus (Nanopore)", "sam_ont", "Align_gui", "AlignApp", {"mode": "both", "q": 20, "t": 0.0, "m": 10}),
]


# ------------------------------------------------------------------ child: one version, one setting
def child(app, data, out, workers):
    sys.path.insert(0, os.path.join(app, "tools"))
    import importlib

    class Task:
        def __init__(self):
            self.cancelled, self.current_proc, self.procs = False, None, set()
            self.ok, self.failed, self.fatal_msg, self.recent = [], [], None, []

        def log(self, msg, level="info"):
            self.recent = (self.recent + [msg])[-15:]

        def step(self, *a):
            pass

        def item_done(self, name, rc):
            (self.ok if rc == 0 else self.failed).append(name)
            if rc:
                print("FAILED", name, rc, *self.recent, sep="\n  ", file=sys.stderr, flush=True)

        def fatal(self, msg):
            self.fatal_msg = msg
            print("FATAL", msg, file=sys.stderr, flush=True)

    cpu = os.cpu_count() or 1
    ref = os.path.join(data, "ref.fasta")
    res = {}
    for label, kind, mod, cls, extra in STEPS:
        app_cls = getattr(importlib.import_module(mod), cls)
        dst = os.path.join(out, label.split(" (")[0].replace(" ", "_").replace("+", "") + "_" + kind)
        src = os.path.join(out, "sams_" + kind[4:]) if kind.startswith("sam") else os.path.join(data, kind)
        p = dict(extra, threads=cpu, workers=workers)
        if mod == "qc":
            p.update(input_dir=src, out_dir=dst)
        elif mod == "Align_gui":
            p.update(in_dir=src, out_dir=dst)
        else:
            p.update(ref=ref, fastq_dir=src, out_dir=dst)
        t = Task()
        t0 = time.time()
        object.__new__(app_cls).job(t, p)
        res[label] = {"seconds": round(time.time() - t0, 1), "ok": len(t.ok), "failed": len(t.failed)}
        print(f"  {label:32s} {res[label]['seconds']:7.1f}s ok={len(t.ok)} failed={len(t.failed)}", flush=True)
        if mod.startswith("map_"):
            sams = os.path.join(out, "sams_" + kind)
            os.makedirs(sams, exist_ok=True)
            for f in os.listdir(dst):
                if f.endswith(".sam"):
                    os.replace(os.path.join(dst, f), os.path.join(sams, f))
    cons = {}
    for kind in ("sam_pe", "sam_ont"):
        d = os.path.join(out, "BAM__consensus_" + kind)
        for f in sorted(os.listdir(d)) if os.path.isdir(d) else []:
            if f.endswith(".fasta"):
                cons[f"{kind}/{f}"] = "".join(l.strip() for l in open(os.path.join(d, f)) if not l.startswith(">"))
    json.dump({"steps": res, "consensus": cons}, open(os.path.join(out, "result.json"), "w"))


# ------------------------------------------------------------------ data
def make_data(folder, n, pairs, ont_reads):
    rng = random.Random(7)
    rc = lambda s: s[::-1].translate(COMP)  # noqa: E731
    ref = "".join(rng.choice("ACGT") for _ in range(30000))
    pe, ont = os.path.join(folder, "pe"), os.path.join(folder, "ont")
    os.makedirs(pe, exist_ok=True)
    os.makedirs(ont, exist_ok=True)
    with open(os.path.join(folder, "ref.fasta"), "w") as fh:
        fh.write(">virus\n" + "\n".join(ref[i:i + 70] for i in range(0, len(ref), 70)) + "\n")
    q = "I" * 150
    for k in range(1, n + 1):
        var = list(ref)
        for _ in range(30):
            var[rng.randrange(len(var))] = rng.choice("ACGT")
        var = "".join(var)
        with gzip.open(os.path.join(pe, f"S{k:02d}_R1_001.fastq.gz"), "wt", compresslevel=1) as f1, \
             gzip.open(os.path.join(pe, f"S{k:02d}_R2_001.fastq.gz"), "wt", compresslevel=1) as f2:
            for j in range(pairs):
                p = rng.randrange(0, len(var) - 400)
                f1.write(f"@r{j}/1\n{var[p:p + 150]}\n+\n{q}\n")
                f2.write(f"@r{j}/2\n{rc(var[p + 250:p + 400])}\n+\n{q}\n")
        with gzip.open(os.path.join(ont, f"O{k:02d}.fastq.gz"), "wt", compresslevel=1) as fo:
            for j in range(ont_reads):
                L = rng.randint(800, 2500)
                p = rng.randrange(0, len(var) - L)
                s = list(var[p:p + L])
                for _ in range(int(L * 0.04)):
                    i = rng.randrange(len(s))
                    r = rng.random()
                    s[i] = rng.choice("ACGT") if r < 0.5 else ("" if r < 0.75 else s[i] + rng.choice("ACGT"))
                s = "".join(s)
                s = s if rng.random() < 0.5 else rc(s)
                fo.write(f"@o{j}\n{s}\n+\n{'5' * len(s)}\n")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--base")
    ap.add_argument("--new")
    ap.add_argument("--samples", type=int, default=20)
    ap.add_argument("--workers", default="2,4")
    ap.add_argument("--out", default="compare")
    ap.add_argument("--pe-pairs", type=int, default=50000)
    ap.add_argument("--ont-reads", type=int, default=4000)
    ap.add_argument("--child", nargs=4, metavar=("APP", "DATA", "OUT", "WORKERS"))
    a = ap.parse_args()
    if a.child:
        app, data, out, w = a.child
        os.makedirs(out, exist_ok=True)
        return child(os.path.abspath(app), data, out, int(w))

    out = os.path.abspath(a.out)
    data = os.path.join(out, "data")
    cpu = os.cpu_count() or 1
    print(f"CPU threads: {cpu}; {a.samples} Illumina PE samples ({a.pe_pairs} pairs) + "
          f"{a.samples} Nanopore samples ({a.ont_reads} reads)", flush=True)
    make_data(data, a.samples, a.pe_pairs, a.ont_reads)

    runs = [("v1.1 (now)", a.base, 1), ("new · 1 at once", a.new, 1)] + \
           [(f"new · {w} at once", a.new, int(w)) for w in a.workers.split(",")]
    results = {}
    for label, app, w in runs:
        print(f"\n== {label}", flush=True)
        d = os.path.join(out, label.replace(" ", "_").replace("·", "").replace("(", "").replace(")", ""))
        rc = subprocess.run([sys.executable, __file__, "--child", app, data, d, str(w)]).returncode
        if rc:
            sys.exit(rc)
        results[label] = json.load(open(os.path.join(d, "result.json")))

    labels = [r[0] for r in runs]
    base = results[labels[0]]
    same = all(results[l]["consensus"] == base["consensus"] for l in labels)
    lines = [f"### v1.1 vs new: {a.samples} samples per platform, {cpu} CPU threads", "",
             "| Step | " + " | ".join(labels) + " |", "|---|" + "---:|" * len(labels)]
    tot = {l: 0.0 for l in labels}
    for step in [s[0] for s in STEPS]:
        b = base["steps"][step]["seconds"]
        cells = []
        for l in labels:
            sec = results[l]["steps"][step]["seconds"]
            tot[l] += sec
            cells.append(f"{sec:.0f} s" + ("" if l == labels[0] else f" ({b / max(sec, 0.1):.1f}×)"))
        lines.append(f"| {step} | " + " | ".join(cells) + " |")
    lines.append("| **Total** | " + " | ".join(
        f"**{tot[l] / 60:.1f} min**" + ("" if l == labels[0] else f" **({tot[labels[0]] / tot[l]:.1f}×)**")
        for l in labels) + " |")
    failed = sum(v["failed"] for l in labels for v in results[l]["steps"].values())
    lines += ["", f"Consensus identical in every run: **{'yes' if same else 'NO'}** "
              f"({len(base['consensus'])} FASTA files). Failed items: {failed}."]
    md = "\n".join(lines)
    print("\n" + md)
    open(os.path.join(out, "compare.md"), "w").write(md + "\n")
    json.dump({l: results[l]["steps"] for l in labels}, open(os.path.join(out, "compare.json"), "w"), indent=1)
    sys.exit(0 if same and not failed else 1)


if __name__ == "__main__":
    main()
