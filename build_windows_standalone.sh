#!/usr/bin/env bash
set -e

DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" >/dev/null 2>&1 && pwd)"
DIST_DIR="$DIR/DorukLauncher_Windows_Standalone"
RUNTIME_DIR="$DIST_DIR/runtime"
WHEELS_DIR="/tmp/win_wheels"

echo "[*] Windows Standalone (Python GEREKTİRMEYEN) paket hazırlanıyor..."
rm -rf "$DIST_DIR"
rm -f "$DIR/DorukLauncher_Windows.zip"
mkdir -p "$DIST_DIR"
mkdir -p "$RUNTIME_DIR"

# 1. Python 3.11 embeddable indir ve runtime'a çıkar
if [ ! -f "/tmp/python_embed.zip" ]; then
    echo "[*] Windows Python 3.11 Embeddable indiriliyor..."
    curl -s -L "https://www.python.org/ftp/python/3.11.9/python-3.11.9-embed-amd64.zip" -o /tmp/python_embed.zip
fi

echo "[*] Gömülü Python çıkartılıyor..."
unzip -q -o /tmp/python_embed.zip -d "$RUNTIME_DIR"

# python311._pth dosyasını düzenle ki Lib ve site-packages klasörlerini görsün
sed -i 's/#import site/import site/g' "$RUNTIME_DIR/python311._pth"
echo "Lib" >> "$RUNTIME_DIR/python311._pth"
echo "Lib/site-packages" >> "$RUNTIME_DIR/python311._pth"
echo "." >> "$RUNTIME_DIR/python311._pth"
echo ".." >> "$RUNTIME_DIR/python311._pth"

# 2. Windows wheel kütüphanelerini (PyQt6, minecraft-launcher-lib, requests vb.) site-packages içine aç
SITE_PACKAGES="$RUNTIME_DIR/Lib/site-packages"
mkdir -p "$SITE_PACKAGES"

if [ -d "/tmp/cached_runtime/DorukLauncher_Windows_Standalone/runtime/Lib/site-packages" ]; then
    echo "[*] Önbellekteki site-packages kopyalanıyor..."
    cp -r /tmp/cached_runtime/DorukLauncher_Windows_Standalone/runtime/Lib/site-packages/* "$SITE_PACKAGES/"
elif [ -d "$WHEELS_DIR" ] && ls "$WHEELS_DIR"/*.whl >/dev/null 2>&1; then
    echo "[*] PyQt6, minecraft-launcher-lib ve tüm bağımlılıklar gömülü Python'a kuruluyor..."
    for whl in "$WHEELS_DIR"/*.whl; do
        unzip -q -o "$whl" -d "$SITE_PACKAGES"
    done
else
    echo "[*] Windows wheel paketleri indiriliyor..."
    mkdir -p "$WHEELS_DIR"
    pip download --only-binary=:all: --platform win_amd64 --python-version 311 --dest "$WHEELS_DIR" PyQt6 PyQt6-Qt6 PyQt6-sip minecraft-launcher-lib requests urllib3 certifi idna charset-normalizer Pillow
    for whl in "$WHEELS_DIR"/*.whl; do
        unzip -q -o "$whl" -d "$SITE_PACKAGES"
    done
fi

# 3. Uygulama dosyalarını kopyala
echo "[*] DorukLauncher dosyaları kopyalanıyor..."
cp "$DIR/main.py" "$DIST_DIR/"
cp "$DIR/launcher_core.py" "$DIST_DIR/"
cp "$DIR/advanced_features.py" "$DIST_DIR/"
cp "$DIR/modrinth_api.py" "$DIST_DIR/"
cp "$DIR/network_manager.py" "$DIST_DIR/"
cp "$DIR/skin_helper.py" "$DIST_DIR/"
cp "$DIR/icon.png" "$DIST_DIR/"
cp "$DIR/icon.ico" "$DIST_DIR/"
cp "$DIR/README.md" "$DIST_DIR/"

# 4. Yerel C ile derlenmiş DorukLauncher.exe ve Setup_Wizard.exe kopyala
[ -f "$DIR/DorukLauncher.exe" ] && cp "$DIR/DorukLauncher.exe" "$DIST_DIR/"
[ -f "$DIR/Setup_Wizard.exe" ] && cp "$DIR/Setup_Wizard.exe" "$DIST_DIR/"
cp "$DIR/launch_windows.bat" "$DIST_DIR/"

# 5. Zip arşivi oluştur
echo "[*] Standalone ZIP oluşturuluyor..."
cd "$DIR"
zip -r -q "DorukLauncher_Windows.zip" "DorukLauncher_Windows_Standalone"

echo "[✓] Başarıyla tamamlandı! Artık Windows'ta Python KURULUMU GEREKMEZ."
echo "    - Klasör: $DIST_DIR"
echo "    - ZIP:    $DIR/DorukLauncher_Windows.zip"
