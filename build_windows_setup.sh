#!/usr/bin/env bash
set -e

DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" >/dev/null 2>&1 && pwd)"
DIST_DIR="$DIR/DorukLauncher_Windows_Setup"
ZIP_FILE="$DIR/DorukLauncher_Windows_Setup.zip"

echo "[*] Windows Kurulum Paketi hazırlanıyor..."
rm -rf "$DIST_DIR"
rm -f "$ZIP_FILE"

mkdir -p "$DIST_DIR"

# Gerekli dosyaları kopyala
cp "$DIR/Setup_Wizard.bat" "$DIST_DIR/"
cp "$DIR/setup_wizard_windows.py" "$DIST_DIR/"
cp "$DIR/launch_windows.bat" "$DIST_DIR/"
cp "$DIR/main.py" "$DIST_DIR/"
cp "$DIR/launcher_core.py" "$DIST_DIR/"
cp "$DIR/advanced_features.py" "$DIST_DIR/"
cp "$DIR/modrinth_api.py" "$DIST_DIR/"
cp "$DIR/network_manager.py" "$DIST_DIR/"
cp "$DIR/skin_helper.py" "$DIST_DIR/"
cp "$DIR/icon.png" "$DIST_DIR/"
cp "$DIR/icon.ico" "$DIST_DIR/"
cp "$DIR/README.md" "$DIST_DIR/"

# Zip oluştur
echo "[*] Dağıtım ZIP paketi oluşturuluyor..."
cd "$DIR"
zip -r -q "$ZIP_FILE" "DorukLauncher_Windows_Setup"

echo "[✓] Başarılı! Oluşturuldu:"
echo "    - Klasör: $DIST_DIR"
echo "    - Arşiv:  $ZIP_FILE"
