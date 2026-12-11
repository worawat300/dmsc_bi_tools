#!/bin/bash
# Build the WSL engine for Windows: a minimal Ubuntu root filesystem with DMSc Tools,
# its Python/GUI libraries, fonts and all bioinformatics tools in /opt/dmsc.
# The Windows installer imports it as its own WSL distribution ("DMScTools").
# Usage: bash installer/windows/build_engine.sh <output.tar.gz>     (needs Docker)
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/../.." && pwd)"
OUT="$(realpath -m "${1:-dist/dmsc-engine.tar.gz}")"
mkdir -p "$(dirname "$OUT")"
NAME="dmsc-engine-build-$$"

docker run --name "$NAME" -v "$ROOT:/src:ro" ubuntu:24.04 bash -euo pipefail -c '
  apt-get update -qq
  apt-get install -y -qq --no-install-recommends ca-certificates curl bzip2 unzip >/dev/null
  curl -Ls https://micro.mamba.pm/api/micromamba/linux-64/latest | tar -xj -C /usr/local bin/micromamba
  micromamba create -y -q -p /opt/dmsc -c conda-forge -c bioconda \
      "python=3.10" "tk=8.6.*=xft_*" xorg-libxft customtkinter fonts-conda-ecosystem \
      fastqc nanostat nanoplot fastp porechop minimap2 samtools ivar
  micromamba clean -y -a -q

  # program files and icons
  mkdir -p /opt/dmsc/share/dmsc_bi_tools/tools /opt/dmsc/share/dmsc_bi_tools/icons
  cp /src/main_launcher.py /opt/dmsc/share/dmsc_bi_tools/
  cp /src/tools/*.py /opt/dmsc/share/dmsc_bi_tools/tools/
  mkdir -p /opt/dmsc/share/dmsc_bi_tools/tools/assets && cp /src/tools/assets/*.png /opt/dmsc/share/dmsc_bi_tools/tools/assets/
  cp /src/installer/icons/* /opt/dmsc/share/dmsc_bi_tools/icons/

  # fonts used by the design (SIL Open Font License); the program still works without them
  mkdir -p /opt/dmsc/fonts /tmp/f && cd /tmp/f
  curl -fsSL -o inter.zip https://github.com/rsms/inter/releases/download/v4.1/Inter-4.1.zip \
    && unzip -qo inter.zip -d inter && find inter -name "Inter-*.ttf" ! -path "*ariable*" -exec cp {} /opt/dmsc/fonts/ \; || true
  curl -fsSL -o jb.zip https://github.com/JetBrains/JetBrainsMono/releases/download/v2.304/JetBrainsMono-2.304.zip \
    && unzip -qo jb.zip -d jb && find jb -path "*ttf*" -name "JetBrainsMono-*.ttf" ! -path "*ariable*" -exec cp {} /opt/dmsc/fonts/ \; || true
  cd / && rm -rf /tmp/f

  # launcher
  cat > /opt/dmsc/bin/dmsc-tools <<"LAUNCH"
#!/bin/bash
export PATH="/opt/dmsc/bin:$PATH"
exec /opt/dmsc/bin/python /opt/dmsc/share/dmsc_bi_tools/main_launcher.py "$@" >> /root/dmsc-tools.log 2>&1
LAUNCH
  chmod +x /opt/dmsc/bin/dmsc-tools

  apt-get purge -y -qq curl bzip2 unzip >/dev/null; apt-get autoremove -y -qq >/dev/null
  rm -rf /var/lib/apt/lists/* /root/.cache /tmp/*
  # metadata: files on C:\ keep normal permissions; Windows PATH stays on (Open output folder uses explorer.exe)
  printf "[automount]\noptions = \"metadata\"\n[user]\ndefault = root\n" > /etc/wsl.conf

  /opt/dmsc/bin/python -c "import customtkinter, tkinter; print(\"Tk\", tkinter.TkVersion)"
  for t in fastqc NanoStat NanoPlot fastp porechop minimap2 samtools ivar; do
    test -x /opt/dmsc/bin/$t && echo "found $t"
  done
'
docker export "$NAME" | gzip -6 > "$OUT"
docker rm "$NAME" >/dev/null
ls -la "$OUT"
