#!/usr/bin/env bash
set -e

DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" >/dev/null 2>&1 && pwd)"
APP_NAME="DorukLauncher.app"
APP_DIR="$DIR/$APP_NAME"
CONTENTS_DIR="$APP_DIR/Contents"
MACOS_DIR="$CONTENTS_DIR/MacOS"
RESOURCES_DIR="$CONTENTS_DIR/Resources"

echo "[*] macOS Uygulama Paketi ($APP_NAME) hazırlanıyor..."
rm -rf "$APP_DIR"
rm -f "$DIR/DorukLauncher_macOS.zip"

mkdir -p "$MACOS_DIR"
mkdir -p "$RESOURCES_DIR"

# 1. Info.plist
cat << 'EOF' > "$CONTENTS_DIR/Info.plist"
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0">
<dict>
    <key>CFBundleExecutable</key>
    <string>doruklauncher</string>
    <key>CFBundleIconFile</key>
    <string>icon.png</string>
    <key>CFBundleIdentifier</key>
    <string>com.doruk.doruklauncher</string>
    <key>CFBundleName</key>
    <string>DorukLauncher</string>
    <key>CFBundlePackageType</key>
    <string>APPL</string>
    <key>CFBundleShortVersionString</key>
    <string>2.5.1</string>
    <key>NSHighResolutionCapable</key>
    <true/>
</dict>
</plist>
EOF

# 2. Python ve script dosyalarını Resources içine koy
cp "$DIR/main.py" "$RESOURCES_DIR/"
cp "$DIR/launcher_core.py" "$RESOURCES_DIR/"
cp "$DIR/advanced_features.py" "$RESOURCES_DIR/"
cp "$DIR/modrinth_api.py" "$RESOURCES_DIR/"
cp "$DIR/network_manager.py" "$RESOURCES_DIR/"
cp "$DIR/skin_helper.py" "$RESOURCES_DIR/"
cp "$DIR/icon.png" "$RESOURCES_DIR/"

# 3. macOS Çalıştırıcı script (Contents/MacOS/doruklauncher)
cat << 'EOF' > "$MACOS_DIR/doruklauncher"
#!/bin/bash
DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/../Resources" >/dev/null 2>&1 && pwd)"
cd "$DIR"

# macOS üzerinde Python 3 bul
PYTHON_CMD="python3"
if command -v /opt/homebrew/bin/python3 >/dev/null 2>&1; then
    PYTHON_CMD="/opt/homebrew/bin/python3"
elif command -v /usr/local/bin/python3 >/dev/null 2>&1; then
    PYTHON_CMD="/usr/local/bin/python3"
fi

# Gerekli kütüphaneleri otomatik yükle (eğer eksikse)
"$PYTHON_CMD" -c "import PyQt6, minecraft_launcher_lib, requests, PIL" 2>/dev/null || {
    "$PYTHON_CMD" -m pip install --quiet PyQt6 minecraft-launcher-lib requests Pillow
}

exec "$PYTHON_CMD" "$DIR/main.py" "$@"
EOF
chmod 755 "$MACOS_DIR/doruklauncher"

# 4. Zip arşivi oluştur
echo "[*] macOS için zip paketi oluşturuluyor..."
cd "$DIR"
zip -r -q "DorukLauncher_macOS.zip" "$APP_NAME"

echo "[✓] Başarılı! macOS Uygulaması oluşturuldu:"
echo "    - Klasör: $APP_DIR"
echo "    - Dağıtım ZIP: $DIR/DorukLauncher_macOS.zip"
