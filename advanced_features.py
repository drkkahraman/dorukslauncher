"""
DorukLauncher Advanced Features Module
Includes:
- Microsoft Account Device-Code Flow Authentication & Refresh
- Accounts Management (Offline & Microsoft)
- Discord Rich Presence (RPC)
- Server Status & Ping Tracker
- Horizon Mods & Shaders Manager
- Horizon Local Server Manager
- Crash Report & Error Log Analyzer
- World Backup (.zip) & Screenshot Gallery Manager
- JVM Flags Presets (Aikar's Flags, Shenandoah, ZGC, Minimal)
"""

import os
import sys
import json
import time
import socket
import struct
import shutil
import zipfile
import threading
import subprocess
from pathlib import Path
import requests

DATA_DIR = Path.home() / ".doruklauncher"
CONFIG_FILE = DATA_DIR / "config.json"
ACCOUNTS_FILE = DATA_DIR / "accounts.json"
HORIZON_DIR = Path("/home/admin/mc-cEdition")

# ==========================================
# 1. ACCOUNTS & MICROSOFT AUTHENTICATION
# ==========================================

CLIENT_ID = "c36a9fb6-4f2a-41ff-90bd-ae7cc92031eb"  # Public Minecraft Azure Client ID
INVALID_USERNAME_CHARS = set('/\\:*?"<>|')
DEFAULT_LEGACY_PLACEHOLDER = "DorukPlayer"


