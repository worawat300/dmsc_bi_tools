# DMSc Bioinformatics Tools (DMSc_BI)

Point-and-click desktop tools for viral and bacterial NGS data from Illumina and Oxford Nanopore sequencers:

| Step | Tool | Uses |
|---|---|---|
| 1. Quality control | NGS QC & Trimming | FastQC, NanoStat, NanoPlot, fastp, Porechop |
| 2. Read mapping | Nanopore, Illumina single-end, Illumina paired-end | minimap2 |
| 3. Consensus | Alignment & Consensus (SAM → sorted BAM → consensus FASTA) | samtools, iVar |

[![Check](https://github.com/worawat300/dmsc_bi_tools/actions/workflows/check.yml/badge.svg)](https://github.com/worawat300/dmsc_bi_tools/actions/workflows/check.yml)
[![Installers](https://github.com/worawat300/dmsc_bi_tools/actions/workflows/installers.yml/badge.svg)](https://github.com/worawat300/dmsc_bi_tools/actions/workflows/installers.yml)
[![Windows installer](https://github.com/worawat300/dmsc_bi_tools/actions/workflows/windows.yml/badge.svg)](https://github.com/worawat300/dmsc_bi_tools/actions/workflows/windows.yml)

---

## 1. Install (recommended): one-file installers

Download the installer for your computer from the
**[Releases page](https://github.com/worawat300/dmsc_bi_tools/releases/latest)**.
Each installer contains Python and every tool listed above: no conda, no internet connection and
no administrator password are needed during installation.

| Computer | File | How |
|---|---|---|
| **Windows 10 (21H2+) / 11** | [⬇ DMScTools-1.1-Windows-x64-Setup.exe](https://github.com/worawat300/dmsc_bi_tools/releases/download/v1.1/DMScTools-1.1-Windows-x64-Setup.exe) (616 MB) | Double-click. Needs WSL turned on (see below). |
| **macOS (Intel and Apple Silicon)** | [⬇ DMScTools-1.1-MacOSX-x86_64.pkg](https://github.com/worawat300/dmsc_bi_tools/releases/download/v1.1/DMScTools-1.1-MacOSX-x86_64.pkg) (414 MB) | Double-click, choose *Install for me only*. On M1–M4 Macs it runs through Rosetta 2, which macOS offers to install. |
| **Linux / WSL** | [⬇ DMScTools-1.1-Linux-x86_64.sh](https://github.com/worawat300/dmsc_bi_tools/releases/download/v1.1/DMScTools-1.1-Linux-x86_64.sh) (489 MB) | `bash DMScTools-1.1-Linux-x86_64.sh` |

Click a file name to download it. Older versions and release notes: [all releases](https://github.com/worawat300/dmsc_bi_tools/releases).

Then open **DMSc Tools** from the Start menu (Windows), Applications in your home folder or Launchpad (macOS),
or your applications menu (Linux). From a terminal: `~/DMScTools/bin/dmsc-tools` (Linux).

**Windows:** the tools run in a small Linux system (WSL) that the installer sets up by itself.
If WSL is not turned on yet, run this once in an *administrator* PowerShell and restart:

```powershell
wsl --install --no-distribution
```

Then run the installer again, or *DMSc Tools - Repair* from the Start menu.

**macOS:** the installers are not signed by Apple yet. If macOS blocks the first start, open
*System Settings › Privacy & Security* and click *Open Anyway*.

---

## 2. Install with conda (for users who already use conda)

### 2.1 Install Miniconda (skip if you have conda)

* **Linux / Windows (WSL), x86_64**
  ```bash
  wget https://repo.anaconda.com/miniconda/Miniconda3-latest-Linux-x86_64.sh
  ```
* **macOS, Intel**
  ```bash
  curl -O https://repo.anaconda.com/miniconda/Miniconda3-latest-MacOSX-x86_64.sh
  ```
* **macOS, Apple Silicon**
  ```bash
  curl -O https://repo.anaconda.com/miniconda/Miniconda3-latest-MacOSX-arm64.sh
  ```

Run it with `bash <installer file>`, accept the license, answer `yes` to `conda init`,
then close and reopen the terminal.

### 2.2 Create the environment and install the package

```bash
wget https://raw.githubusercontent.com/worawat300/dmsc_bi_tools/main/environment.yml
conda env create -f environment.yml
conda activate dmsc_bi
conda install -c worawat300 dmsc_bi_tools
dmsc-tools
```

(On macOS use `curl -O` instead of `wget`, and in `environment.yml` replace the `tk ... xft` line with `- tk>=8.6.13,<9`.)

### 2.3 Run from source (developers)

```bash
git clone https://github.com/worawat300/dmsc_bi_tools.git
cd dmsc_bi_tools
conda env create -f environment.yml
conda activate dmsc_bi
python main_launcher.py
```

Options: `DMSC_THEME=dark` or `light` forces a colour mode; `DMSC_SCALE=1.25` enlarges every window.

---

## Troubleshooting

* **Letters look jagged on Linux/WSL:** install the anti-aliased Tk build:
  `conda install -c conda-forge "tk=*=xft_*"`
* **Windows: the program does not open:** run *DMSc Tools - Repair* from the Start menu;
  details are in `wsl -d DMScTools cat /root/dmsc-tools.log`.
* **macOS: the program does not open:** see `~/Library/Logs/dmsc-tools.log`.
* **conda environment creation fails:** update conda (`conda update -n base -c conda-forge conda`) and try again.

---

## Repository layout

```
main_launcher.py, tools/      the program
environment.yml               conda environment (dmsc_bi)
installer/                    one-file installers (constructor): macOS .pkg, Linux .sh
installer/windows/            Windows installer: WSL engine + Inno Setup
conda_recipe/                 conda package dmsc_bi_tools (anaconda.org channel worawat300)
ci/                           tests run by GitHub Actions on every build
.github/workflows/            builds and publishes the installers when a version tag is pushed
```

How to publish a new version: see [RELEASING.md](RELEASING.md). Changes: [CHANGELOG.md](CHANGELOG.md).
Bundled software and licenses: [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md).

---

## Contributing

* **Dr. Worawat Dangsagul**
* National Institute of Health, Department of Medical Sciences, Ministry of Public Health, Thailand
* e-mail: worawat.d@dmsc.mail.go.th
