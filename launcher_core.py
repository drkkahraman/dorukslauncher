"""
DorukLauncher Core Engine
Handles installation, mods management, settings, Java path detection and game launching.
"""

import os
import sys
import json
import uuid
import shutil
import subprocess
import threading
from pathlib import Path
import minecraft_launcher_lib as mll

# Base launcher directory in ~/.doruklauncher
DATA_DIR = Path.home() / ".doruklauncher"
CONFIG_FILE = DATA_DIR / "config.json"
MINECRAFT_DIR = DATA_DIR / ".minecraft"

VERSIONS_PRESETS = [
    {
        "id": "horizon-26.3",
        "name": "Horizon 26.3 (Rust Native - Ultra FPS)",
        "mc_version": "26.3",
        "loader": "horizon",
        "instance_name": "horizon_26_3"
    },
    {
        "id": "fabric-26.3",
        "name": "Fabric 26.3 (En Yeni Nesil Sürüm)",
        "mc_version": "26.3",
        "loader": "fabric",
        "instance_name": "fabric_26_3"
    },
    {
        "id": "fabric-26.2",
        "name": "Fabric 26.2 (Yeni Nesil)",
        "mc_version": "26.2",
        "loader": "fabric",
        "instance_name": "fabric_26_2"
    },
    {
        "id": "fabric-26.1.2",
        "name": "Fabric 26.1.2",
        "mc_version": "26.1.2",
        "loader": "fabric",
        "instance_name": "fabric_26_1_2"
    },
    {
        "id": "fabric-26.1",
        "name": "Fabric 26.1",
        "mc_version": "26.1",
        "loader": "fabric",
        "instance_name": "fabric_26_1"
    },
    {
        "id": "fabric-1.21.11",
        "name": "Fabric 1.21.11",
        "mc_version": "1.21.11",
        "loader": "fabric",
        "instance_name": "fabric_1_21_11"
    },
    {
        "id": "fabric-1.21.10",
        "name": "Fabric 1.21.10",
        "mc_version": "1.21.10",
        "loader": "fabric",
        "instance_name": "fabric_1_21_10"
    },
    {
        "id": "fabric-1.21.4-optifine",
        "name": "Fabric 1.21.4 + OptiFine & Shader Desteği (Önerilen)",
        "mc_version": "1.21.4",
        "loader": "fabric",
        "instance_name": "fabric_1_21_4_optifine",
        "optifine": True
    },
    {
        "id": "fabric-1.21.4",
        "name": "Fabric 1.21.4 (Saf Fabric)",
        "mc_version": "1.21.4",
        "loader": "fabric",
        "instance_name": "fabric_1_21_4"
    },
    {
        "id": "neoforge-1.21.1",
        "name": "NeoForge 1.21.1 (Zengin Mod Desteği)",
        "mc_version": "1.21.1",
        "loader": "neoforge",
        "instance_name": "neoforge_1_21_1"
    },
    {
        "id": "fabric-1.20.1",
        "name": "Fabric 1.20.1 (Popüler Kararlı)",
        "mc_version": "1.20.1",
        "loader": "fabric",
        "instance_name": "fabric_1_20_1"
    },
    {
        "id": "forge-1.20.1",
        "name": "Forge 1.20.1 (Geniş Mod Kütüphanesi)",
        "mc_version": "1.20.1",
        "loader": "forge",
        "instance_name": "forge_1_20_1"
    }
]

