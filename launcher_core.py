"""
DorukLauncher Core Engine
Handles installation, mods management, settings, Java path detection and game launching.
"""

import os
import sys
import json
import uuid
import shutil
import hashlib
import tarfile
import zipfile
import platform
import subprocess
import threading
import urllib.request
from pathlib import Path
import minecraft_launcher_lib as mll

# Base launcher directory in ~/.doruklauncher
DATA_DIR = Path.home() / ".doruklauncher"
CONFIG_FILE = DATA_DIR / "config.json"
MINECRAFT_DIR = DATA_DIR / ".minecraft"
HORIZON_RELEASES_URL = "https://dl.playhorizon.dev/releases.json"
HORIZON_FALLBACK_TAG = "v0.2.97"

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

def _required_java_major(mc_version: str) -> int:
    if mc_version.startswith("26."):
        return 25
    if mc_version.startswith("1.21"):
        return 21
    return 17


def _probe_java_major(java_exe: str) -> int:
    """Returns detected Java major version (e.g. 25, 21, 17) or 0 if unknown."""
    try:
        kwargs = {"capture_output": True, "text": True, "timeout": 5}
        if sys.platform == "win32":
            kwargs["creationflags"] = 0x08000000  # CREATE_NO_WINDOW
        res = subprocess.run([java_exe, "-version"], **kwargs)
        out = (res.stdout or "") + "\n" + (res.stderr or "")
        for token in out.replace('"', ' ').split():
            parts = token.replace('-', '.').replace('+', '.').replace('_', '.').split('.')
            if parts and parts[0].isdigit():
                first = int(parts[0])
                if first == 1 and len(parts) > 1 and parts[1].isdigit():
                    return int(parts[1])
                if 8 <= first <= 40:
                    return first
    except Exception:
        pass
    return 0


def _download_adoptium_java25(status_callback=None, progress_callback=None) -> str | None:
    """Downloads official Eclipse Adoptium Temurin JDK 25 into DATA_DIR/runtimes/java-25."""
    os_name = "linux"
    if sys.platform == "darwin":
        os_name = "mac"
    elif sys.platform == "win32":
        os_name = "windows"

    machine = platform.machine().lower()
    arch = "aarch64" if ("arm" in machine or "aarch64" in machine) else "x64"

    dl_link = None
    try:
        api_url = "https://api.adoptium.net/v3/assets/latest/25/hotspot"
        req = urllib.request.Request(api_url, headers={"User-Agent": "DorukLauncher/2.5.2"})
        with urllib.request.urlopen(req, timeout=15) as resp:
            data = json.loads(resp.read().decode("utf-8"))
            for item in data:
                b = item.get("binary", {})
                if b.get("os") == os_name and b.get("architecture") == arch and b.get("image_type") == "jdk":
                    dl_link = b.get("package", {}).get("link")
                    break
    except Exception:
        dl_link = None

    if not dl_link:
        fallbacks = {
            ("linux", "x64"): "https://github.com/adoptium/temurin25-binaries/releases/download/jdk-25.0.4.1%2B1/OpenJDK25U-jdk_x64_linux_hotspot_25.0.4.1_1.tar.gz",
            ("windows", "x64"): "https://github.com/adoptium/temurin25-binaries/releases/download/jdk-25.0.4.1%2B1/OpenJDK25U-jdk_x64_windows_hotspot_25.0.4.1_1.zip",
            ("mac", "x64"): "https://github.com/adoptium/temurin25-binaries/releases/download/jdk-25.0.4.1%2B1/OpenJDK25U-jdk_x64_mac_hotspot_25.0.4.1_1.tar.gz",
        }
        dl_link = fallbacks.get((os_name, arch))
    if not dl_link:
        return None

    if status_callback:
        status_callback("Eclipse Adoptium Java 25 indiriliyor...")

    target_dir = DATA_DIR / "runtimes" / "java-25"
    target_dir.parent.mkdir(parents=True, exist_ok=True)
    ext = "zip" if os_name == "windows" else "tar.gz"
    temp_archive = DATA_DIR / "runtimes" / f"temurin-25.{ext}"

    def _reporthook(blocknum, blocksize, totalsize):
        if progress_callback and totalsize > 0:
            pct = min(90, max(5, int((blocknum * blocksize / totalsize) * 85)))
            progress_callback(pct)

    urllib.request.urlretrieve(dl_link, str(temp_archive), reporthook=_reporthook)

    extract_temp = DATA_DIR / "runtimes" / "temp_extract_25"
    if extract_temp.exists():
        shutil.rmtree(extract_temp, ignore_errors=True)
    extract_temp.mkdir(parents=True, exist_ok=True)

    try:
        if ext == "zip":
            with zipfile.ZipFile(temp_archive, "r") as zf:
                zf.extractall(extract_temp)
        else:
            with tarfile.open(temp_archive, "r:*") as tf:
                tf.extractall(extract_temp)

        if target_dir.exists():
            shutil.rmtree(target_dir, ignore_errors=True)
        target_dir.mkdir(parents=True, exist_ok=True)

        subdirs = [p for p in extract_temp.iterdir() if p.is_dir()]
        root_dir = subdirs[0] if subdirs else extract_temp
        if (root_dir / "Contents" / "Home").exists():
            root_dir = root_dir / "Contents" / "Home"
        for item in root_dir.iterdir():
            dest = target_dir / item.name
            if item.is_dir():
                shutil.copytree(item, dest, dirs_exist_ok=True)
            else:
                shutil.copy2(item, dest)
    finally:
        shutil.rmtree(extract_temp, ignore_errors=True)
        if temp_archive.exists():
            temp_archive.unlink()

    exe_name = "java.exe" if os_name == "windows" else "java"
    java_bin = target_dir / "bin" / exe_name
    if java_bin.exists():
        if os_name != "windows":
            for tool in ("java", "javac"):
                tp = target_dir / "bin" / tool
                if tp.exists():
                    try:
                        os.chmod(tp, 0o755)
                    except Exception:
                        pass
        return str(java_bin)
    return None


