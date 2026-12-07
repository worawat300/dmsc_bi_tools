# Changelog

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
