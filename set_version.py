#!/usr/bin/env python3
"""
เปลี่ยนเลขเวอร์ชันของ DMSc Tools ทุกจุดในคำสั่งเดียว
ใช้งาน:  python set_version.py 1.1
"""
import os
import re
import sys

ROOT = os.path.dirname(os.path.abspath(__file__))
V = r"\d+(?:\.\d+)+"

# (ไฟล์, [(pattern, template)])  template ใช้ {v} แทนเลขเวอร์ชันใหม่
TARGETS = [
    # ตัวติดตั้งทุกแบบอ่านเลขเวอร์ชันจากไฟล์นี้
    ("tools/dmsc_common.py", [
        (rf'^VERSION = "v{V}"', 'VERSION = "v{v}"'),
    ]),
    # download links in README (sizes are updated by hand)
    ("README.md", [
        (rf"releases/download/v{V}/DMScTools-{V}-", "releases/download/v{v}/DMScTools-{v}-"),
        (rf"DMScTools-{V}-Windows", "DMScTools-{v}-Windows"),
        (rf"DMScTools-{V}-MacOSX", "DMScTools-{v}-MacOSX"),
        (rf"DMScTools-{V}-Linux", "DMScTools-{v}-Linux"),
        (rf"File \(version {V}\)", "File (version {v})"),
    ]),
    ("README.th.md", [
        (rf"releases/download/v{V}/DMScTools-{V}-", "releases/download/v{v}/DMScTools-{v}-"),
        (rf"DMScTools-{V}-Windows", "DMScTools-{v}-Windows"),
        (rf"DMScTools-{V}-MacOSX", "DMScTools-{v}-MacOSX"),
        (rf"DMScTools-{V}-Linux", "DMScTools-{v}-Linux"),
        (rf"ไฟล์ \(เวอร์ชัน {V}\)", "ไฟล์ (เวอร์ชัน {v})"),
    ]),
    ("conda_recipe/recipe/meta.yaml", [
        (rf'^\{{% set version = "{V}" %\}}', '{{% set version = "{v}" %}}'),
    ]),
]


def update(path, rules, version):
    full = os.path.join(ROOT, path)
    if not os.path.exists(full):
        return "skipped (not found)"
    with open(full, "rb") as f:
        raw = f.read()
    bom = raw.startswith(b"\xef\xbb\xbf")
    # newline="" แบบ manual: เก็บ CRLF ไว้ตามเดิม
    text = raw.decode("utf-8-sig")
    total = 0
    for pattern, template in rules:
        repl = template.format(v=version)
        text, n = re.subn(pattern, lambda m: repl, text, flags=re.MULTILINE)
        total += n
    if total == 0:
        return "no version found"
    with open(full, "wb") as f:
        f.write((b"\xef\xbb\xbf" if bom else b"") + text.encode("utf-8"))
    return f"updated ({total})"


def main():
    if len(sys.argv) != 2 or not re.fullmatch(V, sys.argv[1].lstrip("vV")):
        print("Usage: python set_version.py 1.1")
        sys.exit(1)
    version = sys.argv[1].lstrip("vV")
    print(f"Setting version to {version}\n")
    for path, rules in TARGETS:
        print(f"  {path:35s} {update(path, rules, version)}")


if __name__ == "__main__":
    main()