def get_local_java_summary(mc_version: str) -> str:
    """Fast local-only Java summary for UI display (never downloads anything)."""
    req_major = _required_java_major(mc_version)
    for p in detect_java_paths():
        if str(req_major) in p or (req_major <= 21 and ("25" in p or "21" in p)):
            return os.path.basename(p)
    runtime_name = (
        "java-runtime-epsilon" if req_major >= 25
        else ("java-runtime-delta" if req_major >= 21 else "java-runtime-gamma")
    )
    try:
        installed_exe = mll.runtime.get_executable_path(runtime_name, str(MINECRAFT_DIR))
        if installed_exe and os.path.exists(installed_exe):
            return f"Java {req_major} (Hazır)"
    except Exception:
        pass
    return f"Java {req_major} (Otomatik)"


def ensure_java_runtime(mc_version: str, status_callback=None, progress_callback=None):
    """
    Checks if a compatible Java runtime exists.
    If none exists on the system, automatically downloads Mojang's official Java runtime!
    """
    req_major = _required_java_major(mc_version)
    java_paths = detect_java_paths()

    # 1. Check if a local Java meets the required major version
    for p in java_paths:
        if req_major >= 25:
            if "25" in p or "java-25" in p or _probe_java_major(p) >= 25:
                return p
        elif req_major >= 21:
            if "25" in p or "java-25" in p or "21" in p or "java-21" in p or _probe_java_major(p) >= 21:
                return p
        else:
            if "17" in p or "21" in p or "25" in p or _probe_java_major(p) >= 17:
                return p

    # 2. Check if already downloaded in MINECRAFT_DIR/runtime
    if req_major >= 25:
        runtime_name = "java-runtime-epsilon"
    elif req_major >= 21:
        runtime_name = "java-runtime-delta"
    else:
        runtime_name = "java-runtime-gamma"

    try:
        installed_exe = mll.runtime.get_executable_path(runtime_name, str(MINECRAFT_DIR))
        if installed_exe and os.path.exists(installed_exe):
            return installed_exe
    except Exception:
        pass

    # 3. Automatically download official runtime
    if status_callback:
        status_callback(f"Java {req_major} bulunamadı. Resmi Minecraft Java ({runtime_name}) otomatik indiriliyor...")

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
        print(f"Java auto-download error ({runtime_name}): {e}")

    # 4. Fallback for Java 25: download Adoptium Temurin JDK 25
    if req_major >= 25:
        try:
            temurin = _download_adoptium_java25(status_callback=status_callback, progress_callback=progress_callback)
            if temurin and os.path.exists(temurin):
                return temurin
        except Exception as e:
            print(f"Adoptium Java 25 fallback error: {e}")

    # Fallback to any local java or system command
    for p in java_paths:
        if p not in ("java", "java.exe", "javaw.exe") and os.path.exists(p):
            return p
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

