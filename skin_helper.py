"""
DorukLauncher Skin & Cape Manager
Handles skin/cape downloading, parsing, 2D avatar rendering, and CustomSkinLoader installation.
"""

import os
import io
import shutil
import urllib.request
from pathlib import Path
from PIL import Image

CUSTOMSKINLOADER_URL = "https://cdn.modrinth.com/data/idMHQ4n2/versions/OLaesh5y/CustomSkinLoader_Universal-15.0.1.jar"

def fetch_skin_by_username(username: str, save_path: str) -> bool:
    """Downloads Minecraft skin for a given player username from Minotar."""
    username = username.strip()
    if not username:
        return False
    url = f"https://minotar.net/skin/{username}"
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "DorukLauncher/2.3"})
        with urllib.request.urlopen(req, timeout=10) as resp:
            data = resp.read()
            if len(data) > 200:
                os.makedirs(os.path.dirname(save_path), exist_ok=True)
                with open(save_path, "wb") as f:
                    f.write(data)
                return True
    except Exception as e:
        print(f"Skin indirme hatası ({username}): {e}")
    return False

def render_skin_preview(skin_path: str, model: str = "classic", scale: int = 8) -> bytes | None:
    """
    Renders a 2D composite front view of a Minecraft skin (64x64 or 64x32).
    Supports Classic (4px arms) and Slim / Alex (3px arms).
    Returns PNG bytes.
    """
    if not skin_path or not os.path.exists(skin_path):
        return None
    try:
        im = Image.open(skin_path).convert("RGBA")
        is_slim = (model.lower() == "slim")
        arm_w = 3 if is_slim else 4

        # Canvas is 16 wide (4 + 8 + 4) and 32 high
        canvas = Image.new("RGBA", (16, 32), (0, 0, 0, 0))

        # 1. Head (8x8 at 4, 0)
        head = im.crop((8, 8, 16, 16))
        canvas.paste(head, (4, 0))

        # 2. Head 2nd layer (Hat)
        head2 = im.crop((40, 8, 48, 16))
        canvas.paste(head2, (4, 0), head2)

        # 3. Torso / Body (8x12 at 4, 8)
        body = im.crop((20, 20, 28, 32))
        canvas.paste(body, (4, 8))
        if im.height >= 64:
            body2 = im.crop((20, 36, 28, 48))
            canvas.paste(body2, (4, 8), body2)

        # 4. Right Arm (arm_w x 12 at (4 - arm_w, 8))
        rarm_x = 4 - arm_w
        rarm = im.crop((44, 20, 44 + arm_w, 32))
        canvas.paste(rarm, (rarm_x, 8))
        if im.height >= 64:
            rarm2 = im.crop((44, 36, 44 + arm_w, 48))
            canvas.paste(rarm2, (rarm_x, 8), rarm2)

        # 5. Left Arm (arm_w x 12 at 12, 8)
        if im.height >= 64:
            larm = im.crop((36, 52, 36 + arm_w, 64))
            canvas.paste(larm, (12, 8))
            larm2 = im.crop((52, 52, 52 + arm_w, 64))
            canvas.paste(larm2, (12, 8), larm2)
        else:
            larm = rarm.transpose(Image.FLIP_LEFT_RIGHT)
            canvas.paste(larm, (12, 8))

        # 6. Right Leg (4x12 at 4, 20)
        rleg = im.crop((4, 20, 8, 32))
        canvas.paste(rleg, (4, 20))
        if im.height >= 64:
            rleg2 = im.crop((4, 36, 8, 48))
            canvas.paste(rleg2, (4, 20), rleg2)

        # 7. Left Leg (4x12 at 8, 20)
        if im.height >= 64:
            lleg = im.crop((20, 52, 24, 64))
            canvas.paste(lleg, (8, 20))
            lleg2 = im.crop((4, 52, 8, 64))
            canvas.paste(lleg2, (8, 20), lleg2)
        else:
            lleg = rleg.transpose(Image.FLIP_LEFT_RIGHT)
            canvas.paste(lleg, (8, 20))

        # Upscale with NEAREST filtering to keep crisp pixel-art look
        target_w = 16 * scale
        target_h = 32 * scale
        scaled = canvas.resize((target_w, target_h), Image.NEAREST)

        out_io = io.BytesIO()
        scaled.save(out_io, format="PNG")
        return out_io.getvalue()
    except Exception as e:
        print(f"Skin preview render hatası: {e}")
        return None