class AccountManager:
    """Manages offline and Microsoft accounts stored in accounts.json."""

    @staticmethod
    def validate_username(username: str):
        """Validates an offline Minecraft username. Returns (is_valid, cleaned_or_error)."""
        cleaned = (username or "").strip()
        if not cleaned:
            return False, "Kullanıcı adı boş olamaz."
        if len(cleaned) > 32:
            return False, "Kullanıcı adı en fazla 32 karakter olabilir."
        if any(ch.isspace() for ch in cleaned):
            return False, "Kullanıcı adı boşluk içeremez."
        if any(ch in INVALID_USERNAME_CHARS or ord(ch) < 32 for ch in cleaned):
            return False, "Kullanıcı adı geçersiz karakter içeriyor."
        return True, cleaned

    @staticmethod
    def _read_legacy_config_username() -> str:
        """Reads saved username from config.json when migrating to accounts.json."""
        if not CONFIG_FILE.exists():
            return ""
        try:
            with open(CONFIG_FILE, "r", encoding="utf-8") as f:
                cfg = json.load(f)
            if isinstance(cfg, dict):
                uname = str(cfg.get("username", "") or "").strip()
                if uname and uname != DEFAULT_LEGACY_PLACEHOLDER:
                    return uname
        except Exception:
            pass
        return ""

    @classmethod
    def _normalize_data(cls, raw):
        """Normalizes account storage structure and guarantees active points to an existing account."""
        if not isinstance(raw, dict):
            raw = {}

        cleaned_accounts = []
        seen_lower = {}
        for item in raw.get("accounts", []):
            if not isinstance(item, dict):
                continue
            uname = str(item.get("username", "") or "").strip()
            if not uname:
                continue
            acc_type = "microsoft" if item.get("type") == "microsoft" else "offline"
            normalized = dict(item)
            normalized["type"] = acc_type
            normalized["username"] = uname
            key = uname.lower()
            if key in seen_lower:
                # Prefer Microsoft entry if duplicate exists
                prev_idx = seen_lower[key]
                if acc_type == "microsoft" and cleaned_accounts[prev_idx].get("type") != "microsoft":
                    cleaned_accounts[prev_idx] = normalized
                continue
            seen_lower[key] = len(cleaned_accounts)
            cleaned_accounts.append(normalized)

        active = str(raw.get("active", "") or "").strip()
        if cleaned_accounts:
            exact = next((a["username"] for a in cleaned_accounts if a["username"] == active), None)
            if exact is None:
                ci = next((a["username"] for a in cleaned_accounts if a["username"].lower() == active.lower()), None)
                active = ci if ci is not None else cleaned_accounts[0]["username"]
            else:
                active = exact
        else:
            active = ""

        return {"active": active, "accounts": cleaned_accounts}

    @classmethod
    def load_accounts(cls):
        """Loads accounts from accounts.json, migrating from config.json on first run."""
        if not ACCOUNTS_FILE.exists():
            legacy_user = cls._read_legacy_config_username()
            if legacy_user:
                data = {
                    "active": legacy_user,
                    "accounts": [{"type": "offline", "username": legacy_user}]
                }
                cls.save_accounts(data)
                return data
            return {"active": "", "accounts": []}
        try:
            with open(ACCOUNTS_FILE, "r", encoding="utf-8") as f:
                raw = json.load(f)
            return cls._normalize_data(raw)
        except Exception:
            legacy_user = cls._read_legacy_config_username()
            if legacy_user:
                return {
                    "active": legacy_user,
                    "accounts": [{"type": "offline", "username": legacy_user}]
                }
            return {"active": "", "accounts": []}

    @classmethod
    def save_accounts(cls, data):
        """Atomically writes normalized accounts data to accounts.json."""
        normalized = cls._normalize_data(data)
        ACCOUNTS_FILE.parent.mkdir(parents=True, exist_ok=True)
        tmp_file = ACCOUNTS_FILE.with_suffix(".json.tmp")
        with open(tmp_file, "w", encoding="utf-8") as f:
            json.dump(normalized, f, indent=2, ensure_ascii=False)
        os.replace(tmp_file, ACCOUNTS_FILE)
        return normalized

    @classmethod
    def get_active_account(cls):
        """Returns the active account dict, or None if no accounts exist."""
        data = cls.load_accounts()
        active_name = data.get("active", "")
        if not active_name:
            return None
        for acc in data.get("accounts", []):
            if acc.get("username") == active_name:
                return acc
        return data["accounts"][0] if data.get("accounts") else None

    @classmethod
    def get_active_username(cls) -> str:
        acc = cls.get_active_account()
        return acc.get("username", "") if acc else ""

    @classmethod
    def get_account(cls, username: str):
        """Finds an account by exact or case-insensitive username."""
        target = (username or "").strip()
        if not target:
            return None
        data = cls.load_accounts()
        for acc in data.get("accounts", []):
            if acc.get("username") == target:
                return acc
        for acc in data.get("accounts", []):
            if acc.get("username", "").lower() == target.lower():
                return acc
        return None

    @classmethod
    def set_active_account(cls, username: str):
        """Sets the active account; creates an offline account if it doesn't exist yet."""
        ok, cleaned = cls.validate_username(username)
        if not ok:
            return ""
        data = cls.load_accounts()
        for acc in data.get("accounts", []):
            if acc.get("username") == cleaned or acc.get("username", "").lower() == cleaned.lower():
                data["active"] = acc["username"]
                cls.save_accounts(data)
                return acc["username"]
        data.setdefault("accounts", []).append({
            "type": "offline",
            "username": cleaned
        })
        data["active"] = cleaned
        cls.save_accounts(data)
        return cleaned

    @classmethod
    def add_offline_account(cls, username: str):
        """
        Adds a new offline account (or activates it if already present).
        Returns (ok: bool, message: str, account: dict | None, created_new: bool).
        """
        ok, cleaned = cls.validate_username(username)
        if not ok:
            return False, cleaned, None, False

        data = cls.load_accounts()
        for acc in data.get("accounts", []):
            if acc.get("username", "").lower() == cleaned.lower():
                # Update casing if it's an offline account and casing changed
                if acc.get("type") != "microsoft" and acc.get("username") != cleaned:
                    acc["username"] = cleaned
                data["active"] = acc["username"]
                cls.save_accounts(data)
                return True, f"'{acc['username']}' zaten listedeydi ve aktif oyuncu olarak seçildi.", acc, False

        new_acc = {
            "type": "offline",
            "username": cleaned
        }
        data.setdefault("accounts", []).append(new_acc)
        data["active"] = cleaned
        cls.save_accounts(data)
        return True, f"'{cleaned}' çevrimdışı oyuncu hesabı eklendi ve aktif edildi!", new_acc, True

    @classmethod
    def rename_offline_account(cls, old_username: str, new_username: str):
        """
        Renames an offline account and updates active selection if needed.
        Returns (ok: bool, message: str, updated_username: str).
        """
        old_clean = (old_username or "").strip()
        ok, new_clean = cls.validate_username(new_username)
        if not ok:
            return False, new_clean, old_clean

        data = cls.load_accounts()
        accounts = data.get("accounts", [])
        target_idx = None
        for i, acc in enumerate(accounts):
            if acc.get("username") == old_clean:
                target_idx = i
                break
        if target_idx is None:
            return False, f"'{old_clean}' hesabı bulunamadı.", old_clean

        if accounts[target_idx].get("type") == "microsoft":
            return False, "Microsoft hesaplarının kullanıcı adı buradan değiştirilemez.", old_clean

        # Check duplicate against OTHER accounts (allow changing casing of the same account)
        for i, acc in enumerate(accounts):
            if i != target_idx and acc.get("username", "").lower() == new_clean.lower():
                return False, f"'{acc.get('username')}' adında bir oyuncu zaten mevcut.", old_clean

        accounts[target_idx]["username"] = new_clean
        if data.get("active") == old_clean:
            data["active"] = new_clean
        cls.save_accounts(data)
        return True, f"Oyuncu adı '{old_clean}' -> '{new_clean}' olarak güncellendi.", new_clean

    @classmethod
    def remove_account(cls, username: str):
        """Removes an account and returns the newly active username (may be empty)."""
        target = (username or "").strip()
        data = cls.load_accounts()
        data["accounts"] = [a for a in data.get("accounts", []) if a.get("username") != target]
        if data.get("active") == target or not any(a.get("username") == data.get("active") for a in data["accounts"]):
            data["active"] = data["accounts"][0]["username"] if data["accounts"] else ""
        saved = cls.save_accounts(data)
        return saved.get("active", "")

    @classmethod
    def start_microsoft_device_code(cls, status_callback):
        """Starts Microsoft OAuth2 Device Code flow."""
        url = "https://login.microsoftonline.com/consumers/oauth2/v2.0/devicecode"
        data = {
            "client_id": CLIENT_ID,
            "scope": "XboxLive.SignIn XboxLive.offline_access"
        }
        res = requests.post(url, data=data, timeout=10)
        res.raise_for_status()
        code_data = res.json()
        return code_data

    @classmethod
    def poll_microsoft_device_code(cls, device_code, interval, expires_in, status_callback, done_callback, cancel_event=None):
        """Background poller for device code flow."""
        token_url = "https://login.microsoftonline.com/consumers/oauth2/v2.0/token"
        start_time = time.time()
        poll_interval = max(2, int(interval or 5))

        while time.time() - start_time < expires_in:
            if cancel_event is not None:
                if cancel_event.wait(poll_interval):
                    return
            else:
                time.sleep(poll_interval)
            if cancel_event is not None and cancel_event.is_set():
                return
            try:
                res = requests.post(token_url, data={
                    "client_id": CLIENT_ID,
                    "grant_type": "urn:ietf:params:oauth:grant-type:device_code",
                    "device_code": device_code
                }, timeout=10)
                tok_data = res.json()
                if "access_token" in tok_data:
                    status_callback("Microsoft girişi başarılı! Xbox doğrulanıyor...")
                    try:
                        profile = cls._complete_mc_auth(
                            tok_data["access_token"],
                            tok_data.get("refresh_token"),
                            status_callback
                        )
                        done_callback(True, profile)
                    except Exception as auth_err:
                        done_callback(False, f"Minecraft profili doğrulanamadı: {auth_err}")
                    return
                err = tok_data.get("error")
                if err == "authorization_pending":
                    continue
                elif err == "slow_down":
                    poll_interval += 5
                elif err in ("authorization_declined", "expired_token", "bad_verification_code"):
                    done_callback(False, f"Giriş reddedildi veya zaman aşımına uğradı ({err})")
                    return
            except Exception as e:
                status_callback(f"Bağlantı yeniden deneniyor... ({e})")
        done_callback(False, "Cihaz kodu zaman aşımına uğradı.")

    @classmethod
    def refresh_microsoft_token(cls, account: dict):
        """Refreshes an existing Microsoft account token using its stored refresh_token."""
        refresh_tok = account.get("refresh_token") if isinstance(account, dict) else None
        if not refresh_tok:
            return account
        token_url = "https://login.microsoftonline.com/consumers/oauth2/v2.0/token"
        res = requests.post(token_url, data={
            "client_id": CLIENT_ID,
            "grant_type": "refresh_token",
            "refresh_token": refresh_tok,
            "scope": "XboxLive.SignIn XboxLive.offline_access"
        }, timeout=10)
        res.raise_for_status()
        tok_data = res.json()
        if "access_token" not in tok_data:
            raise RuntimeError(tok_data.get("error_description") or "Microsoft token yenilenemedi.")
        profile = cls._complete_mc_auth(
            tok_data["access_token"],
            tok_data.get("refresh_token", refresh_tok),
            lambda _s: None
        )
        return cls.get_account(profile["username"]) or account

    @classmethod
    def _complete_mc_auth(cls, ms_token, refresh_token, status_callback):
        # 1. Xbox Live
        status_callback("Xbox Live oturumu açılıyor...")
        xbl_res = requests.post("https://user.auth.xboxlive.com/user/authenticate", json={
            "Properties": {
                "AuthMethod": "RPS",
                "SiteName": "user.auth.xboxlive.com",
                "RpsTicket": f"d={ms_token}"
            },
            "RelyingParty": "http://auth.xboxlive.com",
            "TokenType": "JWT"
        }, timeout=10).json()
        if "Token" not in xbl_res:
            raise RuntimeError("Xbox Live oturumu açılamadı.")
        xbl_token = xbl_res["Token"]
        user_hash = xbl_res["DisplayClaims"]["xui"][0]["uhs"]

        # 2. XSTS
        status_callback("XSTS güvenlik doğrulaması yapılıyor...")
        xsts_res = requests.post("https://xsts.auth.xboxlive.com/xsts/authorize", json={
            "Properties": {
                "SandboxId": "RETAIL",
                "UserTokens": [xbl_token]
            },
            "RelyingParty": "rp://api.minecraftservices.com/",
            "TokenType": "JWT"
        }, timeout=10).json()
        if "Token" not in xsts_res:
            xerr = xsts_res.get("XErr")
            if xerr == 2148916233:
                raise RuntimeError("Bu Microsoft hesabında Xbox profili bulunamadı.")
            if xerr == 2148916238:
                raise RuntimeError("Çocuk hesabı Xbox Aile grubuna eklenmelidir.")
            raise RuntimeError(f"XSTS doğrulaması başarısız (XErr: {xerr}).")
        xsts_token = xsts_res["Token"]

        # 3. Minecraft Login
        status_callback("Minecraft Hizmetlerine bağlanılıyor...")
        mc_login = requests.post("https://api.minecraftservices.com/authentication/login_with_xbox", json={
            "identityToken": f"XBL3.0 x={user_hash};{xsts_token}"
        }, timeout=10).json()
        if "access_token" not in mc_login:
            raise RuntimeError("Minecraft oturum belirteci alınamadı.")
        mc_token = mc_login["access_token"]

        # 4. Profile
        status_callback("Karakter profili alınıyor...")
        prof = requests.get("https://api.minecraftservices.com/minecraft/profile", headers={
            "Authorization": f"Bearer {mc_token}"
        }, timeout=10).json()
        if "name" not in prof:
            raise RuntimeError("Bu Microsoft hesabında Minecraft Java Edition profili bulunamadı.")

        mc_name = prof["name"]
        mc_uuid = prof.get("id", "")

        # Save to accounts.json
        data = cls.load_accounts()
        data["accounts"] = [
            a for a in data.get("accounts", [])
            if a.get("username", "").lower() != mc_name.lower()
        ]
        data["accounts"].append({
            "type": "microsoft",
            "username": mc_name,
            "uuid": mc_uuid,
            "token": mc_token,
            "refresh_token": refresh_token
        })
        data["active"] = mc_name
        cls.save_accounts(data)

        return {"username": mc_name, "uuid": mc_uuid, "token": mc_token}