def _horizon_exe_name(base: str) -> str:
    return f"{base}.exe" if sys.platform == "win32" else base


def _is_horizon_resources_ready(resources_dir: Path | None) -> bool:
    if not resources_dir or not resources_dir.is_dir():
        return False
    return (resources_dir / "horizon-resources.json").is_file() or (resources_dir / "facts.json").is_file()


def _candidate_horizon_roots(preset: dict) -> list[Path]:
    inst_dir = DATA_DIR / "instances" / preset["instance_name"]
    candidates = [inst_dir]
    legacy_linux = Path("/home/admin/mc-cEdition")
    if legacy_linux.exists():
        candidates.append(legacy_linux)
    if sys.platform == "win32":
        local_app = os.environ.get("LOCALAPPDATA", "")
        if local_app:
            for sub in ("Horizon", "Horizon/current", "playhorizon", "playhorizon/current"):
                p = Path(local_app) / sub
                if p.exists():
                    candidates.append(p)
    elif sys.platform == "darwin":
        mac_base = Path.home() / "Library" / "Application Support" / "horizon"
        if mac_base.exists():
            candidates.extend([mac_base, mac_base / "current"])
    else:
        lin_base = Path.home() / ".local" / "share" / "horizon"
        if lin_base.exists():
            candidates.extend([lin_base, lin_base / "current"])
    return candidates


def find_horizon_installation(preset: dict):
    """
    Locates Horizon binary and prepared resources across supported paths.
    Returns (horizon_root: Path | None, horizon_bin: Path | None, resources_dir: Path | None, is_ready: bool).
    """
    mc_ver = preset.get("mc_version", "26.3")
    client_name = _horizon_exe_name("horizon-client")

    found_root = None
    found_bin = None
    found_resources = None

    for root in _candidate_horizon_roots(preset):
        bin_path = root / client_name
        res_dir = root / ".local" / "horizon-client" / mc_ver
        if bin_path.is_file() and _is_horizon_resources_ready(res_dir):
            return root, bin_path, res_dir, True
        if found_bin is None and bin_path.is_file():
            found_root = root
            found_bin = bin_path
        if found_resources is None and _is_horizon_resources_ready(res_dir):
            found_resources = res_dir

    is_ready = bool(found_bin and found_bin.is_file() and _is_horizon_resources_ready(found_resources))
    return found_root, found_bin, found_resources, is_ready


def _select_horizon_asset_name(platform_name: str | None = None, machine_name: str | None = None) -> str:
    plat = platform_name or sys.platform
    mach = (machine_name or platform.machine()).lower()
    is_arm = ("arm" in mach) or ("aarch64" in mach)
    if plat == "win32":
        return "horizon-windows-arm64.zip" if is_arm else "horizon-windows-x64.zip"
    if plat == "darwin":
        return "horizon-macos-arm64.zip" if is_arm else "horizon-macos-x64.zip"
    return "horizon-linux-x86_64.tar.gz"


