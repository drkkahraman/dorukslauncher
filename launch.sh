#!/usr/bin/env bash
# DorukLauncher Linux Başlatıcı Script
set -e

DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" >/dev/null 2>&1 && pwd)"
cd "$DIR"

# 1. Mevcut sanal ortam veya sistem Python'unu bul
PYTHON_BIN=""
if [ -x "$DIR/.venv/bin/python" ]; then
    PYTHON_BIN="$DIR/.venv/bin/python"
elif [ -x "$HOME/.venvs/doruklauncher/bin/python" ]; then
    PYTHON_BIN="$HOME/.venvs/doruklauncher/bin/python"
elif command -v python3.11 >/dev/null 2>&1; then
    PYTHON_BIN="$(command -v python3.11)"
elif command -v python3 >/dev/null 2>&1; then
    PYTHON_BIN="$(command -v python3)"
else
    echo "[!] Hata: Python 3 bulunamadı. Lütfen python3 kurun."
    exit 1
fi

# 2. Gerekli kütüphaneleri kontrol et; eksikse yerel sanal ortamda kur
if ! "$PYTHON_BIN" -c "import PyQt6, minecraft_launcher_lib, requests, PIL" 2>/dev/null; then
    VENV_DIR="$HOME/.venvs/doruklauncher"
    echo "[*] Eksik Python paketleri tespit edildi, '$VENV_DIR' ortamı hazırlanıyor..."
    mkdir -p "$(dirname "$VENV_DIR")"
    if [ ! -x "$VENV_DIR/bin/python" ]; then
        "$PYTHON_BIN" -m venv --system-site-packages "$VENV_DIR" 2>/dev/null || "$PYTHON_BIN" -m venv "$VENV_DIR"
    fi
    "$VENV_DIR/bin/pip" install --quiet PyQt6 minecraft-launcher-lib requests Pillow
    PYTHON_BIN="$VENV_DIR/bin/python"
fi

exec "$PYTHON_BIN" "$DIR/main.py" "$@"
