#!/bin/bash
# Install a built installer like a user would, then test it: files, tools, every window, launcher, full pipeline.
# Usage: bash ci/install_and_test.sh <folder with DMScTools-*.pkg or DMScTools-*.sh>
set -euo pipefail
DIST="${1:?usage: install_and_test.sh <dist folder>}"
OS="$(uname)"

echo "::group::Install"
if [ "$OS" = "Linux" ]; then
  bash "$DIST"/DMScTools-*.sh -b -p "$HOME/DMScTools"
else
  installer -pkg "$DIST"/DMScTools-*.pkg -target CurrentUserHomeDirectory
fi
PY=$(find "$HOME" -maxdepth 4 -ipath "*/dmsctools/bin/python" 2>/dev/null | head -1)
[ -n "$PY" ] || { echo "Installed python not found"; ls -la "$HOME"; exit 1; }
PREFIX="$(dirname "$(dirname "$PY")")"
APP="$PREFIX/share/dmsc_bi_tools"
echo "Installed into $PREFIX ($(uname -m), python is $(file -b "$PY" | cut -c1-60))"
echo "::endgroup::"

echo "::group::Installed files and tools"
test -x "$PREFIX/bin/dmsc-tools"
test -f "$APP/main_launcher.py"
ls "$APP/tools" "$APP/icons"
ls "$PREFIX/fonts" 2>/dev/null | grep -iE "inter|jetbrains" || echo "WARNING: design fonts not bundled"
"$PY" -I -c "import tkinter, customtkinter; print('Tk', tkinter.TkVersion, 'CustomTkinter', customtkinter.__version__)"
for t in fastqc NanoStat NanoPlot fastp porechop minimap2 samtools ivar; do
  test -x "$PREFIX/bin/$t" && echo "found $t"
done
if [ "$OS" = "Linux" ]; then cat "$HOME/.local/share/applications/dmsc-tools.desktop"
else ls -la "$HOME/Applications/DMSc Tools.app/Contents/MacOS/" "$HOME/Applications/DMSc Tools.app/Contents/Resources/"; fi
echo "::endgroup::"

RUN=()
[ "$OS" = "Linux" ] && RUN=(xvfb-run -a -s "-screen 0 1600x1000x24")

echo "::group::Open every window (real CustomTkinter)"
${RUN[@]+"${RUN[@]}"} "$PY" -X faulthandler ci/gui_smoke.py --app "$APP"
echo "::endgroup::"

echo "::group::Start the installed app"
${RUN[@]+"${RUN[@]}"} "$PY" -X faulthandler ci/launch_check.py "$PREFIX/bin/dmsc-tools"
echo "::endgroup::"

echo "Full pipeline test (QC, trimming, mapping, consensus) with the installed tools"
PATH="$PREFIX/bin:$PATH" "$PY" ci/pipeline_test.py --app "$APP" --out "${RUNNER_TEMP:-/tmp}/pipeline"