def _resolve_horizon_download_url(asset_name: str, releases_data=None) -> tuple[str, str]:
    """
    Resolves (download_url, release_label) for the requested Horizon platform archive.
    Prefers the latest stable v* release and falls back to nightly.
    """
    if releases_data is None:
        try:
            req = urllib.request.Request(
                HORIZON_RELEASES_URL,
                headers={"User-Agent": "DorukLauncher/2.5.2"}
            )
            with urllib.request.urlopen(req, timeout=15) as resp:
                releases_data = json.loads(resp.read().decode("utf-8"))
        except Exception:
            releases_data = []

    if isinstance(releases_data, list):
        # 1. Prefer stable versioned game releases (e.g. v0.2.97)
        for rel in releases_data:
            tag = str(rel.get("tag_name", ""))
            if tag.startswith("v") and not rel.get("draft"):
                for asset in rel.get("assets", []):
                    if asset.get("name") == asset_name and asset.get("browser_download_url"):
                        return asset["browser_download_url"], tag
        # 2. Fall back to nightly release (covers windows-arm64 / macos-x64 too)
        for rel in releases_data:
            tag = str(rel.get("tag_name", ""))
            if tag == "nightly" and not rel.get("draft"):
                for asset in rel.get("assets", []):
                    if asset.get("name") == asset_name and asset.get("browser_download_url"):
                        return asset["browser_download_url"], tag

    # Direct fallback URL if catalog could not be queried
    fallback_tag = "nightly" if asset_name in ("horizon-windows-arm64.zip", "horizon-macos-x64.zip") else HORIZON_FALLBACK_TAG
    return f"https://dl.playhorizon.dev/{fallback_tag}/{asset_name}", fallback_tag


def _stream_download_file(url: str, dest_path: Path, progress_cb=None, start_pct: int = 0, end_pct: int = 100):
    dest_path.parent.mkdir(parents=True, exist_ok=True)
    tmp_path = dest_path.with_suffix(dest_path.suffix + ".part")
    req = urllib.request.Request(url, headers={"User-Agent": "DorukLauncher/2.5.2"})
    with urllib.request.urlopen(req, timeout=60) as resp, open(tmp_path, "wb") as out:
        total = int(resp.headers.get("Content-Length", 0) or 0)
        downloaded = 0
        while True:
            chunk = resp.read(65536)
            if not chunk:
                break
            out.write(chunk)
            downloaded += len(chunk)
            if progress_cb and total > 0:
                pct = start_pct + int((downloaded / total) * (end_pct - start_pct))
                progress_cb(min(end_pct, max(start_pct, pct)))
    os.replace(tmp_path, dest_path)


def _extract_horizon_archive(archive_path: Path, target_dir: Path):
    """Extracts a Horizon .zip or .tar.gz archive into target_dir without deleting user saves."""
    target_dir.mkdir(parents=True, exist_ok=True)
    extract_tmp = target_dir / "_horizon_extract_tmp"
    if extract_tmp.exists():
        shutil.rmtree(extract_tmp, ignore_errors=True)
    extract_tmp.mkdir(parents=True, exist_ok=True)

    try:
        if str(archive_path).endswith(".zip"):
            with zipfile.ZipFile(archive_path, "r") as zf:
                zf.extractall(extract_tmp)
        else:
            with tarfile.open(archive_path, "r:*") as tf:
                tf.extractall(extract_tmp)

        entries = [p for p in extract_tmp.iterdir() if p.name != "__MACOSX"]
        src_root = entries[0] if (len(entries) == 1 and entries[0].is_dir()) else extract_tmp

        preserve_user_items = {"saves", "screenshots", "options.txt", "servers.dat", "command_history.txt"}
        for item in src_root.iterdir():
            dest = target_dir / item.name
            if item.name in preserve_user_items and dest.exists():
                continue
            if item.is_dir():
                shutil.copytree(item, dest, dirs_exist_ok=True)
            else:
                shutil.copy2(item, dest)
    finally:
        shutil.rmtree(extract_tmp, ignore_errors=True)

    if sys.platform != "win32":
        for exe in ("horizon-client", "horizon-prepare", "horizon-server", "horizon-ctl"):
            p = target_dir / exe
            if p.is_file():
                try:
                    os.chmod(p, 0o755)
                except Exception:
                    pass