# ==========================================
# 2. DISCORD RICH PRESENCE (RPC)
# ==========================================

class DiscordRPCManager:
    """Handles Discord Rich Presence in the background."""
    _client = None
    _enabled = True

    @classmethod
    def init(cls, client_id="1152000000000000000"):
        if cls._client:
            return
        def _connect():
            try:
                from pypresence import Presence
                cls._client = Presence(client_id)
                cls._client.connect()
                cls.update_idle()
            except Exception:
                cls._client = None
        threading.Thread(target=_connect, daemon=True).start()

    @classmethod
    def update_idle(cls):
        if not cls._client:
            return
        try:
            cls._client.update(
                state="Menüde geziniyor",
                details="DorukLauncher v2.5.2",
                large_image="icon",
                large_text="DorukLauncher Modern Minecraft",
                start=time.time()
            )
        except Exception:
            pass

    @classmethod
    def update_playing(cls, version_name, username):
        if not cls._client:
            return
        try:
            cls._client.update(
                state=f"Oyuncu: {username}",
                details=f"Oynuyor: {version_name}",
                large_image="icon",
                large_text="DorukLauncher",
                small_image="minecraft",
                small_text="Minecraft",
                start=time.time()
            )
        except Exception:
            pass

    @classmethod
    def close(cls):
        if cls._client:
            try:
                cls._client.close()
            except Exception:
                pass
            cls._client = None


