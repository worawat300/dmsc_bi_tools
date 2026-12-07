# ออกเวอร์ชันใหม่ของ DMSc Tools

ทุกอย่างทำบน GitHub Actions ไม่ต้องมีเครื่อง Mac หรือติดตั้ง Inno Setup เอง

## ขั้นตอน

1. แก้โค้ดใน `main_launcher.py` / `tools/`
2. เพิ่มหัวข้อ `## v1.2` และรายการที่เปลี่ยนใน `CHANGELOG.md` (ข้อความนี้จะขึ้นในหน้า Release)
3. ตั้งเลขเวอร์ชันแล้ว commit และสร้าง tag:

```bash
python set_version.py 1.2
git add -A
git commit -m "v1.2"
git tag v1.2
git push origin main v1.2
```

GitHub Actions จะทำงาน 3 ชุดพร้อมกัน (ประมาณ 30–60 นาที):

| Workflow | ทำอะไร | ไฟล์ที่ได้ในหน้า Release |
|---|---|---|
| **Installers** | build ตัวติดตั้งแบบรวมทุกอย่างด้วย constructor, ติดตั้งจริงบนเครื่องทดสอบ, เปิดทุกหน้าต่าง, รัน pipeline ทดสอบ | `.pkg` (macOS ใช้ได้ทั้ง Intel และ Apple Silicon), `.sh` (Linux/WSL) |
| **Windows installer** | build ระบบ Linux ขนาดเล็ก (WSL engine) ที่มีโปรแกรมครบ แล้วห่อด้วย Inno Setup, ติดตั้งแบบเงียบเพื่อทดสอบ | `-Windows-x64-Setup.exe` |
| **conda package** | build และทดสอบแพ็กเกจ `dmsc_bi_tools` อัปโหลดขึ้น anaconda.org ถ้าตั้ง `ANACONDA_TOKEN` ไว้ | (ไม่อยู่ในหน้า Release) |

ทุกครั้งที่ push ขึ้น `main` workflow **Check** จะตรวจ syntax และเลขเวอร์ชันภายในไม่ถึงนาที
และ Installers / Windows จะ build ทดสอบเมื่อแก้ไฟล์ที่เกี่ยวข้อง (ไม่สร้าง Release)

## การทดสอบที่รันทุกครั้ง

- `ci/gui_smoke.py` เปิดทุกหน้าต่างด้วย CustomTkinter จริง (Launcher ทั้งโหมดสว่างและมืด, เครื่องมือทั้ง 5 ตัว, ทุกโหมด)
- `ci/launch_check.py` เปิดโปรแกรมผ่านคำสั่งที่ติดตั้งไว้ แล้วเช็กว่ายังทำงานอยู่
- `ci/pipeline_test.py` สร้างข้อมูลจำลอง (reference 3 kb, reads Illumina SE/PE และ Nanopore)
  แล้วรันทุกขั้น: QC, trim, mapping 3 แบบ, alignment/consensus 3 โหมด และเทียบ consensus กับ reference

## ทดลอง build โดยไม่สร้าง Release

แท็บ **Actions** > เลือก workflow > **Run workflow** ไฟล์ที่ได้อยู่ท้ายหน้าผลการรัน หัวข้อ Artifacts

## Secrets (ไม่บังคับ)

Settings > Secrets and variables > Actions > New repository secret

| Secret | ผล |
|---|---|
| `ANACONDA_TOKEN` | อัปโหลดแพ็กเกจขึ้น anaconda.org channel worawat300 ให้อัตโนมัติ (สร้างที่ anaconda.org > Settings > Access, สิทธิ์ api:write) |

## หมายเหตุ

- repository นี้เป็น Public: GitHub Actions ใช้ได้ไม่จำกัด ทุกคนเห็นโค้ดและดาวน์โหลดตัวติดตั้งได้
- `.gitignore` กันไฟล์ FASTQ / SAM / BAM ไว้แล้ว ก่อน commit ให้ตรวจ `git status` ว่าไม่มีข้อมูลตัวอย่างปน
- Mac: Porechop ไม่มีเวอร์ชัน Apple Silicon บน bioconda จึงมีตัวติดตั้ง .pkg แบบ Intel ตัวเดียว
  ใช้ได้ทุก Mac (ชิป M ทำงานผ่าน Rosetta 2) และทดสอบติดตั้งบนเครื่อง Apple Silicon ทุกครั้ง
