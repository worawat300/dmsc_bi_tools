#!/usr/bin/env python3
"""
dmsc_reads.py
Finds the FASTQ files of each sample and, when a sample has several files, joins them into one
before the tool runs. Used by NGS QC & Trimming and the three mapping tools (no window of its own).

Layouts ("Files per sample"):
  file    one FASTQ file (or one R1/R2 pair) per sample: the behaviour of v1.1
  folder  each sub-folder is one sample, e.g. MinKNOW fastq_pass/barcode01/*.fastq.gz
  name    files that differ only in lane (L001-L004) or chunk number belong to one sample
Option "look inside sub-folders" makes the file and name layouts search sub-folders too.

Joining: .fastq.gz files are concatenated as they are (a valid multi-member gzip file, reads unchanged);
plain .fastq files are compressed on the way. The originals are only read.
"""
import csv
import gzip
import os
import re
import shutil

FASTQ_EXTS = (".fastq.gz", ".fq.gz", ".fastq", ".fq")
SKIP_DIRS = {"merged_fastq", "__pycache__"}

# R1/R2 at the end of the name: S1_R1.fastq.gz, S1_S1_L001_R1_001.fastq.gz, SRR123_1.fq, sample.2.fastq
PAIR_RE = re.compile(r"^(?P<prefix>.+)[._]R?(?P<read>[12])(?:_\d{3})?\.(?:fastq|fq)(?:\.gz)?$", re.IGNORECASE)
# Illumina name parts: <sample>_S<n>_L<lane>_R<read>_001
NAME_RE = re.compile(r"^(?P<sample>.+?)(?:_S\d+)?(?:_L\d{3})?[._]R?(?P<read>[12])(?:_\d{3})?\.(?:fastq|fq)(?:\.gz)?$",
                     re.IGNORECASE)


def is_fastq(name):
    return name.lower().endswith(FASTQ_EXTS) and not name.startswith(".")


def strip_ext(name):
    return re.sub(r"\.(fastq|fq)(\.gz)?$", "", name, flags=re.IGNORECASE)


def natural_key(text):
    return [int(t) if t.isdigit() else t.lower() for t in re.split(r"(\d+)", text)]


def safe_name(name):
    name = re.sub(r"[^A-Za-z0-9._-]+", "_", name.strip()).strip("._")
    return name or "sample"


def find_fastq(folder, recursive):
    """Full paths of FASTQ files in folder (and its sub-folders when recursive), in natural order."""
    out = []
    if recursive:
        for root, dirs, files in os.walk(folder):
            dirs[:] = sorted((d for d in dirs if not d.startswith(".") and d not in SKIP_DIRS), key=natural_key)
            out += [os.path.join(root, f) for f in files if is_fastq(f)]
    else:
        try:
            out = [os.path.join(folder, f) for f in os.listdir(folder)
                   if is_fastq(f) and os.path.isfile(os.path.join(folder, f))]
        except OSError:
            return []
    return sorted(out, key=lambda p: natural_key(os.path.relpath(p, folder)))


def _size(paths):
    total = 0
    for p in paths:
        try:
            total += os.path.getsize(p)
        except OSError:
            pass
    return total


def _sample(name, reads, source):
    files = [p for v in reads.values() for p in v]
    return {"name": name, "reads": reads, "source": source, "files": len(files), "size": _size(files), "note": ""}


def _se_key(path):
    """Single-end 'join by file name' key: drop the lane and the trailing _001."""
    base = strip_ext(os.path.basename(path))
    base = re.sub(r"_L\d{3}(?=_|$)", "", base)
    return re.sub(r"_\d{3}$", "", base)


