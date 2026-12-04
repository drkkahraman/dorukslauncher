#!/usr/bin/env bash
# DorukLauncher Linux Kullanıcı Kurulum Scripti (~/.local)
set -e

DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" >/dev/null 2>&1 && pwd)"
INSTALL_DIR="$HOME/.local/share/doruklauncher"
BIN_DIR="$HOME/.local/bin"
APP_DIR="$HOME/.local/share/applications"
ICON_DIR="$HOME/.local/share/icons/hicolor/512x512/apps"

echo "[*] DorukLauncher kuruluyor -> $INSTALL_DIR"
mkdir -p "$INSTALL_DIR" "$BIN_DIR" "$APP_DIR" "$ICON_DIR"

for f in main.py launcher_core.py advanced_features.py modrinth_api.py network_manager.py skin_helper.py icon.png launch.sh; do
    if [ -f "$DIR/$f" ]; then
        cp "$DIR/$f" "$INSTALL_DIR/$f"
    fi
done
chmod +x "$INSTALL_DIR/launch.sh"
cp "$DIR/icon.png" "$ICON_DIR/doruklauncher.png"

cat << 'EOF' > "$BIN_DIR/doruklauncher"
#!/usr/bin/env bash
exec "$HOME/.local/share/doruklauncher/launch.sh" "$@"
EOF
chmod +x "$BIN_DIR/doruklauncher"

cat << EOF > "$APP_DIR/doruklauncher.desktop"
[Desktop Entry]
Name=DorukLauncher
Comment=Modern Minecraft Launcher (Fabric, NeoForge, Forge & Horizon)
Exec=$BIN_DIR/doruklauncher
Icon=doruklauncher
Terminal=false
Type=Application
Categories=Game;
Keywords=minecraft;launcher;fabric;forge;mods;shaders;
EOF
chmod 644 "$APP_DIR/doruklauncher.desktop"

command -v update-desktop-database >/dev/null 2>&1 && update-desktop-database "$APP_DIR" 2>/dev/null || true

echo "[✓] Kurulum tamamlandı! Terminalden 'doruklauncher' yazarak veya uygulama menüsünden başlatabilirsiniz."
