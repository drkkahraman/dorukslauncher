"""
DorukLauncher Modrinth API Integration
Handles searching, fetching versions, strict version matching,
metadata tracking, and auto-updating mods on version/loader switch.
"""

import os
import json
import urllib.parse
from pathlib import Path
import requests

MODRINTH_API = "https://api.modrinth.com/v2"
USER_AGENT = "DorukLauncher/2.4.0 (contact@doruklauncher.local)"
HEADERS = {"User-Agent": USER_AGENT}

def search_modrinth(query: str, project_type: str = "mod", loader: str = "fabric", mc_version: str = "1.21.11", limit: int = 20):
    """
    Search projects on Modrinth filtered by project_type, loader, and Minecraft version.
    """
    facets = [
        [f"project_type:{project_type}"]
    ]
    # Only mod projects have loader categories strictly enforced
    if project_type == "mod" and loader:
        facets.append([f"categories:{loader}"])
    elif project_type == "modpack" and loader:
        facets.append([f"categories:{loader}"])

    if mc_version and project_type not in ("modpack", "shader", "resourcepack"):
        facets.append([f"versions:{mc_version}"])

    facets_json = json.dumps(facets)
    params = {
        "query": query.strip(),
        "facets": facets_json,
        "limit": limit,
        "index": "relevance"
    }

    try:
        url = f"{MODRINTH_API}/search"
        res = requests.get(url, params=params, headers=HEADERS, timeout=12)
        hits = res.json().get("hits", []) if res.status_code == 200 else []
        return hits
    except Exception as e:
        print(f"Modrinth search error: {e}")
        return []

def get_project_download_file(project_id_or_slug: str, loader: str, mc_version: str, project_type: str = "mod"):
    """
    Finds the matching version download file for the selected loader and mc_version.
    Handles mods, shaders, and resourcepacks according to their respective compatibility rules.
    """
    try:
        url = f"{MODRINTH_API}/project/{project_id_or_slug}/version"
        params = {}
        if project_type == "mod" and loader:
            params["loaders"] = json.dumps([loader])
        if mc_version:
            params["game_versions"] = json.dumps([mc_version])

        res = requests.get(url, params=params, headers=HEADERS, timeout=12)
        versions = res.json() if res.status_code == 200 else []

        # If filtered query returned empty, try fetching all versions and finding best match
        if not versions:
            res_all = requests.get(url, headers=HEADERS, timeout=12)
            if res_all.status_code == 200:
                versions = res_all.json()

        if not versions:
            return None

        # Filter candidates
        matching_ver = None
        for v in versions:
            v_loaders = v.get("loaders", [])
            v_mc_versions = v.get("game_versions", [])

            if project_type == "mod":
                if loader and (loader not in v_loaders):
                    continue
                if mc_version and (mc_version not in v_mc_versions):
                    continue
            elif project_type == "shader":
                # Shaders are compatible with Iris, Oculus, or Optifine
                # If mc_version is specified, prefer version matching mc_version or broad compatibility
                if mc_version and v_mc_versions and (mc_version not in v_mc_versions):
                    # Check minor prefix match (e.g. 1.21.11 with 1.21 or 1.21.x)
                    mc_prefix = ".".join(mc_version.split(".")[:2])
                    if not any(v_mc.startswith(mc_prefix) for v_mc in v_mc_versions):
                        continue
            elif project_type == "resourcepack":
                # Texture packs often work across versions
                if mc_version and v_mc_versions and (mc_version not in v_mc_versions):
                    mc_prefix = ".".join(mc_version.split(".")[:2])
                    if not any(v_mc.startswith(mc_prefix) for v_mc in v_mc_versions):
                        continue

            elif project_type == "modpack":
                # For modpack, match loader if specified
                if loader and v_loaders and (loader not in v_loaders):
                    continue
                if mc_version and v_mc_versions and (mc_version not in v_mc_versions):
                    mc_prefix = ".".join(mc_version.split(".")[:2])
                    if not any(v_mc.startswith(mc_prefix) for v_mc in v_mc_versions):
                        continue

            matching_ver = v
            break

        # Fallback for shaders, resourcepacks or modpacks: pick latest released version if strict version wasn't found
        if not matching_ver and project_type in ("shader", "resourcepack", "modpack") and versions:
            matching_ver = versions[0]

        if not matching_ver:
            return None

        files = matching_ver.get("files", [])
        if not files:
            return None

        # For modpacks, prefer .mrpack file
        primary = next((f for f in files if f.get("filename", "").endswith(".mrpack")), None)
        if not primary:
            primary = next((f for f in files if f.get("primary", True)), files[0])

        return {
            "project_id": matching_ver.get("project_id", project_id_or_slug),
            "version_id": matching_ver.get("id"),
            "filename": primary.get("filename"),
            "url": primary.get("url"),
            "version_number": matching_ver.get("version_number"),
            "size": primary.get("size"),
            "game_versions": matching_ver.get("game_versions", []),
            "loaders": matching_ver.get("loaders", [])
        }
    except Exception as e:
        print(f"Modrinth version fetch error: {e}")
        return None