# ==========================================
# 3. SERVER PING / STATUS TRACKER
# ==========================================

def ping_minecraft_server(host, port=25565, timeout=3.0):
    """Pings a Minecraft server using standard Server List Ping (SLP) protocol."""
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        s.settimeout(timeout)
        s.connect((host, port))

        # Handshake packet
        # Protocol version (-1 / 47 / 765), host, port, next state (1 for status)
        host_bytes = host.encode('utf-8')
        data = b'\x00\x00' + struct.pack('>B', len(host_bytes)) + host_bytes + struct.pack('>H', port) + b'\x01'
        packet = struct.pack('>B', len(data)) + data
        s.sendall(packet)

        # Status request packet
        s.sendall(b'\x01\x00')

        # Read response
        start_t = time.time()
        resp_len_b = s.recv(2)
        latency = int((time.time() - start_t) * 1000)

        # Read json
        raw = b""
        while True:
            chunk = s.recv(4096)
            if not chunk:
                break
            raw += chunk
            if b'}' in chunk:
                break
        s.close()

        # Find json in raw
        start_idx = raw.find(b'{')
        end_idx = raw.rfind(b'}')
        if start_idx != -1 and end_idx != -1:
            data_json = json.loads(raw[start_idx:end_idx+1].decode('utf-8', errors='ignore'))
            players = data_json.get("players", {})
            desc = data_json.get("description", "")
            if isinstance(desc, dict):
                desc = desc.get("text", "")
            return {
                "online": True,
                "latency_ms": latency if latency > 0 else 15,
                "version": data_json.get("version", {}).get("name", "Bilinmiyor"),
                "players_online": players.get("online", 0),
                "players_max": players.get("max", 0),
                "motd": desc
            }
    except Exception as e:
        return {"online": False, "error": str(e)}

    return {"online": False, "error": "Cevap alınamadı"}


