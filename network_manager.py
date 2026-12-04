"""
DorukLauncher Remote Server & Multiplayer Sharing Hub (DorukConnect P2P)
- Remote friend system (add friends by IP/port or Doruk ID).
- P2P Modpack / Mod file sender and receiver over direct TCP.
- 1-Click Integrated Dedicated Minecraft Server launcher with EULA acceptance,
  offline-mode support, RAM allocation and auto-configured Fabric server.
- Public IP detection and port display for sharing with friends.
"""

import os
import sys
import json
import socket
import threading
import urllib.request
import subprocess
from pathlib import Path
from typing import Dict, List, Optional, Callable

SERVER_DIR = Path.home() / ".doruklauncher" / "server"
FRIENDS_FILE = Path.home() / ".doruklauncher" / "friends.json"

DEFAULT_P2P_PORT = 25575
DEFAULT_MC_SERVER_PORT = 25565

class P2PTransferServer:
    """
    Background TCP server allowing remote friends to connect,
    send/receive modpacks, mods, and ping for status.
    """
    def __init__(self, port=DEFAULT_P2P_PORT, on_file_received: Optional[Callable[[str, str], None]] = None, log_cb: Optional[Callable[[str], None]] = None):
        self.port = port
        self.on_file_received = on_file_received
        self.log_cb = log_cb
        self.running = False
        self.server_sock = None
        self.thread = None

    def log(self, msg: str):
        if self.log_cb:
            self.log_cb(msg)

    def start(self):
        if self.running:
            return
        self.running = True
        self.thread = threading.Thread(target=self._run, daemon=True)
        self.thread.start()

    def stop(self):
        self.running = False
        if self.server_sock:
            try:
                self.server_sock.close()
            except Exception:
                pass

    def _run(self):
        try:
            self.server_sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            self.server_sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            self.server_sock.bind(("0.0.0.0", self.port))
            self.server_sock.listen(5)
            self.log(f"[Ağ Hub] P2P Paylaşım Portu dinleniyor: {self.port}")
            while self.running:
                try:
                    conn, addr = self.server_sock.accept()
                    t = threading.Thread(target=self._handle_client, args=(conn, addr), daemon=True)
                    t.start()
                except Exception:
                    break
        except Exception as e:
            self.log(f"[Ağ Hub] Port dinleme hatası: {e}")
        finally:
            self.running = False

    def _handle_client(self, conn: socket.socket, addr):
        try:
            self.log(f"[Ağ Hub] {addr[0]} bağlandı.")
            # Protocol:
            # First line: JSON header with action ("ping", "send_mod", "send_modpack", "chat")
            raw_header = conn.recv(4096).decode("utf-8", errors="ignore")
            if not raw_header:
                conn.close()
                return
            header_json = json.loads(raw_header)
            action = header_json.get("action")

            if action == "ping":
                reply = {"status": "ok", "app": "DorukLauncher", "version": "2.4.0"}
                conn.sendall((json.dumps(reply) + "\n").encode("utf-8"))
            elif action in ("send_file", "send_mod", "send_modpack"):
                file_name = header_json.get("file_name", "received_file.zip")
                file_size = header_json.get("file_size", 0)
                sender_name = header_json.get("sender", addr[0])

                # Confirm ready to receive
                conn.sendall(b"READY\n")

                # Destination folder
                incoming_dir = Path.home() / ".doruklauncher" / "received_files"
                incoming_dir.mkdir(parents=True, exist_ok=True)
                dest_path = incoming_dir / file_name

                # Receive stream
                received_bytes = 0
                with open(dest_path, "wb") as f:
                    while received_bytes < file_size:
                        chunk = conn.recv(min(65536, file_size - received_bytes))
                        if not chunk:
                            break
                        f.write(chunk)
                        received_bytes += len(chunk)

                conn.sendall(b"DONE\n")
                self.log(f"[Ağ Hub] '{file_name}' ({received_bytes} bayt) başarıyla {sender_name} tarafından gönderildi!")
                if self.on_file_received:
                    self.on_file_received(str(dest_path), file_name)
        except Exception as e:
            self.log(f"[Ağ Hub] İstemci veri hatası: {e}")
        finally:
            conn.close()