def download_modrinth_file(download_url: str, target_dir: Path, filename: str, progress_callback=None):
    """Downloads the file to target directory."""
    target_dir.mkdir(parents=True, exist_ok=True)
    target_path = target_dir / filename

    res = requests.get(download_url, headers=HEADERS, stream=True, timeout=25)
    res.raise_for_status()
    total_size = int(res.headers.get("content-length", 0))

    downloaded = 0
    with open(target_path, "wb") as f:
        for chunk in res.iter_content(chunk_size=8192):
            if chunk:
                f.write(chunk)
                downloaded += len(chunk)
                if progress_callback and total_size > 0:
                    progress_callback(int((downloaded / total_size) * 100))

    if progress_callback:
        progress_callback(100)
    return target_path

# --- Auto Sync & Auto-Update Engine ---

def get_installed_manifest_path(mods_dir: Path) -> Path:
    return mods_dir / "modrinth_manifest.json"

def load_manifest(mods_dir: Path) -> dict:
    m_path = get_installed_manifest_path(mods_dir)
    if m_path.exists():
        try:
            with open(m_path, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            pass
    return {}

def save_manifest(mods_dir: Path, manifest: dict):
    m_path = get_installed_manifest_path(mods_dir)
    try:
        with open(m_path, "w", encoding="utf-8") as f:
            json.dump(manifest, f, indent=2)
    except Exception as e:
        print(f"Save manifest error: {e}")

def register_installed_mod(mods_dir: Path, project_id: str, file_info: dict, project_type: str = "mod"):
    """Registers an installed mod into the manifest for auto-version updating."""
    manifest = load_manifest(mods_dir)
    manifest[project_id] = {
        "project_id": project_id,
        "project_type": project_type,
        "filename": file_info["filename"],
        "version_number": file_info.get("version_number", "")
    }
    save_manifest(mods_dir, manifest)

def auto_update_or_disable_mods_for_preset(mods_dir: Path, target_loader: str, target_mc_version: str, status_cb=None, prog_cb=None):
    """
    Iterates over all registered mods in mods_dir:
    - Queries Modrinth for the new loader and mc_version.
    - If found: downloads new compatible version and removes old one.
    - If not found: disables the mod (.jar -> .jar.disabled) to prevent game crashes!
    """
    manifest = load_manifest(mods_dir)
    if not manifest:
        return

    total = len(manifest)
    current = 0

    for project_id, info in list(manifest.items()):
        current += 1
        old_filename = info.get("filename")
        p_type = info.get("project_type", "mod")
        old_path = mods_dir / old_filename
        old_disabled_path = mods_dir / f"{old_filename}.disabled"

        if status_cb:
            status_cb(f"[{current}/{total}] Mod kontrol ediliyor: {old_filename}...")

        # Find version for new target
        file_info = get_project_download_file(project_id, target_loader, target_mc_version, project_type=p_type)

        if file_info:
            new_filename = file_info["filename"]
            # If a different version file is needed
            if new_filename != old_filename:
                if status_cb:
                    status_cb(f"{old_filename} -> {new_filename} sürümüne güncelleniyor...")

                # Remove old file or disabled file
                if old_path.exists():
                    old_path.unlink()
                if old_disabled_path.exists():
                    old_disabled_path.unlink()

                # Download new matching version
                download_modrinth_file(file_info["url"], mods_dir, new_filename)
                info["filename"] = new_filename
                info["version_number"] = file_info.get("version_number", "")
            else:
                # If was disabled, re-enable it
                if old_disabled_path.exists() and not old_path.exists():
                    old_disabled_path.rename(old_path)
        else:
            # Not supported on new version! Auto-disable to prevent crash!
            if old_path.exists():
                if status_cb:
                    status_cb(f"UYARI: {old_filename} {target_mc_version} desteklemiyor! Devre dışı bırakıldı.")
                old_path.rename(old_disabled_path)

        if prog_cb:
            prog_cb(int((current / total) * 100))

    save_manifest(mods_dir, manifest)


# --- Modpack Installation & Export Engine ---

import zipfile
import shutil

def install_modpack_mrpack(mrpack_path: Path, instance_dir: Path, status_cb=None, prog_cb=None) -> dict:
    """
    Extracts and installs a Modrinth .mrpack modpack into an instance directory.
    - Parses modrinth.index.json
    - Downloads all required mods into instance_dir/mods
    - Extracts overrides into instance_dir (config, defaultoptions, etc.)
    Returns metadata with {name, mc_version, loader}
    """
    instance_dir.mkdir(parents=True, exist_ok=True)
    mods_dir = instance_dir / "mods"
    mods_dir.mkdir(parents=True, exist_ok=True)

    if status_cb:
        status_cb("Modpack paketi açılıyor...")

    with zipfile.ZipFile(mrpack_path, "r") as zf:
        if "modrinth.index.json" not in zf.namelist():
            raise ValueError("Geçerli bir Modrinth modpack (.mrpack) dosyası değil! (modrinth.index.json bulunamadı)")

        index_data = json.loads(zf.read("modrinth.index.json").decode("utf-8"))
        pack_name = index_data.get("name", "Bilinmeyen Modpack")
        dependencies = index_data.get("dependencies", {})
        mc_ver = dependencies.get("minecraft", "1.20.1")
        loader = "fabric"
        if "forge" in dependencies:
            loader = "forge"
        elif "neoforge" in dependencies:
            loader = "neoforge"
        elif "fabric-loader" in dependencies:
            loader = "fabric"

        # 1. Extract overrides into instance_dir
        if status_cb:
            status_cb("Yapılandırma ve ayar dosyaları yükleniyor (overrides)...")

        for member in zf.namelist():
            if member.startswith("overrides/"):
                rel_path = member[len("overrides/"):]
                if not rel_path:
                    continue
                dest_file = instance_dir / rel_path
                if member.endswith("/"):
                    dest_file.mkdir(parents=True, exist_ok=True)
                else:
                    dest_file.parent.mkdir(parents=True, exist_ok=True)
                    with zf.open(member) as src, open(dest_file, "wb") as dst:
                        shutil.copyfileobj(src, dst)

        # 2. Download all declared mods
        files_list = index_data.get("files", [])
        total_files = len(files_list)
        current = 0

        for f_item in files_list:
            current += 1
            file_path = f_item.get("path", "")
            downloads = f_item.get("downloads", [])
            if not downloads:
                continue

            dl_url = downloads[0]
            target_dest = instance_dir / file_path
            target_dest.parent.mkdir(parents=True, exist_ok=True)

            file_name = target_dest.name
            if status_cb:
                status_cb(f"[{current}/{total_files}] Mod indiriliyor: {file_name}...")

            # Download file
            try:
                r = requests.get(dl_url, headers=HEADERS, timeout=25)
                if r.status_code == 200:
                    with open(target_dest, "wb") as mf:
                        mf.write(r.content)
            except Exception as dl_err:
                print(f"Mod download error for {file_name}: {dl_err}")

            if prog_cb and total_files > 0:
                prog_cb(int((current / total_files) * 100))

    if prog_cb:
        prog_cb(100)
    if status_cb:
        status_cb(f"✓ {pack_name} başarıyla kuruldu!")

    return {
        "name": pack_name,
        "mc_version": mc_ver,
        "loader": loader
    }


def export_profile_as_modpack(instance_dir: Path, output_zip_path: Path, pack_name: str, loader: str, mc_version: str):
    """
    Creates a standalone shareable modpack ZIP from the current profile instance.
    Includes:
    - mods/
    - config/
    - resourcepacks/
    - shaderpacks/
    - modpack.json metadata
    """
    output_zip_path.parent.mkdir(parents=True, exist_ok=True)

    metadata = {
        "name": pack_name,
        "loader": loader,
        "mc_version": mc_version,
        "format": "DorukLauncher-Modpack-v1"
    }

    folders_to_include = ["mods", "config", "resourcepacks", "shaderpacks", "defaultoptions"]

    with zipfile.ZipFile(output_zip_path, "w", zipfile.ZIP_DEFLATED) as zf:
        zf.writestr("modpack.json", json.dumps(metadata, indent=4))

        for folder_name in folders_to_include:
            folder_path = instance_dir / folder_name
            if folder_path.exists():
                for root, _, files in os.walk(folder_path):
                    for file in files:
                        full_path = Path(root) / file
                        rel_path = full_path.relative_to(instance_dir)
                        zf.write(full_path, arcname=str(rel_path))

    return output_zip_path
