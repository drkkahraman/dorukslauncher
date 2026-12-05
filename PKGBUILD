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
