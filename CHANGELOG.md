# Changelog

## v1.3

### ใหม่
- **โลโก้ DMSc-BI**: แสดงที่หัว Launcher และหน้าต่าง About และเป็นไอคอนโปรแกรมทุกหน้าต่าง (แถบชื่อ, taskbar, Dock) รวมถึงไอคอนของตัวติดตั้งและ shortcut บน Windows, macOS และ Linux
- **หน้าต่าง About** (ปุ่ม About มุมขวาบนของทุกหน้าต่าง หรือกด F1): ชื่อและเวอร์ชันโปรแกรม ผู้พัฒนา รุ่นของโปรแกรมที่รวมไว้ (FastQC, fastp, NanoStat, NanoPlot, Porechop, minimap2, samtools, iVar, Python, CustomTkinter) ลิงก์คู่มือ และปุ่ม Copy version info สำหรับแนบเวลาแจ้งปัญหา

### ปรับปรุง
- เลขเวอร์ชันย้ายจากหัวหน้าต่างและแถบชื่อหน้าต่างไปอยู่ในหน้าต่าง About

## v1.2

### ใหม่
- **Files per sample**: ตัวเลือกรวมไฟล์ FASTQ ของตัวอย่างเดียวกันก่อนวิเคราะห์ ใน NGS QC & Trimming และเครื่องมือ mapping ทั้ง 3 ตัว
  - One file per sample (แบบเดิม), One folder per sample (เช่น MinKNOW `fastq_pass/barcode01/`), Join by file name (Illumina หลาย lane)
  - Look inside sub-folders too: ค้นไฟล์ในโฟลเดอร์ย่อย (เช่นไฟล์จาก BaseSpace)
  - Show samples…: ดูรายชื่อตัวอย่าง ติ๊กออก เปลี่ยนชื่อ หรือโหลด sample sheet (CSV); ตัวอย่างที่มี reads น้อยผิดปกติจะถูกเตือน
  - ไฟล์ .gz ต่อกันได้โดยไม่ต้องแตกไฟล์ ไฟล์ต้นฉบับไม่ถูกแก้ เลือกเก็บไฟล์ที่รวมแล้วไว้ใช้ต่อได้
- **Samples at once**: รันหลายตัวอย่างพร้อมกันในทุกเครื่องมือ (ค่าเริ่มต้นสูงสุด 4) เร็วขึ้นราว 2 เท่าบนเครื่อง 4 threads
- **ขนาดตัวอักษร**: ปุ่ม Aa ใน Launcher มี 100 / 115 / 125 / 150% (ค่าเริ่มต้น 115%) จำค่าไว้ และใช้ Ctrl + / Ctrl − ได้ทุกหน้าต่าง
  ถ้าจอเล็กเกินขนาดที่เลือก หน้าต่างจะลดขนาดตัวอักษรลงให้พอดีจอเอง

### ปรับปรุง
- Trim Illumina: fastp ตัด R1/R2 พร้อมกันแบบ paired-end คู่ reads ตรงกันสำหรับ mapping และเร็วขึ้นมาก
- ปุ่ม Stop หยุดทุกงานที่กำลังรันพร้อมกัน

## v1.1

### หน้าตาโปรแกรม
- เปลี่ยนทุกหน้าต่างเป็น CustomTkinter: การ์ดมุมโค้ง, ฟอนต์ Inter / JetBrains Mono, สีเดียวกันทุกหน้าต่าง
- โหมดสว่าง/มืด ตามระบบปฏิบัติการได้ และสลับได้จาก Launcher
- Launcher จัดเป็น 3 คอลัมน์ตามขั้นตอน (QC → Mapping → Consensus) พร้อมสถานะโปรแกรมที่ต้องใช้
- ช่องเลือกโฟลเดอร์บอกจำนวนไฟล์ที่พบทันที, ช่องตัวเลขแบบปุ่ม − / +
- Linux/WSL ใช้ Tk แบบ xft ตัวอักษรคมขึ้น
- Log แยกสีตามสถานะ มีเวลากำกับ
- หน้าต่างไม่ค้างระหว่างประมวลผล มี progress bar ปุ่ม Stop และปุ่ม Open output folder

### ความสามารถใหม่
- เพิ่ม NGS QC & Trimming เข้า Launcher (FastQC, NanoStat, NanoPlot, fastp, Porechop)
- Aligner มี 3 โหมด: Alignment + consensus / Alignment only / Consensus only (จาก BAM)
- เลือกจำนวน threads ได้ในทุกเครื่องมือ
- ตัวติดตั้งแบบรวมทุกอย่างในไฟล์เดียว: Windows (.exe ผ่าน WSL), macOS (.pkg ใช้ได้ทั้ง Intel และ Apple Silicon), Linux/WSL (.sh)
- GitHub Actions build และทดสอบตัวติดตั้งทุกครั้ง, push tag แล้วได้หน้า Release อัตโนมัติ
- conda package `dmsc_bi_tools` (channel worawat300) build และอัปโหลดอัตโนมัติ

### แก้ไขข้อผิดพลาด
- Paired-end: จับคู่ R1/R2 จากท้ายชื่อไฟล์ ไม่จับคู่ผิดเมื่อชื่อมี `_1` อยู่กลางชื่อ
- Single-end: รองรับไฟล์ `.fq` และ `.fq.gz`
- QC: ชื่อโฟลเดอร์ตัวอย่างของไฟล์ `.fastq.gz` ถูกต้อง, NanoStat บันทึกผลเป็นไฟล์, รายงาน fastp ไม่เขียนทับกัน
- QC: แก้การเรียก messagebox จาก background thread ที่อาจทำให้โปรแกรมค้าง
- Aligner: ข้ามขั้น consensus เมื่อแปลง BAM ไม่สำเร็จ
- Open output folder ใช้งานได้บน WSL

## v1.0
- เวอร์ชันแรก
