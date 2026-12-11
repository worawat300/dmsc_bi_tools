# DMSc Bioinformatics Tools (DMSc_BI)

[English](README.md) · **ภาษาไทย**

ชุดโปรแกรมแบบหน้าต่างสำหรับวิเคราะห์ข้อมูล NGS ของไวรัสและแบคทีเรีย จากเครื่อง Illumina และ Oxford Nanopore
ไม่ต้องพิมพ์คำสั่ง: เลือกโฟลเดอร์ กด **Run** แล้วดูความคืบหน้าในหน้าต่างได้เลย

| ขั้นตอน | เครื่องมือ | โปรแกรมที่ใช้ |
|---|---|---|
| 1. ตรวจคุณภาพ | NGS QC & Trimming | FastQC, NanoStat, NanoPlot, fastp, Porechop |
| 2. Mapping | Nanopore · Illumina single-end · Illumina paired-end | minimap2 |
| 3. Consensus | Alignment & Consensus (SAM → sorted BAM → consensus FASTA) | samtools, iVar |

[![Check](https://github.com/worawat300/dmsc_bi_tools/actions/workflows/check.yml/badge.svg)](https://github.com/worawat300/dmsc_bi_tools/actions/workflows/check.yml)
[![Installers](https://github.com/worawat300/dmsc_bi_tools/actions/workflows/installers.yml/badge.svg)](https://github.com/worawat300/dmsc_bi_tools/actions/workflows/installers.yml)
[![Windows installer](https://github.com/worawat300/dmsc_bi_tools/actions/workflows/windows.yml/badge.svg)](https://github.com/worawat300/dmsc_bi_tools/actions/workflows/windows.yml)

**สารบัญ:** [ติดตั้ง](#install) · [วิธีใช้โปรแกรม](#usage) · [ตัวอย่างการใช้งาน](#examples) ·
[ไฟล์ผลลัพธ์](#outputs) · [แก้ปัญหา](#troubleshooting) · [ติดตั้งด้วย conda](#conda) ·
[สำหรับผู้พัฒนา](#developers)

---

<a id="install"></a>

## 1. ติดตั้ง

ดาวน์โหลดตัวติดตั้งให้ตรงกับเครื่อง ตัวติดตั้งมี Python และโปรแกรมทั้งหมดในตารางข้างบนครบในไฟล์เดียว
ไม่ต้องติดตั้ง conda ไม่ต้องใช้อินเทอร์เน็ตตอนติดตั้ง และไม่ต้องใช้รหัสผ่านผู้ดูแลระบบ

| เครื่อง | ไฟล์ (เวอร์ชัน 1.3) | วิธีติดตั้ง |
|---|---|---|
| **Windows 10 (21H2 ขึ้นไป) / 11** | [⬇ DMScTools-1.3-Windows-x64-Setup.exe](https://github.com/worawat300/dmsc_bi_tools/releases/download/v1.3/DMScTools-1.3-Windows-x64-Setup.exe) (616 MB) | ดับเบิลคลิก ต้องเปิด WSL ไว้ก่อน (ดูด้านล่าง) |
| **macOS (Intel และ Apple Silicon)** | [⬇ DMScTools-1.3-MacOSX-x86_64.pkg](https://github.com/worawat300/dmsc_bi_tools/releases/download/v1.3/DMScTools-1.3-MacOSX-x86_64.pkg) (414 MB) | ดับเบิลคลิก เลือก *Install for me only* Mac ชิป M1–M4 ทำงานผ่าน Rosetta 2 ซึ่ง macOS จะเสนอให้ติดตั้งเอง |
| **Linux / WSL** | [⬇ DMScTools-1.3-Linux-x86_64.sh](https://github.com/worawat300/dmsc_bi_tools/releases/download/v1.3/DMScTools-1.3-Linux-x86_64.sh) (489 MB) | `bash DMScTools-1.3-Linux-x86_64.sh` |

คลิกที่ชื่อไฟล์เพื่อดาวน์โหลด ดูรายละเอียดแต่ละเวอร์ชันและเวอร์ชันเก่าได้ที่ [หน้า Releases](https://github.com/worawat300/dmsc_bi_tools/releases)
การอัปเดต: ติดตั้งเวอร์ชันใหม่ทับเวอร์ชันเดิมได้เลย

**Windows:** โปรแกรมทำงานในระบบ Linux ขนาดเล็ก (WSL) ที่ตัวติดตั้งตั้งค่าให้เอง
ถ้าเครื่องยังไม่เปิด WSL ให้รันคำสั่งนี้ครั้งเดียวใน PowerShell แบบ *Run as administrator* แล้วรีสตาร์ทเครื่อง

```powershell
wsl --install --no-distribution
```

จากนั้นรันตัวติดตั้งอีกครั้ง หรือเลือก *DMSc Tools - Repair* จาก Start menu

**macOS:** ตัวติดตั้งยังไม่ได้ลงนามกับ Apple ถ้า macOS ไม่ยอมเปิดในครั้งแรก
ให้ไปที่ *System Settings › Privacy & Security* แล้วกด *Open Anyway*

**เปิดโปรแกรม:** เลือก *DMSc Tools* จาก Start menu (Windows), จากโฟลเดอร์ *Applications* ในโฟลเดอร์ผู้ใช้หรือ Launchpad (macOS)
หรือจากเมนูโปรแกรม (Linux) ถ้าใช้ terminal บน Linux: `~/DMScTools/bin/dmsc-tools`

---

<a id="usage"></a>

## 2. วิธีใช้โปรแกรม

### 2.1 หน้า Launcher

หน้า Launcher เรียงขั้นตอนการทำงานจากซ้ายไปขวา กด **Open** ที่เครื่องมือเพื่อเปิดในหน้าต่างของตัวเอง
เปิดหลายเครื่องมือพร้อมกันได้

| ส่วนของหน้าต่าง | ใช้ทำอะไร |
|---|---|
| **Aa 115%** (มุมขวาบน) | ขนาดตัวอักษรของทุกหน้าต่าง: Normal 100%, **Large 115% (ค่าเริ่มต้น)**, Larger 125%, Largest 150% โปรแกรมจำค่าไว้ใช้ครั้งต่อไป ในทุกหน้าต่างกด **Ctrl +** / **Ctrl −** เพื่อปรับ และ **Ctrl 0** เพื่อกลับค่าเริ่มต้น (บน Mac ใช้ ⌘) ถ้าจอเล็กเกินขนาดที่เลือก หน้าต่างจะใช้ขนาดใหญ่ที่สุดที่พอดีจอ |
| สวิตช์ **Dark** | สลับโหมดสว่าง/มืด เครื่องมือที่เปิดหลังจากนั้นใช้โหมดเดียวกัน |
| **Environment** (ด้านล่าง) | จุดสีเขียว = พบโปรแกรม, สีแดง = ไม่พบ |
| **About** (มุมขวาบน หรือกด **F1**) | เวอร์ชันโปรแกรม ผู้พัฒนา รุ่นของโปรแกรมที่รวมไว้ และปุ่ม *Copy version info* สำหรับแนบเวลาแจ้งปัญหา มีในทุกหน้าต่างเครื่องมือด้วย |

### 2.2 ส่วนที่มีในทุกหน้าต่างเครื่องมือ

- **ช่องโฟลเดอร์:** พิมพ์ path หรือกด **Browse** บรรทัดใต้ช่องจะบอกทันทีว่าพบอะไร (สีเขียว) หรือมีปัญหาอะไร (สีแดง)
  จึงตรวจได้ก่อนกด Run
- **Threads:** จำนวน CPU threads ที่ใช้ ค่าเริ่มต้นคือทั้งหมด
- **Samples at once:** จำนวนตัวอย่างที่รันพร้อมกัน (ค่าเริ่มต้นสูงสุด 4) threads จะแบ่งกันระหว่างตัวอย่างที่รันพร้อมกัน
  เช่น 8 threads รันพร้อมกัน 4 ตัวอย่าง จะได้ตัวอย่างละ 2 threads การรันพร้อมกันเร็วขึ้นราว 2 เท่าบนเครื่องทั่วไป
  ตั้งเป็น **1** ถ้าต้องการรันทีละตัวอย่าง
- **Run** เริ่มทำงาน, **Stop** หยุดทุกงานที่กำลังรัน, **Open output folder** เปิดโฟลเดอร์ผลลัพธ์
- **แถบความคืบหน้า** บอกว่ากำลังทำตัวอย่างไหน และเสร็จไปกี่ตัวอย่างแล้ว
- **Log** แสดงคำสั่งและข้อความจากแต่ละโปรแกรม: สีเขียว = เสร็จ, สีเหลือง = คำเตือน, สีแดง = ผิดพลาด
  log เดียวกันถูกบันทึกเป็นไฟล์ข้อความไว้ในโฟลเดอร์ผลลัพธ์ด้วย

### 2.3 Files per sample: การจัดไฟล์ต่อตัวอย่าง (QC และเครื่องมือ mapping ทั้ง 3 ตัว)

ใต้ช่อง **FASTQ folder** เลือกได้ว่าโปรแกรมจะหาไฟล์ของแต่ละตัวอย่างอย่างไร
ถ้าตัวอย่างหนึ่งมีหลายไฟล์ โปรแกรมจะ **รวมเป็นไฟล์เดียวก่อนวิเคราะห์**
ไฟล์ `.fastq.gz` ต่อกันได้เลยโดยไม่ต้องแตกไฟล์ จึงเร็วและ reads ไม่เปลี่ยน ไฟล์ต้นฉบับถูกอ่านเท่านั้น ไม่ถูกแก้ไข

| ตัวเลือก | ใช้เมื่อ | ตัวอย่าง |
|---|---|---|
| **One file per sample** (ค่าเริ่มต้น) | ตัวอย่างละ 1 ไฟล์ หรือ 1 คู่ R1/R2 อยู่แล้ว | `S1_R1.fastq.gz`, `S1_R2.fastq.gz` |
| **One folder per sample** | ตัวอย่างละ 1 โฟลเดอร์ที่มีหลายไฟล์ แบบที่ MinKNOW สร้าง | `fastq_pass/barcode01/*.fastq.gz` |
| **Join by file name** | ตัวอย่างเดียวถูกแยกเป็นหลาย lane | `S1_S1_L001_R1_001.fastq.gz` … `S1_S1_L004_R1_001.fastq.gz` |

ตัวเลือกเพิ่มเติม:

- **Look inside sub-folders too:** ค้นไฟล์ที่อยู่ในโฟลเดอร์ย่อยด้วย เช่นไฟล์ที่ดาวน์โหลดจาก Illumina BaseSpace ซึ่งแต่ละไฟล์อยู่คนละโฟลเดอร์
  ใช้ได้กับทุกตัวเลือก
- **Include 'unclassified':** เมื่อเลือก *One folder per sample* ให้นับโฟลเดอร์ `unclassified` เป็นตัวอย่างหนึ่งด้วย (ค่าเริ่มต้นไม่นับ)
- **Keep joined files:** เก็บไฟล์ที่รวมแล้วไว้ใน `<โฟลเดอร์ผลลัพธ์>/merged_fastq/` เพื่อใช้ในขั้นต่อไป
  ถ้าเอาติ๊กออก ไฟล์ที่รวมจะถูกลบเมื่อรันเสร็จ
- **Show samples…** เปิดรายชื่อตัวอย่างที่พบ พร้อมจำนวนไฟล์และขนาด ในหน้าต่างนี้
  - เอาติ๊กออกเพื่อไม่ใช้ตัวอย่างนั้น
  - พิมพ์ชื่อตัวอย่างใหม่ได้
  - **Load sample sheet (CSV)** เพื่อเปลี่ยนชื่อหลายตัวอย่างพร้อมกัน ไฟล์มี 2 คอลัมน์: ชื่อเดิม (barcode, ชื่อโฟลเดอร์ หรือชื่อไฟล์)
    และชื่อใหม่ มีบรรทัดหัวตารางได้

    ```
    barcode,sample
    barcode01,Flu_H3_01
    barcode02,Flu_H3_02
    ```

  ตัวอย่างที่มี reads น้อยผิดปกติเมื่อเทียบกับตัวอื่นจะถูกเตือนว่า *"very few reads, check the run"*

ชื่อตัวอย่างจะถูกปรับให้ใช้เป็นชื่อไฟล์ได้ (ช่องว่างและสัญลักษณ์เปลี่ยนเป็น `_`)

### 2.4 NGS QC & Trimming

1. **FASTQ folder** และ **Files per sample**: ตำแหน่งของ reads (ดูข้อ 2.3)
2. **Output folder:** ผลลัพธ์อยู่ในโฟลเดอร์ย่อยใหม่ที่มีวันเวลากำกับ เช่น `qc_2026_12_09_1030/`
3. **Task:** *Quality check* หรือ *Trim reads* และ **Platform:** *Illumina* หรือ *Nanopore*
   ข้อความใต้ตัวเลือกจะบอกว่าจะรันโปรแกรมอะไร

| Task | Illumina | Nanopore |
|---|---|---|
| Quality check | FastQC: รายงาน HTML หนึ่งไฟล์ต่อหนึ่งไฟล์ FASTQ | NanoStat (สรุปเป็นข้อความ) และ NanoPlot (รายงาน HTML พร้อมกราฟ) แยกโฟลเดอร์ตามตัวอย่าง |
| Trim reads | fastp: ตัด adapter และเบสคุณภาพต่ำ **R1 และ R2 ถูกตัดพร้อมกันเป็นคู่** reads จึงยังจับคู่กันถูกต้องสำหรับ mapping ได้ไฟล์ `trimmed_<ชื่อไฟล์>` และรายงาน fastp (HTML/JSON) | Porechop: ตัด adapter ได้ไฟล์ `trimmed_<ชื่อไฟล์>` |

ไฟล์ที่ trim แล้วใช้ต่อในเครื่องมือ mapping ได้ทันที โดยเลือกโฟลเดอร์ผลลัพธ์ของ QC เป็น FASTQ folder

### 2.5 Mapping: Nanopore, Illumina single-end, Illumina paired-end

1. **Reference FASTA:** จีโนมอ้างอิง (`.fa`, `.fasta`, `.fna`) ขนาดไฟล์แสดงใต้ช่อง
2. **FASTQ folder** และ **Files per sample** (ดูข้อ 2.3)
   เครื่องมือ paired-end จับคู่ R1 กับ R2 จากท้ายชื่อไฟล์: `_R1`/`_R2`, `_R1_001`/`_R2_001`, `_1`/`_2`, `.1`/`.2`
   ตัวอย่างที่มีแค่ R1 หรือแค่ R2 จะถูกข้าม พร้อมคำเตือนใน log
3. **Output folder** (คอลัมน์ขวา): ได้ไฟล์ SAM หนึ่งไฟล์ต่อตัวอย่าง ตั้งชื่อตามตัวอย่าง (`S1.sam`)

| เครื่องมือ | ค่าที่ใช้กับ minimap2 |
|---|---|
| Nanopore Mapping | `-ax map-ont` (long reads) |
| Illumina Single-End Mapping | `-ax sr` |
| Illumina Paired-End Mapping | `-ax sr` ใช้ R1 และ R2 |

### 2.6 Alignment & Consensus

เลือกงานที่ต้องการด้วยปุ่ม **Mode**:

| Mode | ไฟล์ใน Input folder | ทำอะไร |
|---|---|---|
| **Alignment + consensus** | ไฟล์ `.sam` (จากขั้นที่ 2) | SAM → BAM ที่เรียงและทำ index แล้ว → consensus FASTA |
| **Alignment only** | ไฟล์ `.sam` | SAM → BAM ที่เรียงและทำ index แล้ว (`<ตัวอย่าง>_sorted.bam` และ `.bai`) |
| **Consensus only** | ไฟล์ `.bam` | สร้าง consensus FASTA จาก BAM ที่มีอยู่ ถ้า BAM ยังไม่เรียง โปรแกรมจะเรียงให้ก่อน |

ค่าตั้งของ consensus (iVar) ไม่ใช้ในโหมด *Alignment only*:

| ค่าตั้ง | ค่าเริ่มต้น | ความหมาย |
|---|---|---|
| Minimum quality score | 20 | เบสที่คุณภาพต่ำกว่านี้ไม่ถูกนับ (`ivar consensus -q`) |
| Frequency threshold | 0.00 | 0 = ใช้เบสที่พบมากที่สุด ค่าสูงขึ้น (เช่น 0.75) จะใส่รหัสเบสกำกวมเมื่อไม่มีเบสใดถึงสัดส่วนนั้น (`-t`) |
| Minimum depth | 10 | ตำแหน่งที่มี reads น้อยกว่านี้จะเป็น `N` (`-m`) |

---

<a id="examples"></a>

## 3. ตัวอย่างการใช้งาน

**ไข้หวัดใหญ่ Nanopore (โฟลเดอร์ run ของ MinKNOW)**

1. *NGS QC & Trimming*: FASTQ folder = `.../fastq_pass`, Files per sample = **One folder per sample**
   กด *Show samples…* → **Load sample sheet** เพื่อตั้งชื่อตัวอย่างแทน barcode, Task = Quality check, Platform = Nanopore → **Run**
   อ่านรายงาน NanoPlot แล้วเอาติ๊กตัวอย่างที่ไม่ผ่านออกในขั้นถัดไป
2. *Nanopore Mapping*: Reference = จีโนมอ้างอิงไข้หวัดใหญ่, ใช้ FASTQ folder และ Files per sample แบบเดิม
   (หรือใช้โฟลเดอร์ `merged_fastq` จากขั้นที่ 1 กับ *One file per sample*) → **Run**
3. *Alignment & Consensus*: Mode = Alignment + consensus, Input folder = โฟลเดอร์ SAM จากขั้นที่ 2 → **Run**
   ได้ `<ตัวอย่าง>.fasta` ตัวอย่างละหนึ่งไฟล์

**Illumina paired-end ที่แยกหลาย lane**

1. *NGS QC & Trimming*: Files per sample = **Join by file name** ถ้าไฟล์อยู่ในโฟลเดอร์ย่อยให้ติ๊ก *Look inside sub-folders too*
   Task = Trim reads, Platform = Illumina → **Run**
2. *Illumina Paired-End Mapping*: FASTQ folder = โฟลเดอร์ผลลัพธ์ของ QC (`trim_.../`), One file per sample → **Run**
3. *Alignment & Consensus* เหมือนตัวอย่างแรก

---

<a id="outputs"></a>

## 4. ไฟล์ผลลัพธ์

| เครื่องมือ | ไฟล์ |
|---|---|
| QC: FastQC | `qc_<วันที่>/<ชื่อไฟล์>_fastqc.html` |
| QC: Nanopore | `qc_<วันที่>/<ตัวอย่าง>/nanostat/<ตัวอย่าง>_NanoStats.txt`, `qc_<วันที่>/<ตัวอย่าง>/nanoplot/NanoPlot-report.html` |
| Trim: Illumina | `trim_<วันที่>/trimmed_<ชื่อไฟล์>`, `<ตัวอย่าง>_fastp.html`, `<ตัวอย่าง>_fastp.json` |
| Trim: Nanopore | `trim_<วันที่>/trimmed_<ชื่อไฟล์>` |
| Mapping | `<ตัวอย่าง>.sam`, `mapping_log.txt` หรือ `minimap2_run.log` |
| Alignment | `<ตัวอย่าง>_sorted.bam`, `<ตัวอย่าง>_sorted.bam.bai`, `<ตัวอย่าง>_process.log` |
| Consensus | `<ตัวอย่าง>.fasta` (และ `<ตัวอย่าง>.qual.txt` จาก iVar) |
| Files per sample | `merged_fastq/<ตัวอย่าง>.fastq.gz` หรือ `<ตัวอย่าง>_R1.fastq.gz` / `_R2.fastq.gz` (เมื่อเปิด *Keep joined files*) |
| QC ทุกครั้ง | `process_log.txt` |

---

<a id="troubleshooting"></a>

## 5. แก้ปัญหา

| ปัญหา | วิธีแก้ |
|---|---|
| บรรทัดสีแดงใต้ FASTQ folder: *No samples found with this layout* | ตรวจตัวเลือก **Files per sample** ลองติ๊ก *Look inside sub-folders too* และกด *Show samples…* เพื่อดูว่าพบอะไรบ้าง |
| log แจ้ง "R1 or R2 missing" | เครื่องมือ paired-end หาไฟล์ของตัวอย่างนั้นไม่ครบคู่ ตรวจว่าชื่อไฟล์ลงท้ายด้วย `_R1`/`_R2` (หรือ `_1`/`_2`) |
| ตัวอักษรเล็กหรือใหญ่เกินไป | ปุ่ม **Aa** ใน Launcher หรือกด **Ctrl +** / **Ctrl −** ในหน้าต่างใดก็ได้ |
| ตัวอักษรแตก เป็นขั้นบันได (Linux/WSL ที่ใช้ conda ของตัวเอง) | `conda install -c conda-forge "tk=*=xft_*" xorg-libxft` |
| Windows: เปิดโปรแกรมไม่ขึ้น | เลือก *DMSc Tools - Repair* จาก Start menu ดูรายละเอียดด้วย `wsl -d DMScTools cat /root/dmsc-tools.log` |
| macOS: เปิดโปรแกรมไม่ขึ้น | ดู `~/Library/Logs/dmsc-tools.log` และตรวจ *Privacy & Security* (ข้อ 1) |
| เครื่องมือแจ้ง "Command not found" | ไม่พบโปรแกรมนั้น (จุดสีแดงใน Launcher) ให้ติดตั้งใหม่ หรือติดตั้งโปรแกรมนั้นใน conda environment |
| พื้นที่ดิสก์เต็ม | เอาติ๊ก *Keep joined files* ออก และลบโฟลเดอร์ `merged_fastq` เก่า |

---

<a id="conda"></a>

## 6. ติดตั้งด้วย conda

สำหรับผู้ที่ใช้ conda อยู่แล้ว (Linux, WSL, macOS)

```bash
conda create -n dmsc_bi -c worawat300 -c conda-forge -c bioconda --override-channels \
    dmsc_bi_tools "tk=*=xft_*" xorg-libxft
conda activate dmsc_bi
dmsc-tools
```

บน macOS ไม่ต้องใส่ `"tk=*=xft_*" xorg-libxft` และบน Mac ชิป M1–M4 ให้ใส่ `CONDA_SUBDIR=osx-64` หน้าคำสั่ง
คำสั่งที่ได้: `dmsc-tools` (Launcher), `dmsc-qc`, `dmsc-map-nanopore`, `dmsc-map-illumina-se`, `dmsc-map-illumina-pe`, `dmsc-align`

ยังไม่มี conda? ติดตั้ง Miniconda ก่อน:

```bash
wget https://repo.anaconda.com/miniconda/Miniconda3-latest-Linux-x86_64.sh        # Linux / WSL
curl -O https://repo.anaconda.com/miniconda/Miniconda3-latest-MacOSX-x86_64.sh     # Mac Intel
curl -O https://repo.anaconda.com/miniconda/Miniconda3-latest-MacOSX-arm64.sh      # Mac Apple Silicon
bash Miniconda3-latest-*.sh
```

---

<a id="developers"></a>

## 7. สำหรับผู้พัฒนา

```bash
git clone https://github.com/worawat300/dmsc_bi_tools.git
cd dmsc_bi_tools
conda env create -f environment.yml
conda activate dmsc_bi
python main_launcher.py
```

ตัวเลือก: `DMSC_THEME=dark` หรือ `light`; `DMSC_SCALE=1.25` บังคับขนาดตัวอักษรเฉพาะการรันครั้งนั้น

```
main_launcher.py, tools/      ตัวโปรแกรม (tools/dmsc_reads.py: ค้นหาและรวมไฟล์ของแต่ละตัวอย่าง)
environment.yml               conda environment (dmsc_bi)
installer/                    ตัวติดตั้งแบบไฟล์เดียว (constructor): macOS .pkg, Linux .sh
installer/windows/            ตัวติดตั้ง Windows: WSL engine + Inno Setup
conda_recipe/                 conda package dmsc_bi_tools (anaconda.org channel worawat300)
ci/                           การทดสอบบน GitHub Actions: ทุกหน้าต่าง, pipeline เต็มกับข้อมูลจำลอง, ความเร็ว
.github/workflows/            build ทดสอบ และแนบตัวติดตั้งเมื่อสร้าง Release
```

วิธีออกเวอร์ชันใหม่: [RELEASING.md](RELEASING.md) · บันทึกการเปลี่ยนแปลง: [CHANGELOG.md](CHANGELOG.md) ·
โปรแกรมที่รวมไว้และสัญญาอนุญาต: [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md)

---

## ติดต่อ

**ดร.วรวัฒน์ แดงสกุล (Dr. Worawat Dangsagul, Ph.D.)**
สถาบันวิจัยวิทยาศาสตร์สาธารณสุข กรมวิทยาศาสตร์การแพทย์ กระทรวงสาธารณสุข ·
worawat.d@dmsc.mail.go.th