def send_file_to_friend(target_ip: str, target_port: int, file_path: str, sender_name: str, progress_cb=None, log_cb=None) -> bool:
    """Connects to friend's DorukLauncher instance and streams a mod or modpack file."""
    p = Path(file_path)
    if not p.exists():
        if log_cb:
            log_cb(f"[Hata] Gönderilecek dosya bulunamadı: {file_path}")
        return False

    file_size = p.stat().st_size
    header = {
        "action": "send_file",
        "file_name": p.name,
        "file_size": file_size,
        "sender": sender_name
    }

    try:
        if log_cb:
            log_cb(f"[Ağ Hub] {target_ip}:{target_port} adresine bağlanılıyor...")
        sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        sock.settimeout(10)
        sock.connect((target_ip, target_port))

        # Send header
        sock.sendall(json.dumps(header).encode("utf-8"))

        # Wait for READY
        resp = sock.recv(1024).strip()
        if resp != b"READY":
            if log_cb:
                log_cb(f"[Ağ Hub] Karşı taraf hazır yanıtı vermedi: {resp.decode()}")
            sock.close()
            return False

        # Send file in chunks
        sent_bytes = 0
        sock.settimeout(30)
        with open(p, "rb") as f:
            while True:
                chunk = f.read(65536)
                if not chunk:
                    break
                sock.sendall(chunk)
                sent_bytes += len(chunk)
                if progress_cb and file_size > 0:
                    progress_cb(int((sent_bytes / file_size) * 100))

        done_resp = sock.recv(1024).strip()
        sock.close()
        if done_resp == b"DONE":
            if log_cb:
                log_cb(f"[Ağ Hub] ✓ '{p.name}' arkadaşınıza başarıyla iletildi!")
            return True
    except Exception as e:
        if log_cb:
            log_cb(f"[Ağ Hub] Dosya gönderme hatası: {e}")
    return False


def ping_friend(target_ip: str, target_port: int, timeout=3) -> dict:
    """Pings a remote friend's DorukLauncher client to check online status."""
    try:
        sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        sock.settimeout(timeout)
        sock.connect((target_ip, target_port))
        sock.sendall(json.dumps({"action": "ping"}).encode("utf-8"))
        res = sock.recv(4096).decode("utf-8", errors="ignore")
        sock.close()
        return json.loads(res.strip())
    except Exception:
        return {"status": "offline"}


def get_public_ip() -> str:
    """Discovers external public IP address."""
    for service in ("https://api.ipify.org?format=json", "https://ipinfo.io/json", "https://ifconfig.me/ip"):
        try:
            req = urllib.request.Request(service, headers={"User-Agent": "DorukLauncher/2.4"})
            with urllib.request.urlopen(req, timeout=4) as resp:
                data = resp.read().decode("utf-8")
                if "{" in data:
                    j = json.loads(data)
                    return j.get("ip", "")
                return data.strip()
        except Exception:
            continue
    return "127.0.0.1"


def get_local_ip() -> str:
    """Returns local LAN IP."""
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.connect(("8.8.8.8", 80))
        ip = s.getsockname()[0]
        s.close()
        return ip
    except Exception:
        return "127.0.0.1"


# --- Dedicated Server Management ---

