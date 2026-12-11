# DMSc Bioinformatics Tools (DMSc_BI)

**English** · [ภาษาไทย](README.th.md)

Point-and-click desktop tools for viral and bacterial NGS data from Illumina and Oxford Nanopore sequencers.
No command line needed: choose folders, press **Run**, and follow the progress in the window.

| Step | Tool | Uses |
|---|---|---|
| 1. Quality control | NGS QC & Trimming | FastQC, NanoStat, NanoPlot, fastp, Porechop |
| 2. Read mapping | Nanopore · Illumina single-end · Illumina paired-end | minimap2 |
| 3. Consensus | Alignment & Consensus (SAM → sorted BAM → consensus FASTA) | samtools, iVar |

[![Check](https://github.com/worawat300/dmsc_bi_tools/actions/workflows/check.yml/badge.svg)](https://github.com/worawat300/dmsc_bi_tools/actions/workflows/check.yml)
[![Installers](https://github.com/worawat300/dmsc_bi_tools/actions/workflows/installers.yml/badge.svg)](https://github.com/worawat300/dmsc_bi_tools/actions/workflows/installers.yml)
[![Windows installer](https://github.com/worawat300/dmsc_bi_tools/actions/workflows/windows.yml/badge.svg)](https://github.com/worawat300/dmsc_bi_tools/actions/workflows/windows.yml)

**Contents:** [Install](#1-install) · [Using the program](#2-using-the-program) · [Example runs](#3-example-runs) ·
[Output files](#4-output-files) · [Troubleshooting](#5-troubleshooting) · [Install with conda](#6-install-with-conda) ·
[For developers](#7-for-developers)

---

## 1. Install

Download the installer for your computer. Each installer contains Python and every tool listed above:
no conda, no internet connection and no administrator password are needed during installation.

| Computer | File (version 1.3) | How |
|---|---|---|
| **Windows 10 (21H2+) / 11** | [⬇ DMScTools-1.3-Windows-x64-Setup.exe](https://github.com/worawat300/dmsc_bi_tools/releases/download/v1.3/DMScTools-1.3-Windows-x64-Setup.exe) (616 MB) | Double-click. Needs WSL turned on (see below). |
| **macOS (Intel and Apple Silicon)** | [⬇ DMScTools-1.3-MacOSX-x86_64.pkg](https://github.com/worawat300/dmsc_bi_tools/releases/download/v1.3/DMScTools-1.3-MacOSX-x86_64.pkg) (414 MB) | Double-click, choose *Install for me only*. On M1–M4 Macs it runs through Rosetta 2, which macOS offers to install. |
| **Linux / WSL** | [⬇ DMScTools-1.3-Linux-x86_64.sh](https://github.com/worawat300/dmsc_bi_tools/releases/download/v1.3/DMScTools-1.3-Linux-x86_64.sh) (489 MB) | `bash DMScTools-1.3-Linux-x86_64.sh` |

Click a file name to download it. Release notes and older versions: [all releases](https://github.com/worawat300/dmsc_bi_tools/releases).
To update, install the new version over the old one.

**Windows:** the tools run in a small Linux system (WSL) that the installer sets up by itself.
If WSL is not turned on yet, run this once in an *administrator* PowerShell and restart the computer:

```powershell
wsl --install --no-distribution
```

Then run the installer again, or *DMSc Tools - Repair* from the Start menu.

**macOS:** the installer is not signed by Apple yet. If macOS blocks the first start, open
*System Settings › Privacy & Security* and click *Open Anyway*.

**Open the program:** *DMSc Tools* in the Start menu (Windows), in *Applications* in your home folder or Launchpad (macOS),
or in your applications menu (Linux). From a terminal on Linux: `~/DMScTools/bin/dmsc-tools`.

---

## 2. Using the program

### 2.1 The Launcher

The Launcher shows the three steps of the work from left to right. Click **Open** on a tool to start it in its own window;
you can keep several tools open at once.

| Part of the window | What it does |
|---|---|
| **Aa 115%** (top right) | Text size for every window: Normal 100%, **Large 115% (default)**, Larger 125%, Largest 150%. The choice is remembered. In any window, **Ctrl +** / **Ctrl −** change it and **Ctrl 0** goes back to the default (⌘ on a Mac). If a screen is too small for the chosen size, the window uses the largest size that fits. |
| **Dark** switch | Light or dark colours. Tools opened afterwards use the same. |
| **Environment** (bottom) | A green dot means the program was found; red means it is missing. |
| **About** (top right, or **F1**) | Program version, developer, the versions of the bundled programs, and *Copy version info* to paste into a problem report. Every tool window has it too. |

### 2.2 What every tool window has

- **Folders:** type a path or click **Browse**. The line under a folder box tells you at once what was found
  (green) or what is wrong (red), so you can check before running.
- **Threads:** how many CPU threads to use. The default is all of them.
- **Samples at once:** how many samples run at the same time (default: up to 4). The threads are shared between them,
  e.g. 8 threads and 4 at once gives each sample 2 threads. Running several samples together is about twice as fast
  on a typical computer. Set it to **1** to process one sample at a time.
- **Run** starts; **Stop** ends every program that is running; **Open output folder** opens the results.
- The **progress bar** shows which sample is being processed and how many are done.
- The **Log** shows each command and its messages: green = finished, yellow = warning, red = error.
  The same log is saved as a text file in the output folder.

### 2.3 Files per sample (QC and the three mapping tools)

Under **FASTQ folder** you choose how the program finds the files of each sample.
When a sample has several files, they are **joined into one before the tool runs**.
Compressed files (`.fastq.gz`) are joined as they are, without unpacking, so this is fast and the reads are unchanged.
Your original files are only read, never changed.

| Choice | Use it when | Example |
|---|---|---|
| **One file per sample** (default) | each sample is already one file, or one R1/R2 pair | `S1_R1.fastq.gz`, `S1_R2.fastq.gz` |
| **One folder per sample** | each sample is a folder of many files, as MinKNOW writes them | `fastq_pass/barcode01/*.fastq.gz` |
| **Join by file name** | one sample is split over sequencer lanes | `S1_S1_L001_R1_001.fastq.gz` … `S1_S1_L004_R1_001.fastq.gz` |

Options:

- **Look inside sub-folders too:** also finds files that are kept in their own folders (e.g. Illumina BaseSpace downloads).
  Works with every choice.
- **Include 'unclassified':** with *One folder per sample*, also use the `unclassified` folder as a sample (off by default).
- **Keep joined files:** keeps the joined files in `<output folder>/merged_fastq/` so you can use them again in the next
  step. Untick it to delete them when the run ends.
- **Show samples…** opens the list of samples found, with the number of files and size of each. There you can
  - untick a sample to leave it out,
  - type a new sample name, and
  - **Load sample sheet (CSV)** to rename many samples at once. The sheet has two columns: the original name
    (barcode, folder or file name) and the new name. A header row is allowed:

    ```
    barcode,sample
    barcode01,Flu_H3_01
    barcode02,Flu_H3_02
    ```

  Samples with very few reads compared with the others are flagged *"very few reads, check the run"*.

Sample names are made safe for file names (spaces and symbols become `_`).

### 2.4 NGS QC & Trimming

1. **FASTQ folder** and **Files per sample**: where the reads are (see 2.3).
2. **Output folder:** results go into a new dated sub-folder, e.g. `qc_2026_12_09_1030/`.
3. **Task:** *Quality check* or *Trim reads*. **Platform:** *Illumina* or *Nanopore*.
   The text under the choices says which program will run:

| Task | Illumina | Nanopore |
|---|---|---|
| Quality check | FastQC: one HTML report per FASTQ file | NanoStat (text summary) and NanoPlot (HTML report with plots), one folder per sample |
| Trim reads | fastp: adapters and low-quality bases; **R1 and R2 are trimmed together as pairs**, so they stay matched for mapping. Saves `trimmed_<file>` and a fastp HTML/JSON report | Porechop: removes adapters. Saves `trimmed_<file>` |

The trimmed files can go straight into a mapping tool (choose the QC output sub-folder as its FASTQ folder).

### 2.5 Read mapping: Nanopore, Illumina single-end, Illumina paired-end

1. **Reference FASTA:** the reference genome (`.fa`, `.fasta`, `.fna`). Its size is shown under the box.
2. **FASTQ folder** and **Files per sample** (see 2.3).
   The paired-end tool pairs R1 and R2 by the end of the file name: `_R1`/`_R2`, `_R1_001`/`_R2_001`, `_1`/`_2`, `.1`/`.2`.
   A sample with only R1 or only R2 is skipped with a warning in the log.
3. **Output folder** (right column): one SAM file per sample, named after the sample (`S1.sam`).

| Tool | minimap2 preset |
|---|---|
| Nanopore Mapping | `-ax map-ont` (long reads) |
| Illumina Single-End Mapping | `-ax sr` |
| Illumina Paired-End Mapping | `-ax sr` with R1 and R2 |

### 2.6 Alignment & Consensus

Choose what to run with the **Mode** buttons:

| Mode | Input folder holds | Does |
|---|---|---|
| **Alignment + consensus** | `.sam` files (from step 2) | SAM → sorted, indexed BAM → consensus FASTA |
| **Alignment only** | `.sam` files | SAM → sorted, indexed BAM (`<sample>_sorted.bam` and `.bai`) |
| **Consensus only** | `.bam` files | consensus FASTA from existing BAM files; unsorted BAM files are sorted first |

Consensus settings (iVar), not used in *Alignment only*:

| Setting | Default | Meaning |
|---|---|---|
| Minimum quality score | 20 | bases below this quality are not counted (`ivar consensus -q`) |
| Frequency threshold | 0.00 | 0 = most common base; higher values (e.g. 0.75) write an ambiguity code when no base reaches that share (`-t`) |
| Minimum depth | 10 | positions covered by fewer reads become `N` (`-m`) |

---

## 3. Example runs

**Influenza, Nanopore (MinKNOW run folder)**

1. *NGS QC & Trimming*: FASTQ folder = `.../fastq_pass`, Files per sample = **One folder per sample**,
   *Show samples…* → **Load sample sheet** to give barcodes their sample names. Task = Quality check, Platform = Nanopore → **Run**.
   Read the NanoPlot reports; untick failed samples next time.
2. *Nanopore Mapping*: Reference = your influenza reference, same FASTQ folder and Files-per-sample choice
   (or the `merged_fastq` folder from step 1 with *One file per sample*) → **Run**.
3. *Alignment & Consensus*: Mode = Alignment + consensus, Input folder = the SAM folder from step 2 → **Run**.
   One `<sample>.fasta` per sample.

**Illumina paired-end, split over lanes**

1. *NGS QC & Trimming*: Files per sample = **Join by file name**, tick *Look inside sub-folders too* if the files are in
   their own folders. Task = Trim reads, Platform = Illumina → **Run**.
2. *Illumina Paired-End Mapping*: FASTQ folder = the QC output sub-folder (`trim_.../`), One file per sample → **Run**.
3. *Alignment & Consensus* as above.

---

## 4. Output files

| Tool | Files |
|---|---|
| QC: FastQC | `qc_<date>/<file>_fastqc.html` |
| QC: Nanopore | `qc_<date>/<sample>/nanostat/<sample>_NanoStats.txt`, `qc_<date>/<sample>/nanoplot/NanoPlot-report.html` |
| Trim: Illumina | `trim_<date>/trimmed_<file>`, `<sample>_fastp.html`, `<sample>_fastp.json` |
| Trim: Nanopore | `trim_<date>/trimmed_<file>` |
| Mapping | `<sample>.sam`, `mapping_log.txt` or `minimap2_run.log` |
| Alignment | `<sample>_sorted.bam`, `<sample>_sorted.bam.bai`, `<sample>_process.log` |
| Consensus | `<sample>.fasta` (plus iVar's `<sample>.qual.txt`) |
| Files per sample | `merged_fastq/<sample>.fastq.gz` or `<sample>_R1.fastq.gz` / `_R2.fastq.gz` (when *Keep joined files* is on) |
| Every QC run | `process_log.txt` |

---

## 5. Troubleshooting

| Problem | What to do |
|---|---|
| Red line under the FASTQ folder: *No samples found with this layout* | Check the **Files per sample** choice; try *Look inside sub-folders too*; *Show samples…* lists what was found. |
| "R1 or R2 missing" in the log | The paired-end tool could not find both files of that sample. Check the file names end in `_R1`/`_R2` (or `_1`/`_2`). |
| Text too small or too big | **Aa** in the Launcher, or **Ctrl +** / **Ctrl −** in any window. |
| Letters look jagged (Linux/WSL with your own conda) | `conda install -c conda-forge "tk=*=xft_*" xorg-libxft` |
| Windows: the program does not open | Run *DMSc Tools - Repair* from the Start menu. Details: `wsl -d DMScTools cat /root/dmsc-tools.log` |
| macOS: the program does not open | See `~/Library/Logs/dmsc-tools.log`; check *Privacy & Security* (section 1). |
| A tool shows "Command not found" | That program is missing (red dot in the Launcher). Reinstall, or install it into your conda environment. |
| Disk filling up | Untick *Keep joined files*, and delete old `merged_fastq` folders. |

---

## 6. Install with conda

For users who already work with conda (Linux, WSL, macOS).

```bash
conda create -n dmsc_bi -c worawat300 -c conda-forge -c bioconda --override-channels \
    dmsc_bi_tools "tk=*=xft_*" xorg-libxft
conda activate dmsc_bi
dmsc-tools
```

On macOS leave out `"tk=*=xft_*" xorg-libxft`, and on M1–M4 Macs put `CONDA_SUBDIR=osx-64` in front of the command.
Commands: `dmsc-tools` (Launcher), `dmsc-qc`, `dmsc-map-nanopore`, `dmsc-map-illumina-se`, `dmsc-map-illumina-pe`, `dmsc-align`.

No conda yet? Install Miniconda first:

```bash
wget https://repo.anaconda.com/miniconda/Miniconda3-latest-Linux-x86_64.sh        # Linux / WSL
curl -O https://repo.anaconda.com/miniconda/Miniconda3-latest-MacOSX-x86_64.sh     # Mac, Intel
curl -O https://repo.anaconda.com/miniconda/Miniconda3-latest-MacOSX-arm64.sh      # Mac, Apple Silicon
bash Miniconda3-latest-*.sh
```

---

## 7. For developers

```bash
git clone https://github.com/worawat300/dmsc_bi_tools.git
cd dmsc_bi_tools
conda env create -f environment.yml
conda activate dmsc_bi
python main_launcher.py
```

Options: `DMSC_THEME=dark` or `light`; `DMSC_SCALE=1.25` forces a text size for that run.

```
main_launcher.py, tools/      the program (tools/dmsc_reads.py: finding and joining sample files)
environment.yml               conda environment (dmsc_bi)
installer/                    one-file installers (constructor): macOS .pkg, Linux .sh
installer/windows/            Windows installer: WSL engine + Inno Setup
conda_recipe/                 conda package dmsc_bi_tools (anaconda.org channel worawat300)
ci/                           tests run by GitHub Actions: every window, a full pipeline on simulated data, speed
.github/workflows/            builds, tests and publishes the installers when a release is published
```

Publishing a new version: [RELEASING.md](RELEASING.md). Changes: [CHANGELOG.md](CHANGELOG.md).
Bundled software and licenses: [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md).

---

## Contact

**Dr. Worawat Dangsagul, Ph.D.**
National Institute of Health, Department of Medical Sciences, Ministry of Public Health, Thailand ·
worawat.d@dmsc.mail.go.th