def detect_java_paths():
    """Detect available Java binaries on the system (Linux and macOS)."""
    java_candidates = [
        # Linux
        "/usr/lib/jvm/java-25-openjdk-amd64/bin/java",
        "/usr/lib/jvm/java-25/bin/java",
        str(DATA_DIR / "runtimes" / "java-25" / "bin" / "java"),
        "/usr/lib/jvm/java-21-openjdk-amd64/bin/java",
        "/usr/lib/jvm/java-1.21.0-openjdk-amd64/bin/java",
        "/usr/lib/jvm/java-17-openjdk-amd64/bin/java",
        "/usr/lib/jvm/java-1.17.0-openjdk-amd64/bin/java",
        "/usr/lib/jvm/java-11-openjdk-amd64/bin/java",
        "/usr/lib/jvm/java-8-openjdk-amd64/bin/java",
        # macOS Homebrew (Apple Silicon & Intel)
        "/opt/homebrew/opt/openjdk@25/bin/java",
        "/opt/homebrew/opt/openjdk@21/bin/java",
        "/opt/homebrew/opt/openjdk@17/bin/java",
        "/usr/local/opt/openjdk@25/bin/java",
        "/usr/local/opt/openjdk@21/bin/java",
        "/usr/local/opt/openjdk@17/bin/java",
        # macOS System JavaVirtualMachines
        "/Library/Java/JavaVirtualMachines/temurin-25.jdk/Contents/Home/bin/java",
        "/Library/Java/JavaVirtualMachines/temurin-21.jdk/Contents/Home/bin/java",
        "/Library/Java/JavaVirtualMachines/temurin-17.jdk/Contents/Home/bin/java",
        "/Library/Java/JavaVirtualMachines/zulu-25.jdk/Contents/Home/bin/java",
        "/Library/Java/JavaVirtualMachines/zulu-21.jdk/Contents/Home/bin/java",
        "/Library/Java/JavaVirtualMachines/zulu-17.jdk/Contents/Home/bin/java",
        # Windows Common Java Paths
        str(DATA_DIR / "runtimes" / "java-25" / "bin" / "java.exe"),
        r"C:\Program Files\Eclipse Adoptium\jdk-25.0.0-hotspot\bin\java.exe",
        r"C:\Program Files\Eclipse Adoptium\jdk-21.0.0-hotspot\bin\java.exe",
        r"C:\Program Files\Eclipse Adoptium\jdk-17.0.0-hotspot\bin\java.exe",
        r"C:\Program Files\Java\jdk-25\bin\java.exe",
        r"C:\Program Files\Java\jdk-21\bin\java.exe",
        r"C:\Program Files\Java\jdk-17\bin\java.exe",
        r"C:\Program Files\Microsoft\jdk-25\bin\java.exe",
        r"C:\Program Files\Microsoft\jdk-21\bin\java.exe",
        r"C:\Program Files\Microsoft\jdk-17\bin\java.exe",
        # Generic
        "javaw.exe",
        "java.exe",
        "/usr/bin/java",
        "java"
    ]
    found = []
    seen = set()

    # On macOS, check /usr/libexec/java_home
    if sys.platform == "darwin":
        for v in ["25", "21", "17"]:
            try:
                res = subprocess.run(["/usr/libexec/java_home", "-v", v], capture_output=True, text=True)
                if res.returncode == 0 and res.stdout.strip():
                    j_bin = os.path.join(res.stdout.strip(), "bin", "java")
                    if os.path.exists(j_bin) and j_bin not in seen:
                        seen.add(j_bin)
                        found.append(j_bin)
            except Exception:
                pass

    for j in java_candidates:
        if j == "java":
            resolved = shutil.which("java")
            if resolved and resolved not in seen:
                seen.add(resolved)
                found.append(resolved)
        elif os.path.exists(j) and os.access(j, os.X_OK):
            real = os.path.realpath(j)
            if real not in seen:
                seen.add(real)
                found.append(j)
    return found

def ensure_java_runtime(mc_version: str, status_callback=None, progress_callback=None):
    """
    Checks if a compatible Java runtime exists.
    If none exists on the system, automatically downloads Mojang's official Java runtime!
    """
    java_paths = detect_java_paths()
    need_21_or_25 = mc_version.startswith("1.21") or mc_version.startswith("26.")
    
    # 1. Check if a local Java meets requirement (prefer 25 or 21 for modern MC)
    for p in java_paths:
        if need_21_or_25 and ("25" in p or "java-25" in p or "21" in p or "java-21" in p):
            return p
        elif not need_21_or_25 and ("17" in p or "21" in p or "25" in p):
            return p

    # If any valid executable java exists
    for p in java_paths:
        if p != "java" and p != "java.exe" and p != "javaw.exe":
            if os.path.exists(p):
                return p

    # 2. Check if already downloaded in MINECRAFT_DIR/runtime
    runtime_name = "java-runtime-delta" if need_21_or_25 else "java-runtime-gamma"
    installed_exe = mll.runtime.get_executable_path(runtime_name, str(MINECRAFT_DIR))
    if installed_exe and os.path.exists(installed_exe):
        return installed_exe

    # 3. If no Java on the machine, automatically download official runtime
    if status_callback:
        status_callback(f"Sistemde Java bulunamadı. Resmi Minecraft Java ({runtime_name}) otomatik indiriliyor...")

    def set_status(s):
        if status_callback:
            status_callback(s)
    def set_prog(p):
        if progress_callback:
            progress_callback(p)

    cb = {
        "setStatus": set_status,
        "setProgress": set_prog,
        "setMax": lambda m: None
    }

    try:
        mll.runtime.install_jvm_runtime(runtime_name, str(MINECRAFT_DIR), callback=cb)
        downloaded_exe = mll.runtime.get_executable_path(runtime_name, str(MINECRAFT_DIR))
        if downloaded_exe and os.path.exists(downloaded_exe):
            return downloaded_exe
    except Exception as e:
        print(f"Java auto-download error: {e}")

    # Fallback to system command
    which_java = shutil.which("java")
    if which_java:
        return which_java
    return "java.exe" if sys.platform == "win32" else "java"

