#!/usr/bin/env bash
set -e

DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" >/dev/null 2>&1 && pwd)"
PKG_NAME="doruklauncher"
PKG_VER="2.5.2"
PKG_REL="1"
ARCH="any"
PKG_FULLNAME="${PKG_NAME}-${PKG_VER}-${PKG_REL}-${ARCH}.pkg.tar.zst"

BUILD_DIR="$DIR/build_arch_pkg"
PKG_ROOT="$BUILD_DIR/pkg"
DESKTOP_DIR="${HOME}/Masaüstü"

echo "[*] Temizleniyor..."
rm -rf "$BUILD_DIR"
rm -f "$DIR"/*.pkg.tar*

echo "[*] Dizin yapısı hazırlanıyor..."
mkdir -p "$PKG_ROOT/usr/share/doruklauncher"
mkdir -p "$PKG_ROOT/usr/share/applications"
mkdir -p "$PKG_ROOT/usr/share/icons/hicolor/512x512/apps"
mkdir -p "$PKG_ROOT/usr/bin"

# 1. Dosyaları kopyala
cp "$DIR/main.py" "$PKG_ROOT/usr/share/doruklauncher/"
cp "$DIR/launcher_core.py" "$PKG_ROOT/usr/share/doruklauncher/"
cp "$DIR/advanced_features.py" "$PKG_ROOT/usr/share/doruklauncher/"
cp "$DIR/modrinth_api.py" "$PKG_ROOT/usr/share/doruklauncher/"
cp "$DIR/skin_helper.py" "$PKG_ROOT/usr/share/doruklauncher/"
[ -f "$DIR/network_manager.py" ] && cp "$DIR/network_manager.py" "$PKG_ROOT/usr/share/doruklauncher/"
cp "$DIR/icon.png" "$PKG_ROOT/usr/share/doruklauncher/"
cp "$DIR/icon.png" "$PKG_ROOT/usr/share/icons/hicolor/512x512/apps/doruklauncher.png"

# 2. Çalıştırıcı script (/usr/bin/doruklauncher)
cat << 'EOF2' > "$PKG_ROOT/usr/bin/doruklauncher"
#!/bin/bash
cd /usr/share/doruklauncher
if command -v python3 >/dev/null 2>&1; then
    exec python3 /usr/share/doruklauncher/main.py "$@"
else
    exec python /usr/share/doruklauncher/main.py "$@"
fi
EOF2
chmod 755 "$PKG_ROOT/usr/bin/doruklauncher"

# 3. .desktop kısayolu
cat << 'EOF2' > "$PKG_ROOT/usr/share/applications/doruklauncher.desktop"
[Desktop Entry]
Name=DorukLauncher
Comment=Modern Minecraft Launcher (Fabric & Forge)
Exec=/usr/bin/doruklauncher
Icon=doruklauncher
Terminal=false
Type=Application
Categories=Game;
Keywords=minecraft;launcher;fabric;forge;mods;shaders;
EOF2
chmod 644 "$PKG_ROOT/usr/share/applications/doruklauncher.desktop"

# 4. PKGBUILD ve AUR/Pacman uyumlu dosyalar oluştur
cat << 'EOF2' > "$DIR/PKGBUILD"
# Maintainer: Doruk <doruk@local>
pkgname=doruklauncher
pkgver=2.5.2
pkgrel=1
pkgdesc="Modern Minecraft Launcher - Fabric, Forge, OptiFine, Modrinth & Auto-Update"
arch=('any')
url="https://github.com/drkkahraman/dorukslauncher"
license=('GPL3')
depends=(
    'python'
    'python-pyqt6'
    'python-requests'
    'python-pillow'
    'jre17-openjdk'
)
optdepends=(
    'jre21-openjdk: Java 21 support for newer Minecraft versions'
    'jre8-openjdk: Java 8 support for legacy 1.12.2 / 1.7.10 versions'
)
install=doruklauncher.install

package() {
    install -d -m755 "$pkgdir/usr/share/doruklauncher"
    install -d -m755 "$pkgdir/usr/share/applications"
    install -d -m755 "$pkgdir/usr/share/icons/hicolor/512x512/apps"
    install -d -m755 "$pkgdir/usr/bin"

    install -m755 "$srcdir/main.py" "$pkgdir/usr/share/doruklauncher/"
    install -m644 "$srcdir/launcher_core.py" "$pkgdir/usr/share/doruklauncher/"
    install -m644 "$srcdir/advanced_features.py" "$pkgdir/usr/share/doruklauncher/"
    install -m644 "$srcdir/modrinth_api.py" "$pkgdir/usr/share/doruklauncher/"
    install -m644 "$srcdir/skin_helper.py" "$pkgdir/usr/share/doruklauncher/"
    [ -f "$srcdir/network_manager.py" ] && install -m644 "$srcdir/network_manager.py" "$pkgdir/usr/share/doruklauncher/"
    install -m644 "$srcdir/icon.png" "$pkgdir/usr/share/doruklauncher/"
    install -m644 "$srcdir/icon.png" "$pkgdir/usr/share/icons/hicolor/512x512/apps/doruklauncher.png"

    cat << 'RUNNER' > "$pkgdir/usr/bin/doruklauncher"
#!/bin/bash
cd /usr/share/doruklauncher
exec python3 /usr/share/doruklauncher/main.py "$@"
RUNNER
    chmod 755 "$pkgdir/usr/bin/doruklauncher"

    cat << 'DESK' > "$pkgdir/usr/share/applications/doruklauncher.desktop"
[Desktop Entry]
Name=DorukLauncher
Comment=Modern Minecraft Launcher (Fabric & Forge)
Exec=/usr/bin/doruklauncher
Icon=doruklauncher
Terminal=false
Type=Application
Categories=Game;
Keywords=minecraft;launcher;fabric;forge;mods;shaders;
DESK
    chmod 644 "$pkgdir/usr/share/applications/doruklauncher.desktop"
}
EOF2

cat << 'EOF2' > "$DIR/doruklauncher.install"
post_install() {
    echo "==> DorukLauncher kuruldu."
    echo "==> Eksik kütüphaneler kontrol ediliyor..."
    python3 -m pip install --quiet minecraft-launcher-lib requests PyQt6 Pillow 2>/dev/null || true
    which update-desktop-database >/dev/null 2>&1 && update-desktop-database -q /usr/share/applications || true
    which gtk-update-icon-cache >/dev/null 2>&1 && gtk-update-icon-cache -q -t -f /usr/share/icons/hicolor || true
}

post_upgrade() {
    post_install
}

post_remove() {
    which update-desktop-database >/dev/null 2>&1 && update-desktop-database -q /usr/share/applications || true
    which gtk-update-icon-cache >/dev/null 2>&1 && gtk-update-icon-cache -q -t -f /usr/share/icons/hicolor || true
}
EOF2

# 5. .PKGINFO oluştur
SIZE=$(du -sb "$PKG_ROOT" | awk '{print $1}')
BUILDDATE=$(date -u +%s)

cat << EOF2 > "$PKG_ROOT/.PKGINFO"
pkgname = $PKG_NAME
pkgbase = $PKG_NAME
pkgver = $PKG_VER-$PKG_REL
pkgdesc = Modern Minecraft Launcher - Fabric, Forge, OptiFine, Modrinth & Auto-Update
url = https://github.com/doruk/doruklauncher
builddate = $BUILDDATE
packager = Doruk <doruk@local>
size = $SIZE
arch = $ARCH
license = GPL3
depend = python
depend = python-pyqt6
depend = python-requests
depend = python-pillow
depend = jre17-openjdk
optdepend = jre21-openjdk: Java 21 support for newer Minecraft versions
optdepend = jre8-openjdk: Java 8 support for legacy 1.12.2 / 1.7.10 versions
EOF2

# 6. .INSTALL dosyasını pakete dahil et
cp "$DIR/doruklauncher.install" "$PKG_ROOT/.INSTALL"

# 7. .MTREE oluştur (BSD / GNU tar uyumlu)
echo "[*] Paket arşivleniyor (.pkg.tar.zst)..."
cd "$PKG_ROOT"
# Arch paket standardı: .PKGINFO, .INSTALL ve tüm dosyalar kökten başlar
tar -C "$PKG_ROOT" -cf - .PKGINFO .INSTALL usr | zstd -T0 -19 -o "$DIR/$PKG_FULLNAME"

# Masaüstüne kopyala (varsa)
if [ -d "$DESKTOP_DIR" ]; then
    cp "$DIR/$PKG_FULLNAME" "$DESKTOP_DIR/"
fi

echo "[✓] Başarılı! Arch Linux paketi oluşturuldu:"
echo "    - Proje dizini: $DIR/$PKG_FULLNAME"
ls -lh "$DIR/$PKG_FULLNAME"