def _file_sha1(path: Path) -> str:
    h = hashlib.sha1()
    with open(path, "rb") as f:
        while True:
            b = f.read(131072)
            if not b:
                break
            h.update(b)
    return h.hexdigest()


def _run_horizon_prepare_cmd(cmd: list[str], cwd: Path, java_exe: str, log_cb):
    env = os.environ.copy()
    if java_exe and os.path.exists(java_exe):
        java_bin_dir = Path(java_exe).resolve().parent
        java_home = java_bin_dir.parent
        env["JAVA_HOME"] = str(java_home)
        env["PATH"] = str(java_bin_dir) + os.pathsep + env.get("PATH", "")

    kwargs = {
        "stdout": subprocess.PIPE,
        "stderr": subprocess.STDOUT,
        "text": True,
        "bufsize": 1,
        "cwd": str(cwd),
        "env": env,
    }
    if sys.platform == "win32":
        kwargs["creationflags"] = 0x08000000  # CREATE_NO_WINDOW

    tail_lines = []
    proc = subprocess.Popen(cmd, **kwargs)
    for line in iter(proc.stdout.readline, ""):
        clean = line.rstrip()
        if clean:
            tail_lines.append(clean)
            if len(tail_lines) > 25:
                tail_lines.pop(0)
            if log_cb:
                log_cb(f"[Horizon-Prepare] {clean}")
    proc.stdout.close()
    ret = proc.wait()
    return ret, tail_lines


