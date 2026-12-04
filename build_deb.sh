#!/usr/bin/env bash
set -e

DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" >/dev/null 2>&1 && pwd)"
PKG_NAME="doruklauncher"
PKG_VERSION="2.5.1"
ARCH="all"
BUILD_DIR="$DIR/build_deb"

echo "[*] Temizleniyor..."
rm -rf "$BUILD_DIR"
rm -f "$DIR"/*.deb

echo "[*] Dizin yapısı hazırlanıyor..."
mkdir -p "$BUILD_DIR/DEBIAN"
mkdir -p "$BUILD_DIR/usr/share/doruklauncher"
mkdir -p "$BUILD_DIR/usr/share/applications"
mkdir -p "$BUILD_DIR/usr/share/icons/hicolor/512x512/apps"
mkdir -p "$BUILD_DIR/usr/bin"

# 1. DEBIAN/control
cat << 'EOF' > "$BUILD_DIR/DEBIAN/control"
Package: doruklauncher
Version: 2.5.1
Section: games
Priority: optional
Architecture: all
Depends: python3, python3-pip, python3-pil, openjdk-17-jre | openjdk-21-jre
Maintainer: Doruk <doruk@local>
Description: DorukLauncher - Modern Minecraft Launcher
 Cracked and offline Minecraft launcher with Fabric 26.3, 26.2, 26.1, 1.21.10, 1.21.4 (OptiFine),
 Java Update & Auto-download engine, Skin/Cape Customization and Modrinth Store.
EOF

# 2. DEBIAN/postinst
cat << 'EOF' > "$BUILD_DIR/DEBIAN/postinst"
#!/bin/bash
set -e
# Gerekli python paketlerinin varlığını sağla
python3 -m pip install --quiet minecraft-launcher-lib requests PyQt6 Pillow || true
update-desktop-database /usr/share/applications 2>/dev/null || true
gtk-update-icon-cache /usr/share/icons/hicolor 2>/dev/null || true
exit 0
EOF
chmod 755 "$BUILD_DIR/DEBIAN/postinst"

# 3. Dosyaları kopyala
cp "$DIR/main.py" "$BUILD_DIR/usr/share/doruklauncher/"
cp "$DIR/launcher_core.py" "$BUILD_DIR/usr/share/doruklauncher/"
cp "$DIR/advanced_features.py" "$BUILD_DIR/usr/share/doruklauncher/"
cp "$DIR/modrinth_api.py" "$BUILD_DIR/usr/share/doruklauncher/"
cp "$DIR/network_manager.py" "$BUILD_DIR/usr/share/doruklauncher/"
cp "$DIR/skin_helper.py" "$BUILD_DIR/usr/share/doruklauncher/"
cp "$DIR/icon.png" "$BUILD_DIR/usr/share/doruklauncher/"
cp "$DIR/icon.png" "$BUILD_DIR/usr/share/icons/hicolor/512x512/apps/doruklauncher.png"

# 4. /usr/bin/doruklauncher çalıştırıcı
cat << 'EOF' > "$BUILD_DIR/usr/bin/doruklauncher"
#!/bin/bash
cd /usr/share/doruklauncher
if command -v python3.11 >/dev/null 2>&1; then
    exec python3.11 /usr/share/doruklauncher/main.py "$@"
else
    exec python3 /usr/share/doruklauncher/main.py "$@"
fi
EOF
chmod 755 "$BUILD_DIR/usr/bin/doruklauncher"

# 5. .desktop dosyası (Uygulamalar menüsü için)
cat << 'EOF' > "$BUILD_DIR/usr/share/applications/doruklauncher.desktop"
[Desktop Entry]
Name=DorukLauncher
Comment=Modern Minecraft Launcher (Fabric & Forge)
Exec=/usr/bin/doruklauncher
Icon=doruklauncher
Terminal=false
Type=Application
Categories=Game;
Keywords=minecraft;launcher;fabric;forge;mods;shaders;
EOF
chmod 644 "$BUILD_DIR/usr/share/applications/doruklauncher.desktop"

echo "[*] .deb paketi derleniyor..."
dpkg-deb --build --root-owner-group "$BUILD_DIR" "$DIR/doruklauncher_${PKG_VERSION}_${ARCH}.deb"

echo "[✓] Başarılı! Paket oluşturuldu: $DIR/doruklauncher_${PKG_VERSION}_${ARCH}.deb"