def render_cape_preview(cape_path: str, scale: int = 10) -> bytes | None:
    """
    Renders a 2D front preview of a Minecraft cape.
    Mojang standard cape front is 10 wide, 16 high at (1, 1, 11, 17).
    """
    if not cape_path or not os.path.exists(cape_path):
        return None
    try:
        im = Image.open(cape_path).convert("RGBA")
        w, h = im.size
        # Standard Mojang cape (64x32)
        if w >= 22 and h >= 17:
            # Mojang cape front is at (1, 1, 11, 17) -> 10x16
            front = im.crop((1, 1, 11, 17))
        else:
            front = im

        target_w = 10 * scale
        target_h = 16 * scale
        scaled = front.resize((target_w, target_h), Image.NEAREST)

        out_io = io.BytesIO()
        scaled.save(out_io, format="PNG")
        return out_io.getvalue()
    except Exception as e:
        print(f"Cape preview render hatası: {e}")
        return None

def apply_skin_and_cape_to_instance(inst_dir: Path, username: str, skin_path: str = "", cape_path: str = "", model: str = "classic", log_callback=None):
    """
    Applies custom skin and cape to an instance directory so that CustomSkinLoader can display them.
    Also ensures CustomSkinLoader is installed in the instance mods directory.
    """
    if not username:
        username = "DorukPlayer"
    username = username.strip()

    has_skin = skin_path and os.path.exists(skin_path)
    has_cape = cape_path and os.path.exists(cape_path)

    if not has_skin and not has_cape:
        return

    # 1. CustomSkinLoader expects:
    # <instance>/CustomSkinLoader/LocalSkin/skins/<username>.png
    # <instance>/CustomSkinLoader/LocalSkin/capes/<username>.png
    csl_skins = inst_dir / "CustomSkinLoader" / "LocalSkin" / "skins"
    csl_capes = inst_dir / "CustomSkinLoader" / "LocalSkin" / "capes"
    csl_skins.mkdir(parents=True, exist_ok=True)
    csl_capes.mkdir(parents=True, exist_ok=True)

    if has_skin:
        dest_skin = csl_skins / f"{username}.png"
        try:
            shutil.copy2(skin_path, dest_skin)
            if log_callback:
                log_callback(f"[Karakter] Skin başarıyla instance'a aktarıldı: {dest_skin.name}")
        except Exception as e:
            if log_callback:
                log_callback(f"[Karakter Hata] Skin kopyalanamadı: {e}")

    if has_cape:
        dest_cape = csl_capes / f"{username}.png"
        try:
            shutil.copy2(cape_path, dest_cape)
            if log_callback:
                log_callback(f"[Pelerin] Pelerin başarıyla instance'a aktarıldı: {dest_cape.name}")
        except Exception as e:
            if log_callback:
                log_callback(f"[Pelerin Hata] Pelerin kopyalanamadı: {e}")

    # 2. Ensure CustomSkinLoader mod jar is present in the mods directory
    mods_dir = inst_dir / "mods"
    mods_dir.mkdir(parents=True, exist_ok=True)
    csl_jar = mods_dir / "CustomSkinLoader_Universal-15.0.1.jar"
    if not csl_jar.exists():
        if log_callback:
            log_callback("[Karakter/Pelerin] Özel skin ve pelerinlerin görünmesi için CustomSkinLoader modu yükleniyor...")
        try:
            req = urllib.request.Request(CUSTOMSKINLOADER_URL, headers={"User-Agent": "DorukLauncher/2.3"})
            with urllib.request.urlopen(req, timeout=15) as resp:
                data = resp.read()
                with open(csl_jar, "wb") as f:
                    f.write(data)
            if log_callback:
                log_callback("[Karakter/Pelerin] CustomSkinLoader hazırlandı ve kuruldu!")
        except Exception as e:
            if log_callback:
                log_callback(f"[Karakter/Pelerin Uyarı] CustomSkinLoader indirilemedi: {e}")