# ==========================================
# 4. HORIZON MODS & SHADERS & LOCAL SERVER
# ==========================================

class HorizonManager:
    """Manages Horizon's native mods, shaders and local server hosting."""

    @staticmethod
    def _exe(base: str) -> str:
        return f"{base}.exe" if sys.platform == "win32" else base

    @classmethod
    def get_horizon_path(cls):
        inst_dir = DATA_DIR / "instances" / "horizon_26_3"
        if (inst_dir / cls._exe("horizon-client")).exists() or (inst_dir / cls._exe("horizon-server")).exists():
            return inst_dir
        if (HORIZON_DIR / cls._exe("horizon-client")).exists() or (HORIZON_DIR / cls._exe("horizon-server")).exists():
            return HORIZON_DIR
        return inst_dir

    @classmethod
    def get_mods_dir(cls):
        p = cls.get_horizon_path() / "mods"
        p.mkdir(parents=True, exist_ok=True)
        return p

    @classmethod
    def list_mods(cls):
        mods_dir = cls.get_mods_dir()
        return [f.name for f in mods_dir.iterdir() if f.suffix in (".hmod", ".zip", ".jar") or f.is_dir()]

    @classmethod
    def start_local_server(cls, world_name="ServerWorld", port=25565):
        """Starts horizon-server in the background."""
        h_dir = cls.get_horizon_path()
        server_bin = h_dir / cls._exe("horizon-server")
        if not server_bin.exists():
            return False, (
                f"{server_bin.name} dosyası bulunamadı. Önce 'Oyna' sekmesinden Horizon 26.3 "
                "sürümünü bir kez başlatarak Horizon dosyalarının otomatik indirilmesini sağlayın."
            )

        server_folder = h_dir / "local-server"
        server_folder.mkdir(parents=True, exist_ok=True)

        cmd = [str(server_bin), "--dir", str(server_folder), "init"]
        subprocess.run(cmd, cwd=str(h_dir), capture_output=True)

        # Launch server process
        cmd_start = [str(server_bin), "--dir", str(server_folder), "start"]
        subprocess.Popen(cmd_start, cwd=str(h_dir))
        return True, f"Horizon Sunucusu Başlatıldı! (Port: {port})"


