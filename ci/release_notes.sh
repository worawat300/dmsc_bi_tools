#!/bin/bash
# Release notes for a tag: its section in CHANGELOG.md plus download instructions.
# Usage: bash ci/release_notes.sh v1.2
TAG="${1:?usage: release_notes.sh <tag>}"
awk -v h="## $TAG" '$0==h{f=1;next} /^## /{f=0} f' CHANGELOG.md
cat << 'TXT'

### ดาวน์โหลด / Download

| ระบบ | ไฟล์ | วิธีติดตั้ง |
|---|---|---|
| Windows 10 (21H2+) / 11 | `DMScTools-*-Windows-x64-Setup.exe` | ดับเบิลคลิก ต้องเปิด WSL ไว้ก่อน (ดู README) |
| macOS Apple Silicon (M1–M4) | `DMScTools-*-MacOSX-arm64.pkg` | ดับเบิลคลิก เลือก Install for me only |
| macOS Intel | `DMScTools-*-MacOSX-x86_64.pkg` | ดับเบิลคลิก เลือก Install for me only |
| Linux / WSL | `DMScTools-*-Linux-x86_64.sh` | `bash DMScTools-*-Linux-x86_64.sh` |

ตัวติดตั้งรวม Python และเครื่องมือทั้งหมด (FastQC, NanoStat, NanoPlot, fastp, Porechop, minimap2, samtools, iVar)
ไม่ต้องติดตั้ง conda และไม่ต้องใช้อินเทอร์เน็ตตอนติดตั้ง
TXT