def get_best_java_for_version(mc_version: str):
    """Returns the best java path or system command."""
    return ensure_java_runtime(mc_version)

class LauncherConfig:
    def __init__(self):
        DATA_DIR.mkdir(parents=True, exist_ok=True)
        MINECRAFT_DIR.mkdir(parents=True, exist_ok=True)
        self.data = {
            "username": "",
            "ram_gb": 4,
            "selected_preset": "fabric-1.21.11",
            "jvm_arguments": "-XX:+UseG1GC -Dsun.rmi.dgc.server.gcInterval=2147483646 -XX:+UnlockExperimentalVMOptions -XX:G1NewSizePercent=20 -XX:G1ReservePercent=20 -XX:MaxGCPauseMillis=50 -XX:G1HeapRegionSize=32M",
            "custom_java": "",
            "custom_skin": "",
            "custom_cape": "",
            "skin_model": "classic"
        }
        self.load()

    def load(self):
        if CONFIG_FILE.exists():
            try:
                with open(CONFIG_FILE, "r", encoding="utf-8") as f:
                    saved = json.load(f)
                    if isinstance(saved, dict):
                        self.data.update(saved)
            except Exception as e:
                print(f"Config load error: {e}")

    def save(self):
        try:
            CONFIG_FILE.parent.mkdir(parents=True, exist_ok=True)
            tmp_file = CONFIG_FILE.with_suffix(".json.tmp")
            with open(tmp_file, "w", encoding="utf-8") as f:
                json.dump(self.data, f, indent=4, ensure_ascii=False)
            os.replace(tmp_file, CONFIG_FILE)
        except Exception as e:
            print(f"Config save error: {e}")

    def get(self, key, default=None):
        return self.data.get(key, default)

    def set(self, key, value):
        self.data[key] = value
        self.save()

def get_preset_mods_dir(preset_id: str) -> Path:
    """Returns the mods directory path for the given preset instance."""
    preset = next((p for p in VERSIONS_PRESETS if p["id"] == preset_id), None)
    if not preset:
        return MINECRAFT_DIR / "mods"
    inst_dir = DATA_DIR / "instances" / preset["instance_name"]
    mods_dir = inst_dir / "mods"
    mods_dir.mkdir(parents=True, exist_ok=True)
    return mods_dir

def get_preset_resourcepacks_dir(preset_id: str) -> Path:
    """Returns the resourcepacks directory path for the given preset instance."""
    preset = next((p for p in VERSIONS_PRESETS if p["id"] == preset_id), None)
    if not preset:
        return MINECRAFT_DIR / "resourcepacks"
    inst_dir = DATA_DIR / "instances" / preset["instance_name"]
    rp_dir = inst_dir / "resourcepacks"
    rp_dir.mkdir(parents=True, exist_ok=True)
    return rp_dir

def get_preset_shaderpacks_dir(preset_id: str) -> Path:
    """Returns the shaderpacks directory path for the given preset instance."""
    preset = next((p for p in VERSIONS_PRESETS if p["id"] == preset_id), None)
    if not preset:
        return MINECRAFT_DIR / "shaderpacks"
    inst_dir = DATA_DIR / "instances" / preset["instance_name"]
    sp_dir = inst_dir / "shaderpacks"
    sp_dir.mkdir(parents=True, exist_ok=True)
    return sp_dir

