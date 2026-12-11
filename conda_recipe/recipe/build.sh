#!/bin/bash
# คัดลอกโค้ดไปที่ $PREFIX/share/dmsc_bi_tools และสร้างคำสั่งใน $PREFIX/bin
set -euxo pipefail

DEST="$PREFIX/share/dmsc_bi_tools"
mkdir -p "$DEST/tools" "$PREFIX/bin"
cp "$SRC_DIR/main_launcher.py" "$DEST/"
cp "$SRC_DIR"/tools/*.py "$DEST/tools/"
mkdir -p "$DEST/tools/assets" && cp "$SRC_DIR"/tools/assets/*.png "$DEST/tools/assets/"
# แก้ปลายบรรทัด CRLF เผื่อไฟล์ถูกแก้บน Windows
sed -i.bak 's/\r$//' "$DEST"/*.py "$DEST"/tools/*.py && rm -f "$DEST"/*.bak "$DEST"/tools/*.bak

# make_cmd <ชื่อคำสั่ง> <path ของสคริปต์ภายใน share/dmsc_bi_tools>
make_cmd() {
    cat > "$PREFIX/bin/$1" << WRAP
#!/usr/bin/env bash
# DMSc Tools: $1
BIN_DIR="\$(cd "\$(dirname "\${BASH_SOURCE[0]}")" && pwd)"
export PATH="\$BIN_DIR:\$PATH"
exec "\$BIN_DIR/python" "\$BIN_DIR/../share/dmsc_bi_tools/$2" "\$@"
WRAP
    chmod +x "$PREFIX/bin/$1"
}

make_cmd dmsc-tools            main_launcher.py
make_cmd dmsc-qc               tools/qc.py
make_cmd dmsc-map-nanopore     tools/map_nanopore_gui.py
make_cmd dmsc-map-illumina-se  tools/map_illumina_single.py
make_cmd dmsc-map-illumina-pe  tools/map_illumina_pair.py
make_cmd dmsc-align            tools/Align_gui.py