def install_horizon_preset(preset: dict, progress_callback, status_callback, log_callback=None) -> str:
    """
    Automatically downloads Horizon binaries for the current OS and prepares
    Minecraft 26.3 resources so Horizon works out of the box on Windows, Linux, and macOS.
    """
    def _log(msg: str):
        if log_callback:
            log_callback(msg)

    def _status(msg: str):
        if status_callback:
            status_callback(msg)
        _log(f"[Horizon] {msg}")

    def _prog(val: int):
        if progress_callback:
            progress_callback(min(100, max(0, int(val))))

    mc_ver = preset.get("mc_version", "26.3")
    inst_dir = DATA_DIR / "instances" / preset["instance_name"]
    inst_dir.mkdir(parents=True, exist_ok=True)

    root, client_bin, resources_dir, is_ready = find_horizon_installation(preset)
    if is_ready:
        _prog(100)
        return f"horizon-{mc_ver}"

    horizon_root = root if (root and client_bin and client_bin.is_file()) else inst_dir
    client_path = horizon_root / _horizon_exe_name("horizon-client")
    prepare_path = horizon_root / _horizon_exe_name("horizon-prepare")

    # Step 1: Download Horizon binaries if missing
    if not client_path.is_file() or not prepare_path.is_file():
        asset_name = _select_horizon_asset_name()
        dl_url, rel_tag = _resolve_horizon_download_url(asset_name)
        _status(f"Horizon ({rel_tag}) indiriliyor: {asset_name}...")
        _prog(5)
        archive_path = inst_dir / asset_name
        try:
            _stream_download_file(dl_url, archive_path, progress_cb=_prog, start_pct=5, end_pct=38)
            _status("Horizon dosyaları çıkartılıyor...")
            _extract_horizon_archive(archive_path, inst_dir)
        finally:
            if archive_path.exists():
                try:
                    archive_path.unlink()
                except Exception:
                    pass
        horizon_root = inst_dir
        client_path = horizon_root / _horizon_exe_name("horizon-client")
        prepare_path = horizon_root / _horizon_exe_name("horizon-prepare")
        if not client_path.is_file():
            raise FileNotFoundError(
                f"Horizon indirildi ancak '{client_path.name}' bulunamadı. "
                f"Lütfen internet bağlantınızı kontrol edip tekrar deneyin."
            )
        _prog(40)

    # Step 2: Prepare Horizon resources from Minecraft 26.3 if missing
    target_resources = horizon_root / ".local" / "horizon-client" / mc_ver
    if not _is_horizon_resources_ready(target_resources):
        if not prepare_path.is_file():
            raise FileNotFoundError(
                f"Horizon kaynak hazırlayıcı ('{prepare_path.name}') bulunamadı."
            )

        # 2a. Ensure Vanilla Minecraft 26.3 is installed in MINECRAFT_DIR
        ver_json_path = MINECRAFT_DIR / "versions" / mc_ver / f"{mc_ver}.json"
        ver_jar_path = MINECRAFT_DIR / "versions" / mc_ver / f"{mc_ver}.jar"
        if not ver_json_path.is_file() or not ver_jar_path.is_file():
            _status(f"Horizon için Minecraft {mc_ver} temel dosyaları indiriliyor...")
            mc_max = 100

            def _mc_set_max(m):
                nonlocal mc_max
                mc_max = m if m and m > 0 else 100

            def _mc_set_prog(v):
                ratio = min(1.0, max(0.0, float(v) / float(mc_max)))
                _prog(40 + int(ratio * 20))

            mll.install.install_minecraft_version(
                mc_ver,
                str(MINECRAFT_DIR),
                callback={
                    "setStatus": lambda s: status_callback(f"Minecraft {mc_ver}: {s}") if status_callback else None,
                    "setProgress": _mc_set_prog,
                    "setMax": _mc_set_max,
                }
            )
        _prog(60)

        # 2b. Download official Minecraft 26.3 server.jar referenced by 26.3.json
        with open(ver_json_path, "r", encoding="utf-8") as f:
            ver_meta = json.load(f)
        srv_info = ver_meta.get("downloads", {}).get("server", {})
        srv_url = srv_info.get("url")
        srv_sha1 = srv_info.get("sha1", "")
        if not srv_url:
            raise RuntimeError(f"Minecraft {mc_ver}.json içinde server.jar indirme adresi bulunamadı.")

        server_jar = horizon_root / f"server-{mc_ver}.jar"
        need_srv = True
        if server_jar.is_file():
            if not srv_sha1 or _file_sha1(server_jar).lower() == srv_sha1.lower():
                need_srv = False
        if need_srv:
            _status(f"Minecraft {mc_ver} sunucu dosyası (server.jar) indiriliyor...")
            _stream_download_file(srv_url, server_jar, progress_cb=_prog, start_pct=60, end_pct=72)
        _prog(72)

        # 2c. Ensure Java 25 runtime is available for horizon-prepare
        _status("Horizon hazırlığı için Java 25 kontrol ediliyor...")
        java25_exe = ensure_java_runtime(
            mc_ver,
            status_callback=lambda s: status_callback(s) if status_callback else None,
            progress_callback=lambda p: _prog(72 + int(p * 0.08))
        )
        _log(f"[Horizon] Hazırlık Java yolu: {java25_exe}")
        _prog(80)

        # 2d. Run horizon-prepare --prepare
        _status(f"Horizon {mc_ver} kaynakları hazırlanıyor (ilk seferde 1-2 dakika sürebilir)...")
        prep_cmd = [
            str(prepare_path),
            "--prepare",
            "--server-jar", str(server_jar),
            "--minecraft-dir", str(MINECRAFT_DIR),
            "--root", str(horizon_root),
        ]
        _log(f"[Horizon] Komut: {' '.join(prep_cmd)}")
        ret, tail = _run_horizon_prepare_cmd(prep_cmd, horizon_root, java25_exe, log_callback)
        if ret != 0 or not _is_horizon_resources_ready(target_resources):
            detail = "\n".join(tail[-5:]) if tail else f"Çıkış kodu: {ret}"
            raise RuntimeError(f"Horizon kaynakları hazırlanamadı:\n{detail}")
        _prog(94)

        # 2e. Copy sounds (optional, non-fatal)
        _status("Horizon ses dosyaları aktarılıyor...")
        sounds_cmd = [
            str(prepare_path),
            "sounds",
            "--minecraft-dir", str(MINECRAFT_DIR),
            "--root", str(horizon_root),
        ]
        s_ret, _ = _run_horizon_prepare_cmd(sounds_cmd, horizon_root, java25_exe, log_callback)
        if s_ret != 0:
            _log("[Horizon Uyarı] Ses dosyaları kopyalanamadı, oyun yine de başlatılacak.")

    _status("Horizon kurulumu tamamlandı!")
    _prog(100)
    return f"horizon-{mc_ver}"


