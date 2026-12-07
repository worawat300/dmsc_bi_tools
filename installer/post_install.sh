#!/bin/bash
# Runs once after the installer has unpacked the conda environment into $PREFIX.
set -u
APP_DIR="$PREFIX/share/dmsc_bi_tools"
ICONS="$APP_DIR/icons"

# 1) Launcher: puts this environment's tools (minimap2, samtools, ivar, ...) first on PATH
cat > "$PREFIX/bin/dmsc-tools" <<LAUNCH
#!/bin/bash
export PATH="$PREFIX/bin:\$PATH"
cd "\$HOME" 2>/dev/null || true
exec "$PREFIX/bin/python" "$APP_DIR/main_launcher.py" "\$@"
LAUNCH
chmod +x "$PREFIX/bin/dmsc-tools"

# 2) Shortcuts and fonts (never fail the install because of these)
HOME_DIR="${HOME:-}"
case "$HOME_DIR" in ""|/var/root|/root) HOME_DIR="$(dirname "$PREFIX")";; esac

mac_app() {
  local APP="$HOME_DIR/Applications/DMSc Tools.app"
  mkdir -p "$APP/Contents/MacOS" "$APP/Contents/Resources" || return 0
  printf '#!/bin/bash\nexec "%s" "$@" >> "$HOME/Library/Logs/dmsc-tools.log" 2>&1\n' "$PREFIX/bin/dmsc-tools" \
    > "$APP/Contents/MacOS/DMScTools"
  chmod +x "$APP/Contents/MacOS/DMScTools"
  cp "$ICONS/dmsc.icns" "$APP/Contents/Resources/AppIcon.icns" 2>/dev/null || true
  cat > "$APP/Contents/Info.plist" <<PLIST
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0"><dict>
  <key>CFBundleName</key><string>DMSc Tools</string>
  <key>CFBundleDisplayName</key><string>DMSc Tools</string>
  <key>CFBundleIdentifier</key><string>th.go.dmsc.bioinformatics-tools</string>
  <key>CFBundleExecutable</key><string>DMScTools</string>
  <key>CFBundleIconFile</key><string>AppIcon</string>
  <key>CFBundlePackageType</key><string>APPL</string>
  <key>LSMinimumSystemVersion</key><string>11.0</string>
  <key>NSHighResolutionCapable</key><true/>
</dict></plist>
PLIST
  touch "$APP"   # make Finder pick up the icon
  # Tk on macOS only sees fonts registered with the system
  mkdir -p "$HOME_DIR/Library/Fonts" && cp -n "$PREFIX"/fonts/*.ttf "$HOME_DIR/Library/Fonts/" 2>/dev/null || true
}

linux_entry() {
  local DESK="$HOME_DIR/.local/share/applications"
  mkdir -p "$DESK" || return 0
  cat > "$DESK/dmsc-tools.desktop" <<DESKTOP
[Desktop Entry]
Type=Application
Name=DMSc Tools
Comment=NGS quality control, read mapping and consensus building
Exec="$PREFIX/bin/dmsc-tools"
Icon=$ICONS/dmsc-256.png
Terminal=false
Categories=Science;Biology;
DESKTOP
}

if [ "$(uname)" = "Darwin" ]; then
  mac_app 2>/dev/null || true
else
  linux_entry 2>/dev/null || true
fi
exit 0
