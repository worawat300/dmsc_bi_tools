# conda package `dmsc_bi_tools` (anaconda.org channel `worawat300`)

แพ็กเกจนี้ติดตั้งโปรแกรม DMSc Tools พร้อมเครื่องมือทั้งหมดผ่าน conda
และให้คำสั่ง `dmsc-tools` (Launcher), `dmsc-qc`, `dmsc-map-nanopore`, `dmsc-map-illumina-se`,
`dmsc-map-illumina-pe`, `dmsc-align`

## Build และอัปโหลดอัตโนมัติ

workflow `.github/workflows/conda.yml` build และทดสอบแพ็กเกจทุกครั้งที่ push tag `v*`
ถ้าตั้ง secret `ANACONDA_TOKEN` ไว้ใน repository จะอัปโหลดขึ้น anaconda.org ให้ด้วย
(สร้าง token ที่ anaconda.org > Settings > Access ให้สิทธิ์ api:write)

## Build เองบนเครื่อง (Linux / WSL)

```bash
conda install -n base -c conda-forge conda-build anaconda-client
conda build conda_recipe/recipe -c conda-forge -c bioconda --override-channels
anaconda login
anaconda upload <path ที่ conda build พิมพ์ออกมา>
```

## ติดตั้งสำหรับผู้ใช้

```bash
conda create -n dmsc_bi -c worawat300 -c conda-forge -c bioconda --override-channels \
    dmsc_bi_tools "tk=*=xft_*"
conda activate dmsc_bi
dmsc-tools
```

บน macOS ไม่ต้องใส่ `"tk=*=xft_*"` (Mac ชิป M1–M4 ใส่ `CONDA_SUBDIR=osx-64` หน้าคำสั่ง ถ้าบางเครื่องมือไม่มีเวอร์ชัน arm64)