# ==========================================
# 5. CRASH / HATA ANALİZ MOTORU
# ==========================================

class CrashAnalyzer:
    """Analyzes Minecraft / Horizon crash logs and provides friendly Turkish tips."""

    COMMON_PATTERNS = [
        ("OutOfMemoryError", "RAM Yetersiz: Ayarlar sekmesinden oyuna ayrılan RAM miktarını artırın (Örn: 4 GB veya 6 GB)."),
        ("JavaVersion", "Java Sürüm Uyuşmazlığı: Bu Minecraft sürümü için uygun Java sürümünü Ayarlar sayfasından seçin."),
        ("NoSuchMethodError", "Mod Sürüm Uyuşmazlığı: Yüklediğiniz modlardan biri mevcut Minecraft sürümüyle uyumsuz."),
        ("ClassNotFoundException", "Eksik Kütüphane / Mod Bağımlılığı: Modun çalışması için gereken temel bir mod (Fabric API vb.) eksik."),
        ("Vulkan", "Grafik Sürücüsü Hatası: Vulkan / OpenGL sürücünüzü güncelleyin veya dahili ekran kartı ayarlarını kontrol edin."),
        ("GLFW error 65542", "OpenGL 3.3 Hatası: Ekran kartınız gerekli OpenGL sürümünü desteklemiyor veya sürücüsü eksik."),
        ("Mixin apply failed", "Mod Çakışması: İki mod aynı oyun kodunu değiştirmeye çalışırken çakıştı. Son eklenen modları kontrol edin."),
    ]

    @classmethod
    def analyze_log(cls, log_text: str):
        detected_issues = []
        for pattern, solution in cls.COMMON_PATTERNS:
            if pattern.lower() in log_text.lower():
                detected_issues.append(solution)
        
        if not detected_issues:
            return "Kritik bilinen bir çökme deseni bulunamadı. Genel çökme meydana gelmiş olabilir."
        return "\n\n".join([f"⚠️ {iss}" for iss in detected_issues])