def get_installed_loader_version_id(preset: dict) -> str | None:
    """Checks if the version is already installed in MINECRAFT_DIR."""
    loader_type = preset["loader"]
    if loader_type == "horizon":
        _root, _bin, _res, is_ready = find_horizon_installation(preset)
        return f"horizon-{preset.get('mc_version', '26.3')}" if is_ready else None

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

def install_preset(preset: dict, progress_callback, status_callback, java_path: str, log_callback=None):
    """Installs the vanilla version and modloader with progress reporting."""
    loader_type = preset["loader"]
    if loader_type == "horizon":
        return install_horizon_preset(
            preset,
            progress_callback=progress_callback,
            status_callback=status_callback,
            log_callback=log_callback,
        )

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
    is_horizon = preset.get("loader") == "horizon"
    if is_horizon:
        java_executable = ""
    else:
        java_executable = custom_java if (custom_java and os.path.exists(custom_java)) else get_best_java_for_version(preset["mc_version"])
    
    # 1. Determine or install version
    installed_version_id = get_installed_loader_version_id(preset)
    if not installed_version_id:
        def prog(p):
            log_callback(f"[%{p}] İndirme sürüyor...")
        def stat(s):
            log_callback(f"[Durum] {s}")
        installed_version_id = install_preset(preset, prog, stat, java_executable, log_callback=log_callback)

    # 2. Setup instance game directory with isolated mods folder
    inst_dir = DATA_DIR / "instances" / preset["instance_name"]
    inst_dir.mkdir(parents=True, exist_ok=True)
    mods_dir = inst_dir / "mods"
    mods_dir.mkdir(parents=True, exist_ok=True)

    # 3. Setup Custom Skin & Cape if configured (Java editions)
    if not is_horizon:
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
        "launcherVersion": "2.5.2",
        "gameDirectory": str(inst_dir),
        "jvmArguments": [
            f"-Xmx{ram_gb}G",
            f"-Xms{max(1, ram_gb // 2)}G",
        ] + [arg for arg in jvm_args.split() if arg.strip()]
    }

    if not is_horizon:
        log_callback(f"[Launcher] Java yolu: {java_executable}")
    log_callback(f"[Launcher] Kullanıcı Adı: {options['username']} (UUID: {user_uuid})")
    log_callback(f"[Launcher] Sürüm: {installed_version_id}")
    log_callback(f"[Launcher] Oyun Klasörü (Instance): {inst_dir}")
    log_callback(f"[Launcher] Mod Klasörü: {mods_dir}")

    # Check if horizon
    if is_horizon:
        _h_root, horizon_bin, resources_dir, is_ready = find_horizon_installation(preset)
        if not is_ready or not horizon_bin or not resources_dir:
            raise FileNotFoundError(
                "Horizon kurulum dosyaları veya hazırlanmış 26.3 kaynakları bulunamadı. "
                "İnternet bağlantınızı kontrol edip tekrar başlatmayı deneyin."
            )
        cmd = [str(horizon_bin), "--resources", str(resources_dir), "--name", options["username"]]
        log_callback(f"[Horizon] İstemci: {horizon_bin}")
        log_callback(f"[Horizon] Kaynaklar: {resources_dir}")
        log_callback(f"[Horizon] Komut: {' '.join(cmd)}")
    else:
        # Generate command
        cmd = mll.command.get_minecraft_command(installed_version_id, str(MINECRAFT_DIR), options)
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