class DedicatedServerManager:
    """
    Manages downloading, configuring, and launching a local dedicated
    Minecraft multiplayer server (Fabric or Vanilla) with 1-click.
    """
    def __init__(self, log_cb: Optional[Callable[[str], None]] = None):
        self.log_cb = log_cb
        self.process = None
        self.server_thread = None

    def log(self, msg: str):
        if self.log_cb:
            self.log_cb(msg)

    def is_running(self) -> bool:
        return self.process is not None and self.process.poll() is None

    def setup_and_start(self, mc_version: str, loader: str = "fabric", ram_gb: int = 4, port: int = 25565, java_exe: str = "java"):
        if self.is_running():
            self.log("[Sunucu] Sunucu zaten çalışıyor!")
            return

        SERVER_DIR.mkdir(parents=True, exist_ok=True)

        # 1. Accept EULA
        eula_file = SERVER_DIR / "eula.txt"
        eula_file.write_text("eula=true\n", encoding="utf-8")

        # 2. Configure server.properties (offline mode / cracked support + custom port)
        props_file = SERVER_DIR / "server.properties"
        if not props_file.exists():
            default_props = (
                f"server-port={port}\n"
                f"online-mode=false\n"
                f"motd=\\u00a7bDorukLauncher \\u00a7aOrtak Sunucu\n"
                f"max-players=20\n"
                f"difficulty=normal\n"
                f"gamemode=survival\n"
                f"view-distance=10\n"
                f"enable-command-block=true\n"
            )
            props_file.write_text(default_props, encoding="utf-8")
        else:
            # Ensure online-mode=false
            text = props_file.read_text(encoding="utf-8")
            if "online-mode=true" in text:
                text = text.replace("online-mode=true", "online-mode=false")
                props_file.write_text(text, encoding="utf-8")

        # 3. Download Server JAR
        server_jar = SERVER_DIR / f"server_{loader}_{mc_version}.jar"
        if not server_jar.exists():
            self.log(f"[Sunucu] {loader.upper()} {mc_version} Sunucu JAR indiriliyor...")
            if loader == "fabric":
                try:
                    # Get fabric loader version
                    meta_url = f"https://meta.fabricmc.net/v2/versions/loader/{mc_version}"
                    req = urllib.request.Request(meta_url, headers={"User-Agent": "DorukLauncher/2.4"})
                    with urllib.request.urlopen(req, timeout=8) as r:
                        mdata = json.loads(r.read())
                        loader_ver = mdata[0]["loader"]["version"]
                    dl_url = f"https://meta.fabricmc.net/v2/versions/loader/{mc_version}/{loader_ver}/1.0.1/server/jar"
                except Exception:
                    dl_url = f"https://meta.fabricmc.net/v2/versions/loader/{mc_version}/0.16.10/1.0.1/server/jar"
            else:
                dl_url = f"https://meta.fabricmc.net/v2/versions/loader/{mc_version}/0.16.10/1.0.1/server/jar"

            try:
                req_jar = urllib.request.Request(dl_url, headers={"User-Agent": "DorukLauncher/2.4"})
                with urllib.request.urlopen(req_jar, timeout=25) as resp:
                    with open(server_jar, "wb") as f:
                        f.write(resp.read())
                self.log(f"[Sunucu] Sunucu JAR başarıyla hazırlandı: {server_jar.name}")
            except Exception as e:
                self.log(f"[Sunucu Hata] JAR indirilemedi: {e}")
                return

        # 4. Launch server process in background
        cmd = [
            java_exe,
            f"-Xmx{ram_gb}G",
            f"-Xms{max(1, ram_gb // 2)}G",
            "-jar",
            str(server_jar),
            "nogui"
        ]

        self.log(f"[Sunucu] Sunucu başlatılıyor ({java_exe}). Port: {port} (Cracked Açık)")
        self.log(f"[Sunucu] Arkadaşlarınızla aynı ağdaysanız yerel IP'nizle, uzaktan bağlanacaklarsa modeminize port açarak veya Hamachi/Radmin ile bağlanabilirler.\n")

        def run_srv():
            try:
                self.process = subprocess.Popen(
                    cmd,
                    cwd=str(SERVER_DIR),
                    stdout=subprocess.PIPE,
                    stderr=subprocess.STDOUT,
                    text=True,
                    bufsize=1
                )
                for line in iter(self.process.stdout.readline, ''):
                    if line:
                        self.log(f"[Sunucu Konsolu] {line.rstrip()}")
                self.process.stdout.close()
                self.process.wait()
                self.log("[Sunucu] Ortak sunucu durduruldu.")
            except Exception as e:
                self.log(f"[Sunucu Hata]: {e}")
            finally:
                self.process = None

        self.server_thread = threading.Thread(target=run_srv, daemon=True)
        self.server_thread.start()

    def stop(self):
        if self.process and self.process.poll() is None:
            self.log("[Sunucu] Sunucuya 'stop' komutu gönderiliyor...")
            try:
                self.process.terminate()
            except Exception:
                pass
            self.process = None