# ==========================================
# 6. DÜNYA (SAVES) VE EKRAN GÖRÜNTÜSÜ YÖNETİMİ
# ==========================================

class WorldAndMediaManager:
    """Manages world backups (.zip) and screenshots."""

    @staticmethod
    def get_saves_dir(instance_dir: Path):
        d = instance_dir / "saves"
        d.mkdir(parents=True, exist_ok=True)
        return d

    @staticmethod
    def get_screenshots_dir(instance_dir: Path):
        d = instance_dir / "screenshots"
        d.mkdir(parents=True, exist_ok=True)
        return d

    @classmethod
    def backup_world(cls, world_dir: Path, output_dir: Path):
        output_dir.mkdir(parents=True, exist_ok=True)
        zip_name = f"{world_dir.name}_backup_{int(time.time())}.zip"
        target_zip = output_dir / zip_name
        
        with zipfile.ZipFile(target_zip, 'w', zipfile.ZIP_DEFLATED) as z:
            for root, dirs, files in os.walk(world_dir):
                for f in files:
                    full = Path(root) / f
                    rel = full.relative_to(world_dir)
                    z.write(full, rel)
        return target_zip

    @classmethod
    def list_screenshots(cls, instance_dir: Path):
        s_dir = cls.get_screenshots_dir(instance_dir)
        return sorted([f for f in s_dir.glob("*.png")], key=lambda x: x.stat().st_mtime, reverse=True)


# ==========================================
# 7. JVM OPTİMİZASYON ÖNAYARLARI (PRESETS)
# ==========================================

JVM_OPTIMIZATION_PRESETS = {
    "Varsayılan": "",
    "Aikar's Flags (En Yüksek Performans & Akıcılık)": (
        "-XX:+UseG1GC -XX:+ParallelRefProcEnabled -XX:MaxGCPauseMillis=200 "
        "-XX:+UnlockExperimentalVMOptions -XX:+DisableExplicitGC -XX:+AlwaysPreTouch "
        "-XX:G1NewSizePercent=30 -XX:G1MaxNewSizePercent=40 -XX:G1ReservePercent=20 "
        "-XX:G1HeapWastePercent=5 -XX:G1MixedGCCountTarget=4 -XX:InitiatingHeapOccupancyPercent=15 "
        "-XX:G1MixedGCLiveThresholdPercent=90 -XX:G1RSetUpdatingPauseTimePercent=5 -XX:SurvivorRatio=32"
    ),
    "Shenandoah GC (Ultra Düşük Gecikme)": (
        "-XX:+UseShenandoahGC -XX:+UnlockExperimentalVMOptions -XX:ShenandoahGCMode=iu "
        "-XX:ShenandoahPacing=true -XX:+AlwaysPreTouch"
    ),
    "ZGC (Modern & Sıfır Takılma)": (
        "-XX:+UseZGC -XX:+ZGenerational -XX:+AlwaysPreTouch"
    ),
    "Düşük RAM Modu (2 GB - 3 GB için)": (
        "-XX:+UseSerialGC -XX:MinHeapFreeRatio=5 -XX:MaxHeapFreeRatio=10"
    )
}