def discover(folder, layout="file", subfolders=False, paired=False, include_unclassified=False):
    """Returns (samples, unused_files). A sample is a dict: name, reads {"R1": [...], "R2": [...]} when paired
    (or {"": [...]}), source (text for the list), files, size, note."""
    samples, unused = [], []
    if not folder or not os.path.isdir(folder):
        return samples, unused

    if layout == "folder":
        try:
            subs = sorted((d for d in os.listdir(folder) if os.path.isdir(os.path.join(folder, d))
                           and not d.startswith(".") and d not in SKIP_DIRS), key=natural_key)
        except OSError:
            subs = []
        for d in subs:
            if d.lower() == "unclassified" and not include_unclassified:
                continue
            files = find_fastq(os.path.join(folder, d), True)
            if not files:
                continue
            if paired:
                reads = {"R1": [], "R2": []}
                for p in files:
                    m = PAIR_RE.match(os.path.basename(p))
                    (reads["R" + m["read"]] if m else unused).append(p)
            else:
                reads = {"": files}
            samples.append(_sample(d, reads, d + "/"))
        unused += find_fastq(folder, False)          # loose files next to the sample folders

    elif layout == "name":
        groups = {}
        for p in find_fastq(folder, subfolders):
            if paired:
                m = NAME_RE.match(os.path.basename(p))
                if not m:
                    unused.append(p)
                    continue
                g = groups.setdefault(m["sample"], {"R1": [], "R2": []})
                g["R" + m["read"]].append(p)
            else:
                groups.setdefault(_se_key(p), {"": []})[""].append(p)
        for name in sorted(groups, key=natural_key):
            first = next(iter(v[0] for v in groups[name].values() if v), "")
            samples.append(_sample(name, groups[name], os.path.relpath(os.path.dirname(first), folder) or "."))

    else:  # "file"
        files = find_fastq(folder, subfolders)
        if paired:
            groups = {}
            for p in files:
                m = PAIR_RE.match(os.path.basename(p))
                if not m:
                    unused.append(p)
                    continue
                groups.setdefault(m["prefix"], {"R1": [], "R2": []})["R" + m["read"]].append(p)
            for name in sorted(groups, key=natural_key):
                first = next(iter(v[0] for v in groups[name].values() if v), "")
                samples.append(_sample(name, groups[name], os.path.relpath(os.path.dirname(first), folder) or "."))
        else:
            seen = set()
            for p in files:
                name = strip_ext(os.path.basename(p))
                if name in seen:                     # same file name in two sub-folders
                    name = f"{os.path.basename(os.path.dirname(p))}_{name}"
                seen.add(name)
                samples.append(_sample(name, {"": [p]}, os.path.relpath(os.path.dirname(p), folder) or "."))

    # notes shown in the sample list
    sizes = sorted(s["size"] for s in samples)
    median = sizes[len(sizes) // 2] if sizes else 0
    for s in samples:
        notes = []
        if paired and (not s["reads"].get("R1") or not s["reads"].get("R2")):
            notes.append("R1 or R2 missing")
        if paired and len(s["reads"].get("R1", [])) != len(s["reads"].get("R2", [])):
            notes.append("different number of R1 and R2 files")
        exts = {p.lower().endswith(".gz") for v in s["reads"].values() for p in v}
        if len(exts) > 1:
            notes.append("mix of .fastq and .fastq.gz")
        if median and len(samples) > 2 and s["size"] < 0.05 * median:
            notes.append("very few reads, check the run")
        s["note"] = "; ".join(notes)
    return samples, unused


def apply_selection(samples, selection):
    """selection: {original name: new name, or None to leave the sample out}."""
    out, used = [], set()
    for s in samples:
        if selection and s["name"] in selection:
            new = selection[s["name"]]
            if new is None:
                continue
            s = dict(s, name=new)
        name = safe_name(s["name"])
        base, k = name, 2
        while name in used:
            name, k = f"{base}_{k}", k + 1
        used.add(name)
        out.append(dict(s, name=name))
    return out


def read_sample_sheet(path):
    """CSV or tab-separated, two columns: original name (barcode, folder or file name) and new sample name.
    A header row is skipped. Returns {original: new}."""
    with open(path, newline="", encoding="utf-8-sig") as fh:
        text = fh.read()
    dialect = csv.Sniffer().sniff(text[:2048], delimiters=",;\t") if text.strip() else csv.excel
    rows = [r for r in csv.reader(text.splitlines(), dialect) if len(r) >= 2 and r[0].strip()]
    if rows and rows[0][0].strip().lower() in ("barcode", "folder", "original", "file", "id", "sample_id"):
        rows = rows[1:]
    return {r[0].strip(): r[1].strip() for r in rows if r[1].strip()}


def join_files(paths, dest):
    """Join FASTQ files into one .fastq.gz. Compressed files are copied as they are; plain ones are compressed."""
    tmp = dest + ".part"
    with open(tmp, "wb") as out:
        for p in paths:
            if p.lower().endswith(".gz"):
                with open(p, "rb") as src:
                    shutil.copyfileobj(src, out, 4 * 1024 * 1024)
            else:
                with open(p, "rb") as src, gzip.GzipFile(fileobj=out, mode="wb", compresslevel=1) as gz:
                    shutil.copyfileobj(src, gz, 4 * 1024 * 1024)
    os.replace(tmp, dest)
    return dest


def human_size(n):
    for unit in ("B", "KB", "MB", "GB", "TB"):
        if n < 1024 or unit == "TB":
            return f"{n:.0f} {unit}" if unit in ("B", "KB") else f"{n:.1f} {unit}"
        n /= 1024


def summary(samples, unused, paired):
    """One line for under the folder box, and whether it looks usable."""
    if not samples:
        return ("No samples found with this layout" + (f" ({len(unused)} files not used)" if unused else ""), False)
    files = sum(s["files"] for s in samples)
    per = sorted({s["files"] for s in samples})
    each = f"{per[0]} file{'s' if per[0] != 1 else ''} each" if len(per) == 1 else f"{per[0]}–{per[-1]} files each"
    text = f"{len(samples)} sample{'s' if len(samples) != 1 else ''}{' (R1 + R2)' if paired else ''} · {each} · " \
           f"{files} files · {human_size(sum(s['size'] for s in samples))}"
    flagged = sum(1 for s in samples if s["note"])
    if flagged:
        text += f" · {flagged} to check"
    if unused:
        text += f" · {len(unused)} files not used"
    return text, True