def get_installed_loader_version_id(preset: dict) -> str | None:
    """Checks if the version is already installed in MINECRAFT_DIR."""
    loader_type = preset["loader"]
    if loader_type == "horizon":
        horizon_bin = DATA_DIR / "instances" / preset["instance_name"] / "horizon-client"
        if horizon_bin.exists():
            return "horizon-26.3"
        # Also check global /home/admin/mc-cEdition
        alt_bin = Path("/home/admin/mc-cEdition/horizon-client")
        if alt_bin.exists():
            return "horizon-26.3"
        return None

    mc_ver = preset["mc_version"]
    loader = mll.mod_loader.get_mod_loader(loader_type)
    try:
        latest_loader = loader.get_latest_loader_version(mc_ver)
        installed_name = loader.get_installed_version(mc_ver, latest_loader)
        # Check if version json exists
        v_json = MINECRAFT_DIR / "versions" / installed_name / f"{installed_name}.json"
        if v_json.exists():
            return installed_name
    except Exception:
        pass
    
    # Check all installed versions
    installed_versions = mll.utils.get_installed_versions(str(MINECRAFT_DIR))
    for v in installed_versions:
        vid = v.get("id", "")
        if loader_type == "fabric" and "fabric-loader" in vid and mc_ver in vid:
            return vid
        if loader_type == "neoforge" and ("neoforge" in vid or "neo-forge" in vid) and (mc_ver in vid or "21.1." in vid):
            return vid
        if loader_type == "forge" and mc_ver in vid and "forge" in vid and "neoforge" not in vid:
            return vid
    return None

def install_preset(preset: dict, progress_callback, status_callback, java_path: str):
    """Installs the vanilla version and modloader with progress reporting."""
    loader_type = preset["loader"]
    if loader_type == "horizon":
        horizon_bin = DATA_DIR / "instances" / preset["instance_name"] / "horizon-client"
        if horizon_bin.exists():
            return "horizon-26.3"
        # Also check global /home/admin/mc-cEdition
        alt_bin = Path("/home/admin/mc-cEdition/horizon-client")
        if alt_bin.exists():
            return "horizon-26.3"
        return None

    mc_ver = preset["mc_version"]
    
    status_callback(f"{preset['name']} kuruluyor/kontrol ediliyor...")
    
    max_steps = 100
    current_step = 0

    def set_status(status_str: str):
        status_callback(status_str)

    def set_progress(val: int):
        progress_callback(min(100, max(0, val)))

    def set_max(m: int):
        nonlocal max_steps
        max_steps = m if m > 0 else 100

    callback_dict = {
        "setStatus": set_status,
        "setProgress": set_progress,
        "setMax": set_max
    }

    loader = mll.mod_loader.get_mod_loader(loader_type)
    
    # Step 1: Install modloader (which auto-installs vanilla MC)
    status_callback(f"Minecraft {mc_ver} ve {loader_type.capitalize()} kütüphaneleri indiriliyor...")
    installed_ver_id = loader.install(
        mc_ver,
        str(MINECRAFT_DIR),
        callback=callback_dict,
        java=java_path
    )
    status_callback("Kurulum tamamlandı!")
    progress_callback(100)
    return installed_ver_id

