"""
Build the one-file installer for this platform:  python installer/build.py <output dir>

  macOS  -> DMScTools-<version>-MacOSX-<arch>.pkg
  Linux  -> DMScTools-<version>-Linux-x86_64.sh   (also for WSL)

Copies the program files and fonts next to construct.yaml, fills in the template and runs `constructor`.
Needs: constructor (conda-forge). Internet is needed to download the fonts and conda packages.

On Apple Silicon, if some tool has no arm64 build on bioconda, the installer is built
for Intel (osx-64) instead; macOS runs it through Rosetta 2.
"""
import glob
import io
import os
import platform
import re
import shutil
import subprocess
import sys
import tempfile
import urllib.request
import zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)

APP_FILES = ["main_launcher.py"] + sorted(
    os.path.relpath(p, ROOT) for p in glob.glob(os.path.join(ROOT, "tools", "*.py")))
ICONS = ["dmsc.icns", "dmsc.ico", "dmsc-256.png", "dmsc-128.png", "dmsc-48.png"]

# ฟอนต์ตามแบบหน้าจอ (SIL Open Font License) ไม่มีก็ยังใช้งานได้
FONTS = [
    ("https://github.com/rsms/inter/releases/download/v4.1/Inter-4.1.zip",
     r"(^|/)Inter-(Regular|Medium|SemiBold|Bold)\.ttf$"),
    ("https://github.com/JetBrains/JetBrainsMono/releases/download/v2.304/JetBrainsMono-2.304.zip",
     r"(^|/)JetBrainsMono-(Regular|Medium|Bold)\.ttf$"),
]


def version():
    text = open(os.path.join(ROOT, "tools", "dmsc_common.py"), encoding="utf-8").read()
    return re.search(r'^VERSION = "v([^"]+)"', text, re.M).group(1)


def fetch_fonts(dest):
    os.makedirs(dest, exist_ok=True)
    got = []
    for url, pattern in FONTS:
        try:
            data = urllib.request.urlopen(url, timeout=120).read()
            with zipfile.ZipFile(io.BytesIO(data)) as z:
                for name in z.namelist():
                    if re.search(pattern, name) and "/variable/" not in name.lower():
                        out = os.path.join(dest, os.path.basename(name))
                        with open(out, "wb") as fh:
                            fh.write(z.read(name))
                        got.append(os.path.basename(name))
        except Exception as e:  # never fail the build for a font
            print(f"WARNING: font download failed ({url}): {e}", flush=True)
    return sorted(set(got))


def run_constructor(work, out, platform_arg=None):
    cmd = ["constructor", work, "--output-dir", out]
    if platform_arg:
        cmd += ["--platform", platform_arg]
    print("$", " ".join(cmd), flush=True)
    return subprocess.run(cmd).returncode


def main():
    out = os.path.abspath(sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, "dist"))
    os.makedirs(out, exist_ok=True)
    ver = version()

    with tempfile.TemporaryDirectory() as work:
        extra = []
        for rel in APP_FILES:                                   # program files
            dst = os.path.join(work, "app", rel)
            os.makedirs(os.path.dirname(dst), exist_ok=True)
            shutil.copy(os.path.join(ROOT, rel), dst)
            extra.append((f"app/{rel}", f"share/dmsc_bi_tools/{rel}"))
        for name in ICONS:                                      # icons for shortcuts
            shutil.copy(os.path.join(HERE, "icons", name), os.path.join(work, name))
            extra.append((name, f"share/dmsc_bi_tools/icons/{name}"))
        for name in fetch_fonts(os.path.join(work, "fonts")):  # fonts
            extra.append((f"fonts/{name}", f"fonts/{name}"))

        shutil.copy(os.path.join(HERE, "post_install.sh"), work)
        with open(os.path.join(work, "NOTICE.txt"), "w", encoding="utf-8") as fh:
            fh.write(f"DMSc Bioinformatics Tools {ver}\n\n")
            fh.write(open(os.path.join(ROOT, "THIRD_PARTY_NOTICES.md"), encoding="utf-8").read())

        lines = "\n".join(f'  - "{src}": "{dst}"' for src, dst in extra)
        tpl = open(os.path.join(HERE, "construct.yaml.in"), encoding="utf-8").read()
        with open(os.path.join(work, "construct.yaml"), "w", encoding="utf-8") as fh:
            fh.write(tpl.replace("@VERSION@", ver).replace("@EXTRA_FILES@", lines))
        print(open(os.path.join(work, "construct.yaml"), encoding="utf-8").read(), flush=True)

        rc = run_constructor(work, out)
        if rc != 0 and sys.platform == "darwin" and platform.machine() == "arm64":
            print("\nNative arm64 build failed (a tool may have no arm64 build on bioconda).\n"
                  "Building for Intel (osx-64) instead; it runs on Apple Silicon through Rosetta 2.\n",
                  flush=True)
            rc = run_constructor(work, out, "osx-64")
        if rc != 0:
            sys.exit(rc)

    for f in sorted(os.listdir(out)):
        print(f"{f}\t{os.path.getsize(os.path.join(out, f)) / 1e6:.0f} MB")


if __name__ == "__main__":
    main()
