#!/usr/bin/env bash
# macOS Apple Silicon (M1/M2/M3/M4) & Intel için DorukLauncher Başlatıcı
DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" >/dev/null 2>&1 && pwd)"
cd "$DIR"

echo "================================================"
echo "      DORUK LAUNCHER (macOS / Apple Edition)    "
echo "================================================"

# Gerekli python3 kontrolü
if ! command -v python3 >/dev/null 2>&1; then
    echo "[!] Hata: python3 bulunamadı!"
    echo "    Homebrew ile yüklemek için: brew install python"
    exit 1
fi

# Gerekli paketleri kontrol et ve yükle
echo "[*] Gerekli Python kütüphaneleri kontrol ediliyor..."
python3 -c "import PyQt6, minecraft_launcher_lib, requests" 2>/dev/null || {
    echo "[*] Paketler yükleniyor (PyQt6, minecraft-launcher-lib, requests)..."
    python3 -m pip install --quiet PyQt6 minecraft-launcher-lib requests
}

# Başlat
echo "[✓] DorukLauncher başlatılıyor..."
exec python3 main.py "$@"