def launch_game(preset: dict, username: str, ram_gb: int, jvm_args: str, custom_java: str, log_callback, on_exit_callback):
    """Builds the launch command for offline/cracked mode and executes the game."""
    java_executable = custom_java if (custom_java and os.path.exists(custom_java)) else get_best_java_for_version(preset["mc_version"])
    
    # 1. Determine or install version
    installed_version_id = get_installed_loader_version_id(preset)
    if not installed_version_id:
        def prog(p):
            log_callback(f"[%{p}] İndirme sürüyor...")
        def stat(s):
            log_callback(f"[Durum] {s}")
        installed_version_id = install_preset(preset, prog, stat, java_executable)

    # 2. Setup instance game directory with isolated mods folder
    inst_dir = DATA_DIR / "instances" / preset["instance_name"]
    inst_dir.mkdir(parents=True, exist_ok=True)
    mods_dir = inst_dir / "mods"
    mods_dir.mkdir(parents=True, exist_ok=True)

    # 3. Setup Custom Skin & Cape if configured
    try:
        from skin_helper import apply_skin_and_cape_to_instance
        cfg = LauncherConfig()
        apply_skin_and_cape_to_instance(
            inst_dir=inst_dir,
            username=username,
            skin_path=cfg.get("custom_skin", ""),
            cape_path=cfg.get("custom_cape", ""),
            model=cfg.get("skin_model", "classic"),
            log_callback=log_callback
        )
    except Exception as se:
        log_callback(f"[Karakter/Pelerin Uyarı]: {se}")

    # Check if Microsoft account or offline
    clean_username = (username or "").strip()
    if not clean_username:
        raise ValueError("Geçerli bir oyuncu adı belirtilmedi.")

    acc_data = {}
    try:
        from advanced_features import AccountManager
        acc_data = AccountManager.get_account(clean_username) or AccountManager.get_active_account() or {}
        if (
            acc_data.get("type") == "microsoft"
            and acc_data.get("username", "").lower() == clean_username.lower()
            and acc_data.get("refresh_token")
        ):
            try:
                acc_data = AccountManager.refresh_microsoft_token(acc_data)
            except Exception as ref_err:
                log_callback(f"[Launcher] Microsoft oturumu yenilenemedi, mevcut belirteç kullanılacak: {ref_err}")
    except Exception:
        acc_data = {}

    if (
        acc_data.get("type") == "microsoft"
        and acc_data.get("username", "").lower() == clean_username.lower()
        and acc_data.get("token")
    ):
        clean_username = acc_data.get("username", clean_username)
        user_uuid = acc_data.get("uuid", "")
        user_token = acc_data.get("token", "0")
        log_callback(f"[Launcher] Microsoft Hesabı ile başlatılıyor: {clean_username}")
    else:
        user_uuid = str(uuid.uuid3(uuid.NAMESPACE_DNS, f"OfflinePlayer:{clean_username}"))
        user_token = "0"
        log_callback(f"[Launcher] Çevrimdışı / Cracked mod ile başlatılıyor: {clean_username}")

    options = {
        "username": clean_username,
        "uuid": user_uuid,
        "token": user_token,
        "launcherName": "DorukLauncher",
        "launcherVersion": "2.5.1",
        "gameDirectory": str(inst_dir),
        "jvmArguments": [
            f"-Xmx{ram_gb}G",
            f"-Xms{max(1, ram_gb // 2)}G",
        ] + [arg for arg in jvm_args.split() if arg.strip()]
    }

    log_callback(f"[Launcher] Java yolu: {java_executable}")
    log_callback(f"[Launcher] Kullanıcı Adı: {options['username']} (UUID: {user_uuid})")
    log_callback(f"[Launcher] Sürüm: {installed_version_id}")
    log_callback(f"[Launcher] Oyun Klasörü (Instance): {inst_dir}")
    log_callback(f"[Launcher] Mod Klasörü: {mods_dir}")

    # Check if horizon
    if preset.get("loader") == "horizon":
        horizon_bin = inst_dir / "horizon-client"
        if not horizon_bin.exists():
            horizon_bin = Path("/home/admin/mc-cEdition/horizon-client")
        resources_dir = inst_dir / ".local" / "horizon-client" / "26.3"
        if not resources_dir.exists():
            resources_dir = Path("/home/admin/mc-cEdition/.local/horizon-client/26.3")
        
        cmd = [str(horizon_bin), "--resources", str(resources_dir), "--name", options["username"]]
        log_callback(f"[Horizon] Komut: {' '.join(cmd)}")
    else:
        # Generate command
        cmd = mll.command.get_minecraft_command(installed_version_id, str(MINECRAFT_DIR), options)
    if preset.get("loader") != "horizon":
        cmd[0] = java_executable

    log_callback(f"[Launcher] Oyun başlatılıyor...\n")

    def run_process():
        try:
            process = subprocess.Popen(
                cmd,
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                text=True,
                bufsize=1,
                cwd=str(inst_dir)
            )
            for line in iter(process.stdout.readline, ''):
                if line:
                    log_callback(line.rstrip())
            process.stdout.close()
            ret = process.wait()
            log_callback(f"\n[Launcher] Minecraft kapatıldı (Çıkış Kodu: {ret}).")
        except Exception as e:
            log_callback(f"\n[Hata] Oyun başlatılamadı: {e}")
        finally:
            if on_exit_callback:
                on_exit_callback()

    thread = threading.Thread(target=run_process, daemon=True)
    thread.start()
