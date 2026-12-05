"""
DorukLauncher - Premium Modern Desktop Client
High performance, smooth animations, fluid sidebar navigation,
Modrinth Store (1-Click Install for Mods, Shaders, Resource Packs),
Drag & Drop manager for Local Files,
Cracked UUID management, and live logging.
"""

import os
import sys
import shutil
import subprocess
import threading
from pathlib import Path
try:
    from PyQt6.QtWidgets import (
        QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
        QLabel, QLineEdit, QComboBox, QPushButton, QProgressBar,
        QTextEdit, QSlider, QFileDialog, QListWidget,
        QListWidgetItem, QMessageBox, QFrame, QStackedWidget, QDialog, QInputDialog,
        QButtonGroup, QTabWidget, QScrollArea, QRadioButton
    )
    from PyQt6.QtCore import Qt, QThread, pyqtSignal
    from PyQt6.QtGui import QColor, QFont, QDragEnterEvent, QDropEvent, QIcon, QPixmap
except ImportError:
    from PyQt5.QtWidgets import (
        QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
        QLabel, QLineEdit, QComboBox, QPushButton, QProgressBar,
        QTextEdit, QSlider, QFileDialog, QListWidget,
        QListWidgetItem, QMessageBox, QFrame, QStackedWidget, QDialog, QInputDialog,
        QButtonGroup, QTabWidget, QScrollArea, QRadioButton
    )
    from PyQt5.QtCore import Qt, QThread, pyqtSignal
    from PyQt5.QtGui import QColor, QFont, QDragEnterEvent, QDropEvent, QIcon, QPixmap
    # Compatibility shim for Qt6 enums in Qt5
    if not hasattr(Qt, 'AlignmentFlag'):
        Qt.AlignmentFlag = Qt
    if not hasattr(Qt, 'CursorShape'):
        Qt.CursorShape = Qt
    if not hasattr(Qt, 'Orientation'):
        Qt.Orientation = Qt
    if not hasattr(Qt, 'ItemDataRole'):
        Qt.ItemDataRole = Qt
    if not hasattr(Qt, 'TextInteractionFlag'):
        Qt.TextInteractionFlag = Qt
    if not hasattr(QMessageBox, 'StandardButton'):
        QMessageBox.StandardButton = QMessageBox


from advanced_features import (
    AccountManager, DiscordRPCManager, ping_minecraft_server,
    HorizonManager, CrashAnalyzer, WorldAndMediaManager,
    JVM_OPTIMIZATION_PRESETS
)
from launcher_core import (
    LauncherConfig, VERSIONS_PRESETS, get_preset_mods_dir,
    get_preset_resourcepacks_dir, get_preset_shaderpacks_dir,
    get_installed_loader_version_id, install_preset, launch_game,
    detect_java_paths, get_best_java_for_version, ensure_java_runtime,
    get_local_java_summary, find_horizon_installation,
    DATA_DIR, MINECRAFT_DIR
)
from modrinth_api import (
    search_modrinth, get_project_download_file, download_modrinth_file,
    register_installed_mod, auto_update_or_disable_mods_for_preset,
    install_modpack_mrpack, export_profile_as_modpack
)
from skin_helper import (
    fetch_skin_by_username, render_skin_preview, render_cape_preview
)

PREMIUM_STYLE = """
/* Global Reset & Base */
QMainWindow, QDialog {
    background-color: #0b0f19;
}
QWidget {
    color: #e2e8f0;
    font-family: 'Inter', 'Segoe UI', 'Ubuntu', sans-serif;
    font-size: 13px;
    selection-background-color: #3b82f6;
    selection-color: #ffffff;
}

/* Sidebar Styles */
QFrame#sidebar {
    background-color: #0f172a;
    border-right: 1px solid #1e293b;
}

QLabel#brandTitle {
    font-size: 18px;
    font-weight: 900;
    color: #38bdf8;
    letter-spacing: 1px;
}

QFrame#sidebar QPushButton {
    background-color: transparent;
    color: #94a3b8;
    border: none;
    border-radius: 10px;
    padding: 12px 16px;
    font-size: 14px;
    font-weight: 600;
    text-align: left;
}

QFrame#sidebar QPushButton:hover {
    background-color: #1e293b;
    color: #f1f5f9;
}

QFrame#sidebar QPushButton:checked {
    background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #1e3a8a, stop:1 #0284c7);
    color: #ffffff;
    font-weight: 700;
}

/* Cards & Sections */
QFrame.glassCard {
    background-color: #131d31;
    border: 1px solid #233554;
    border-radius: 14px;
}

QFrame#heroBanner {
    background: qlineargradient(x1:0, y1:0, x2:1, y2:1, stop:0 #0f172a, stop:0.4 #1e293b, stop:1 #0369a1);
    border: 1px solid #38bdf8;
    border-radius: 16px;
    padding: 22px;
}

QLabel.sectionHeading {
    font-size: 16px;
    font-weight: 800;
    color: #38bdf8;
    margin-bottom: 2px;
}

QLabel.mutedText {
    color: #64748b;
    font-size: 12px;
}

/* Inputs & Combos */
QLineEdit {
    background-color: #090d16;
    border: 1.5px solid #273549;
    border-radius: 10px;
    padding: 10px 14px;
    color: #ffffff;
    font-size: 13px;
}

QLineEdit:focus {
    border: 1.5px solid #38bdf8;
    background-color: #0d1527;
}

QComboBox {
    background-color: #090d16;
    border: 1.5px solid #273549;
    border-radius: 10px;
    padding: 9px 14px;
    color: #ffffff;
    font-size: 13px;
    min-height: 20px;
}

QComboBox:hover {
    border-color: #38bdf8;
}

QComboBox::drop-down {
    border: none;
    width: 28px;
}

QComboBox QAbstractItemView {
    background-color: #0f172a;
    border: 1px solid #334155;
    border-radius: 8px;
    color: #f8fafc;
    padding: 6px;
    selection-background-color: #0284c7;
}

/* Buttons */
QPushButton.actionBtn {
    background-color: #2563eb;
    color: #ffffff;
    border: none;
    border-radius: 8px;
    padding: 9px 16px;
    font-weight: 700;
}
QPushButton.actionBtn:hover {
    background-color: #1d4ed8;
}

QPushButton.outlineBtn {
    background-color: transparent;
    border: 1.5px solid #334155;
    color: #cbd5e1;
    border-radius: 8px;
    padding: 8px 14px;
    font-weight: 600;
}
QPushButton.outlineBtn:hover {
    border-color: #38bdf8;
    color: #ffffff;
    background-color: #1e293b;
}

QPushButton.dangerBtn {
    background-color: #dc2626;
    color: #ffffff;
    border: none;
    border-radius: 8px;
    padding: 8px 14px;
    font-weight: 700;
}
QPushButton.dangerBtn:hover {
    background-color: #b91c1c;
}

/* Sub-Tab Widget */
QTabWidget::pane {
    border: 1px solid #233554;
    background-color: #131d31;
    border-radius: 12px;
    top: -1px;
}
QTabBar::tab {
    background-color: #090d16;
    color: #94a3b8;
    padding: 9px 20px;
    margin-right: 6px;
    border-top-left-radius: 10px;
    border-top-right-radius: 10px;
    font-weight: 700;
    font-size: 13px;
}
QTabBar::tab:hover {
    color: #f1f5f9;
    background-color: #1e293b;
}
QTabBar::tab:selected {
    background-color: #131d31;
    color: #38bdf8;
    border: 1px solid #233554;
    border-bottom: 1px solid #131d31;
}

/* BIG PLAY BUTTON */
QPushButton#launchPlayBtn {
    background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #10b981, stop:0.5 #059669, stop:1 #047857);
    color: #ffffff;
    border: 1px solid #34d399;
    border-radius: 12px;
    font-size: 18px;
    font-weight: 900;
    letter-spacing: 1px;
    padding: 15px 36px;
}
QPushButton#launchPlayBtn:hover {
    background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #34d399, stop:0.5 #10b981, stop:1 #059669);
    border-color: #6ee7b7;
}
QPushButton#launchPlayBtn:disabled {
    background: #334155;
    border: none;
    color: #64748b;
}

/* File / Content Drop Lists */
QListWidget.dropZoneList {
    background-color: #090d16;
    border: 1.5px dashed #273549;
    border-radius: 12px;
    padding: 8px;
}
QListWidget.dropZoneList:focus {
    border-color: #38bdf8;
}
QListWidget.dropZoneList::item {
    background-color: #131d31;
    border: 1px solid #1e293b;
    border-radius: 8px;
    padding: 10px 14px;
    margin-bottom: 5px;
    color: #e2e8f0;
}
QListWidget.dropZoneList::item:hover {
    border-color: #38bdf8;
    background-color: #1a2742;
}
QListWidget.dropZoneList::item:selected {
    background-color: #0284c7;
    border-color: #38bdf8;
    color: #ffffff;
}

/* Modrinth Store Item Card */
QFrame.storeCard {
    background-color: #0f172a;
    border: 1px solid #1e293b;
    border-radius: 10px;
    padding: 12px;
    margin-bottom: 6px;
}
QFrame.storeCard:hover {
    border-color: #38bdf8;
    background-color: #131f37;
}

/* Progress Bar */
QProgressBar {
    background-color: #090d16;
    border: 1px solid #1e293b;
    border-radius: 6px;
    height: 12px;
    text-align: center;
    color: transparent;
}
QProgressBar::chunk {
    background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #0284c7, stop:1 #38bdf8);
    border-radius: 5px;
}

/* Console Logs */
QTextEdit#consoleBox {
    background-color: #05080f;
    border: 1.5px solid #1e293b;
    border-radius: 12px;
    color: #38bdf8;
    font-family: 'JetBrains Mono', 'Fira Code', 'Consolas', monospace;
    font-size: 12px;
    line-height: 1.5;
    padding: 12px;
}

/* Slider */
QSlider::groove:horizontal {
    border: none;
    height: 8px;
    background: #1e293b;
    border-radius: 4px;
}
QSlider::sub-page:horizontal {
    background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #2563eb, stop:1 #38bdf8);
    border-radius: 4px;
}
QSlider::handle:horizontal {
    background: #ffffff;
    border: 3px solid #38bdf8;
    width: 20px;
    margin-top: -6px;
    margin-bottom: -6px;
    border-radius: 10px;
}
"""

class WorkerThread(QThread):
    progress_signal = pyqtSignal(int)
    status_signal = pyqtSignal(str)
    log_signal = pyqtSignal(str)
    finished_signal = pyqtSignal()
    error_signal = pyqtSignal(str)

    def __init__(self, **kwargs):
        super().__init__()
        self.kwargs = kwargs

    def run(self):
        try:
            preset = self.kwargs["preset"]
            username = self.kwargs["username"]
            ram_gb = self.kwargs["ram_gb"]
            jvm_args = self.kwargs["jvm_args"]
            custom_java = self.kwargs["custom_java"]

            if preset.get("loader") == "horizon":
                java_exe = ""
            else:
                self.status_signal.emit("Java runtime kontrol ediliyor...")
                self.progress_signal.emit(5)

                if custom_java and os.path.exists(custom_java):
                    java_exe = custom_java
                else:
                    java_exe = ensure_java_runtime(
                        preset["mc_version"],
                        status_callback=lambda s: self.status_signal.emit(s),
                        progress_callback=lambda p: self.progress_signal.emit(p)
                    )

            installed_ver = get_installed_loader_version_id(preset)
            if not installed_ver:
                self.status_signal.emit(f"İlk Kurulum: {preset['name']} indiriliyor...")
                self.progress_signal.emit(10)
                installed_ver = install_preset(
                    preset,
                    lambda p: self.progress_signal.emit(p),
                    lambda s: self.status_signal.emit(s),
                    java_exe,
                    log_callback=lambda l: self.log_signal.emit(l)
                )
            if not installed_ver:
                raise RuntimeError(f"{preset['name']} sürümü kurulamadı veya bulunamadı.")

            # If preset has optifine flag, ensure Sodium + Iris + Zoomify + Fabric API are downloaded
            mods_dir = get_preset_mods_dir(preset["id"]) if preset.get("loader") != "horizon" else None
            if preset.get("optifine") and mods_dir is not None:
                self.status_signal.emit("1.21.4 OptiFine & Shader motoru hazırlanıyor...")
                self.log_signal.emit("[OptiFine Engine] Fabric 1.21.4 için OptiFine & Shader & Zoom motoru kuruluyor...")
                optifine_mods = ["sodium", "iris", "fabric-api", "zoomify"]
                for slug in optifine_mods:
                    try:
                        info = get_project_download_file(slug, "fabric", "1.21.4")
                        if info:
                            jar_path = mods_dir / info["filename"]
                            if not jar_path.exists():
                                self.log_signal.emit(f"[OptiFine Engine] İndiriliyor: {info['filename']}...")
                                download_modrinth_file(info["url"], mods_dir, info["filename"])
                                register_installed_mod(mods_dir, info["project_id"], info, "mod")
                    except Exception as oe:
                        self.log_signal.emit(f"[OptiFine Hata] {slug} indirilemedi: {oe}")
                self.log_signal.emit("[OptiFine Engine] OptiFine & Shader desteği hazırlandı!")

            # Auto-check and update/disable incompatible mods for this preset
            if preset.get("loader") != "horizon" and mods_dir is not None:
                self.status_signal.emit("Modlar seçili sürüme göre senkronize ediliyor...")
                try:
                    auto_update_or_disable_mods_for_preset(
                        mods_dir=mods_dir,
                        target_loader=preset["loader"],
                        target_mc_version=preset["mc_version"],
                        status_cb=lambda s: self.status_signal.emit(s),
                        prog_cb=lambda p: self.progress_signal.emit(p)
                    )
                except Exception as me:
                    self.log_signal.emit(f"[Mod Senkronizasyonu]: {me}")

            self.progress_signal.emit(100)
            self.status_signal.emit("Minecraft Başlatılıyor...")

            launch_game(
                preset=preset,
                username=username,
                ram_gb=ram_gb,
                jvm_args=jvm_args,
                custom_java=java_exe,
                log_callback=lambda l: self.log_signal.emit(l),
                on_exit_callback=lambda: self.finished_signal.emit()
            )
        except Exception as e:
            self.error_signal.emit(f"Başlatma Hatası: {e}")
            self.finished_signal.emit()


class MicrosoftAuthWorker(QThread):
    """Thread-safe Qt worker for Microsoft Device-Code OAuth polling."""
    status_signal = pyqtSignal(str)
    done_signal = pyqtSignal(bool, object)

    def __init__(self, device_code: str, interval: int, expires_in: int, parent=None):
        super().__init__(parent)
        self.device_code = device_code
        self.interval = interval
        self.expires_in = expires_in
        self.cancel_event = threading.Event()

    def cancel(self):
        self.cancel_event.set()

    def run(self):
        AccountManager.poll_microsoft_device_code(
            self.device_code,
            self.interval,
            self.expires_in,
            lambda msg: self.status_signal.emit(str(msg)),
            lambda ok, res: self.done_signal.emit(bool(ok), res),
            cancel_event=self.cancel_event
        )


class AccountManagerDialog(QDialog):
    """Modal dialog for listing, adding, activating, renaming and deleting players."""

    def __init__(self, parent, on_changed_cb=None, on_ms_login_cb=None):
        super().__init__(parent)
        self.on_changed_cb = on_changed_cb
        self.on_ms_login_cb = on_ms_login_cb
        self.setWindowTitle("Oyuncu Yöneticisi - DorukLauncher")
        self.setMinimumSize(520, 440)
        self.setStyleSheet(PREMIUM_STYLE)
        self._build_ui()
        self.refresh_list()

    def _build_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(20, 18, 20, 18)
        layout.setSpacing(12)

        title = QLabel("👥 KAYITLI OYUNCULAR")
        title.setProperty("class", "sectionHeading")
        layout.addWidget(title)

        sub = QLabel("Oyuncu seçip aktif edebilir, adını düzenleyebilir, yeni çevrimdışı oyuncu ekleyebilir veya Microsoft hesabıyla giriş yapabilirsiniz.")
        sub.setProperty("class", "mutedText")
        sub.setWordWrap(True)
        layout.addWidget(sub)

        # Quick add row
        add_row = QHBoxLayout()
        add_row.setSpacing(8)
        self.input_new_player = QLineEdit()
        self.input_new_player.setPlaceholderText("Yeni çevrimdışı oyuncu adı...")
        self.input_new_player.returnPressed.connect(self._on_add)
        add_row.addWidget(self.input_new_player, stretch=1)

        btn_add = QPushButton("➕ Ekle")
        btn_add.setProperty("class", "actionBtn")
        btn_add.setCursor(Qt.CursorShape.PointingHandCursor)
        btn_add.clicked.connect(self._on_add)
        add_row.addWidget(btn_add)
        layout.addLayout(add_row)

        # Accounts list
        self.list_accounts = QListWidget()
        self.list_accounts.setProperty("class", "dropZoneList")
        self.list_accounts.itemDoubleClicked.connect(lambda _item: self._on_set_active())
        self.list_accounts.currentItemChanged.connect(lambda _cur, _prev: self._update_buttons())
        layout.addWidget(self.list_accounts, stretch=1)

        # Action row
        btn_row = QHBoxLayout()
        btn_row.setSpacing(8)

        self.btn_activate = QPushButton("✅ Aktif Yap")
        self.btn_activate.setProperty("class", "actionBtn")
        self.btn_activate.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_activate.clicked.connect(self._on_set_active)
        btn_row.addWidget(self.btn_activate)

        self.btn_rename = QPushButton("✏️ Yeniden Adlandır")
        self.btn_rename.setProperty("class", "outlineBtn")
        self.btn_rename.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_rename.clicked.connect(self._on_rename)
        btn_row.addWidget(self.btn_rename)

        self.btn_delete = QPushButton("🗑️ Sil")
        self.btn_delete.setProperty("class", "dangerBtn")
        self.btn_delete.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_delete.clicked.connect(self._on_delete)
        btn_row.addWidget(self.btn_delete)

        btn_row.addStretch()

        if self.on_ms_login_cb:
            btn_ms = QPushButton("🟢 Microsoft Girişi")
            btn_ms.setStyleSheet("background: #0078d4; color: white; font-weight: bold; padding: 8px 12px; border-radius: 8px;")
            btn_ms.setCursor(Qt.CursorShape.PointingHandCursor)
            btn_ms.clicked.connect(self._on_ms_login)
            btn_row.addWidget(btn_ms)

        layout.addLayout(btn_row)

        footer = QHBoxLayout()
        footer.addStretch()
        btn_close = QPushButton("Kapat")
        btn_close.setProperty("class", "outlineBtn")
        btn_close.clicked.connect(self.accept)
        footer.addWidget(btn_close)
        layout.addLayout(footer)

    def _notify_changed(self):
        if self.on_changed_cb:
            self.on_changed_cb()

    def refresh_list(self, select_username: str = ""):
        self.list_accounts.clear()
        data = AccountManager.load_accounts()
        active = data.get("active", "")
        target = select_username or active
        target_row = 0

        for i, acc in enumerate(data.get("accounts", [])):
            uname = acc.get("username", "")
            is_ms = acc.get("type") == "microsoft"
            is_active = (uname == active)
            badge = "★ [AKTİF]  " if is_active else "    "
            icon = "🟢 MS: " if is_ms else "👤 "
            kind = "Microsoft Online" if is_ms else "Çevrimdışı"
            item = QListWidgetItem(f"{badge}{icon}{uname}   ({kind})")
            item.setData(Qt.ItemDataRole.UserRole, acc)
            if is_active:
                item.setForeground(QColor("#38bdf8"))
            self.list_accounts.addItem(item)
            if uname == target:
                target_row = i

        if self.list_accounts.count() > 0:
            self.list_accounts.setCurrentRow(target_row)
        self._update_buttons()

    def _selected_account(self):
        item = self.list_accounts.currentItem()
        if not item:
            return None
        return item.data(Qt.ItemDataRole.UserRole)

    def _update_buttons(self):
        acc = self._selected_account()
        has_sel = acc is not None
        self.btn_activate.setEnabled(has_sel)
        self.btn_delete.setEnabled(has_sel)
        self.btn_rename.setEnabled(has_sel and acc.get("type") != "microsoft")

    def _on_add(self):
        uname = self.input_new_player.text().strip()
        ok, msg, acc, _created = AccountManager.add_offline_account(uname)
        if not ok:
            QMessageBox.warning(self, "Geçersiz Kullanıcı Adı", msg)
            return
        self.input_new_player.clear()
        self.refresh_list(select_username=acc["username"])
        self._notify_changed()

    def _on_set_active(self):
        acc = self._selected_account()
        if not acc:
            return
        AccountManager.set_active_account(acc["username"])
        self.refresh_list(select_username=acc["username"])
        self._notify_changed()

    def _on_rename(self):
        acc = self._selected_account()
        if not acc:
            return
        if acc.get("type") == "microsoft":
            QMessageBox.information(self, "Bilgi", "Microsoft hesaplarının kullanıcı adı buradan değiştirilemez.")
            return
        old_name = acc["username"]
        new_name, ok_dlg = QInputDialog.getText(
            self, "Oyuncu Adını Düzenle",
            f"'{old_name}' için yeni kullanıcı adı:",
            text=old_name
        )
        if not ok_dlg:
            return
        ok, msg, updated = AccountManager.rename_offline_account(old_name, new_name)
        if not ok:
            QMessageBox.warning(self, "Uyarı", msg)
            return
        self.refresh_list(select_username=updated)
        self._notify_changed()

    def _on_delete(self):
        acc = self._selected_account()
        if not acc:
            return
        uname = acc["username"]
        res = QMessageBox.question(
            self, "Oyuncu Sil",
            f"'{uname}' oyuncusunu listeden silmek istiyor musunuz?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
        )
        if res == QMessageBox.StandardButton.Yes:
            AccountManager.remove_account(uname)
            self.refresh_list()
            self._notify_changed()

    def _on_ms_login(self):
        if self.on_ms_login_cb:
            self.on_ms_login_cb()
            self.refresh_list()
            self._notify_changed()


class GenericDropZone(QListWidget):
    files_dropped_signal = pyqtSignal(list)

    def __init__(self, valid_extensions=(".jar", ".zip"), parent=None):
        super().__init__(parent)
        self.setProperty("class", "dropZoneList")
        self.setAcceptDrops(True)
        self.valid_extensions = valid_extensions

    def dragEnterEvent(self, event: QDragEnterEvent):
        if event.mimeData().hasUrls():
            event.acceptProposedAction()
        else:
            event.ignore()

    def dragMoveEvent(self, event):
        if event.mimeData().hasUrls():
            event.acceptProposedAction()
        else:
            event.ignore()

    def dropEvent(self, event: QDropEvent):
        files = []
        for url in event.mimeData().urls():
            f_path = url.toLocalFile()
            if any(f_path.endswith(ext) or f_path.endswith(f"{ext}.disabled") for ext in self.valid_extensions) or os.path.isfile(f_path):
                files.append(f_path)
        if files:
            self.files_dropped_signal.emit(files)
            event.acceptProposedAction()


class DorukLauncherApp(QMainWindow):
    def __init__(self):
        super().__init__()
        self.config = LauncherConfig()
        self.worker = None

        self.setWindowTitle("DorukLauncher - Modern Minecraft Client")
        self.resize(1080, 740)
        self.setMinimumSize(940, 660)
        self.setStyleSheet(PREMIUM_STYLE)

        self.init_ui()
        self.load_settings()
        self.refresh_all_content_lists()

    def init_ui(self):
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        root_layout = QHBoxLayout(central_widget)
        root_layout.setContentsMargins(0, 0, 0, 0)
        root_layout.setSpacing(0)

        # 1. Left Sleek Sidebar
        sidebar = QFrame()
        sidebar.setObjectName("sidebar")
        sidebar.setFixedWidth(250)
        sb_layout = QVBoxLayout(sidebar)
        sb_layout.setContentsMargins(20, 24, 20, 24)
        sb_layout.setSpacing(12)

        # Logo / Branding
        brand_box = QVBoxLayout()
        icon_path = Path(__file__).parent / "icon.png"
        if icon_path.exists():
            lbl_icon = QLabel()
            pix = QIcon(str(icon_path)).pixmap(64, 64)
            lbl_icon.setPixmap(pix)
            lbl_icon.setAlignment(Qt.AlignmentFlag.AlignCenter)
            brand_box.addWidget(lbl_icon)

        lbl_logo = QLabel("DORUK LAUNCHER")
        lbl_logo.setObjectName("brandTitle")
        lbl_logo.setAlignment(Qt.AlignmentFlag.AlignCenter)
        brand_box.addWidget(lbl_logo)
        sb_layout.addLayout(brand_box)
        sb_layout.addSpacing(16)

        # Navigation Buttons
        self.nav_group = QButtonGroup(self)
        self.nav_group.setExclusive(True)

        self.nav_play = QPushButton("🎮 Oyna")
        self.nav_play.setCheckable(True)
        self.nav_play.setChecked(True)
        self.nav_play.setCursor(Qt.CursorShape.PointingHandCursor)
        self.nav_group.addButton(self.nav_play, 0)
        sb_layout.addWidget(self.nav_play)

        self.nav_store = QPushButton("🛒 Modrinth Mağazası")
        self.nav_store.setCheckable(True)
        self.nav_store.setCursor(Qt.CursorShape.PointingHandCursor)
        self.nav_group.addButton(self.nav_store, 1)
        sb_layout.addWidget(self.nav_store)

        self.nav_content = QPushButton("📦 İçerik Yöneticisi")
        self.nav_content.setCheckable(True)
        self.nav_content.setCursor(Qt.CursorShape.PointingHandCursor)
        self.nav_group.addButton(self.nav_content, 2)
        sb_layout.addWidget(self.nav_content)

        self.nav_skin = QPushButton("🎭 Karakter & Pelerin")
        self.nav_skin.setCheckable(True)
        self.nav_skin.setCursor(Qt.CursorShape.PointingHandCursor)
        self.nav_group.addButton(self.nav_skin, 3)
        sb_layout.addWidget(self.nav_skin)

        self.nav_settings = QPushButton("⚙️ Ayarlar & RAM")
        self.nav_settings.setCheckable(True)
        self.nav_settings.setCursor(Qt.CursorShape.PointingHandCursor)
        self.nav_group.addButton(self.nav_settings, 4)
        sb_layout.addWidget(self.nav_settings)

        self.nav_console = QPushButton("📜 Canlı Konsol")
        self.nav_console.setCheckable(True)
        self.nav_console.setCursor(Qt.CursorShape.PointingHandCursor)
        self.nav_group.addButton(self.nav_console, 5)
        sb_layout.addWidget(self.nav_console)

        self.nav_servers = QPushButton("🌐 Sunucular & Ping")
        self.nav_servers.setCheckable(True)
        self.nav_servers.setCursor(Qt.CursorShape.PointingHandCursor)
        self.nav_group.addButton(self.nav_servers, 6)
        sb_layout.addWidget(self.nav_servers)

        self.nav_tools = QPushButton("🛠️ Araçlar & Horizon")
        self.nav_tools.setCheckable(True)
        self.nav_tools.setCursor(Qt.CursorShape.PointingHandCursor)
        self.nav_group.addButton(self.nav_tools, 7)
        sb_layout.addWidget(self.nav_tools)

        sb_layout.addStretch()

        ver_info = QLabel("DorukLauncher v2.5.2\nModrinth API Entegreli\nLinux • macOS • Windows")
        ver_info.setStyleSheet("color: #475569; font-size: 11px; line-height: 1.4;")
        sb_layout.addWidget(ver_info)

        root_layout.addWidget(sidebar)

        # 2. Right Content Area
        right_container = QWidget()
        right_layout = QVBoxLayout(right_container)
        right_layout.setContentsMargins(28, 24, 28, 24)
        right_layout.setSpacing(18)

        # Stacked Pages
        self.stack = QStackedWidget()
        self.page_play = self.build_play_page()
        self.page_store = self.build_store_page()
        self.page_content = self.build_content_page()
        self.page_skin = self.build_skin_page()
        self.page_settings = self.build_settings_page()
        self.page_console = self.build_console_page()
        self.page_servers = self.build_servers_page()
        self.page_tools = self.build_tools_page()

        self.stack.addWidget(self.page_play)
        self.stack.addWidget(self.page_store)
        self.stack.addWidget(self.page_content)
        self.stack.addWidget(self.page_skin)
        self.stack.addWidget(self.page_settings)
        self.stack.addWidget(self.page_console)
        self.stack.addWidget(self.page_servers)
        self.stack.addWidget(self.page_tools)

        DiscordRPCManager.init()
        self.nav_group.idClicked.connect(self.stack.setCurrentIndex)
        right_layout.addWidget(self.stack, stretch=1)

        # Bottom Bar: Status + Launch Button
        bottom_bar = QFrame()
        bottom_bar.setProperty("class", "glassCard")
        bb_layout = QHBoxLayout(bottom_bar)
        bb_layout.setContentsMargins(20, 14, 20, 14)
        bb_layout.setSpacing(20)

        status_col = QVBoxLayout()
        self.lbl_status = QLabel("Hazır")
        self.lbl_status.setStyleSheet("color: #38bdf8; font-weight: 700; font-size: 13px;")
        self.progress_bar = QProgressBar()
        self.progress_bar.setValue(0)
        status_col.addWidget(self.lbl_status)
        status_col.addWidget(self.progress_bar)
        bb_layout.addLayout(status_col, stretch=1)

        self.btn_launch = QPushButton("HEMEN OYNA")
        self.btn_launch.setObjectName("launchPlayBtn")
        self.btn_launch.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_launch.clicked.connect(self.on_launch_clicked)
        bb_layout.addWidget(self.btn_launch)

        right_layout.addWidget(bottom_bar)
        root_layout.addWidget(right_container, stretch=1)

    # --- Page 1: Play ---
    def build_play_page(self):
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(20)

        hero = QFrame()
        hero.setObjectName("heroBanner")
        h_layout = QVBoxLayout(hero)
        h_layout.setSpacing(6)
        h_title = QLabel("Minecraft Dünyasına Bağlan")
        h_title.setStyleSheet("font-size: 24px; font-weight: 900; color: #ffffff;")
        h_sub = QLabel("Fabric 1.21.11, Fabric 1.20.1 veya Forge 1.20.1 profilini seç, tek tıkla dünyana dal.")
        h_sub.setStyleSheet("font-size: 13px; color: #bae6fd;")
        h_layout.addWidget(h_title)
        h_layout.addWidget(h_sub)
        layout.addWidget(hero)

        # Card: Account
        card_acc = QFrame()
        card_acc.setProperty("class", "glassCard")
        ca_layout = QVBoxLayout(card_acc)
        ca_layout.setContentsMargins(22, 18, 22, 18)
        ca_layout.setSpacing(12)

        lbl_head1 = QLabel("👤 OYUNCU & HESAP YÖNETİMİ (ÇEVRİMDIŞI / MICROSOFT)")
        lbl_head1.setProperty("class", "sectionHeading")
        ca_layout.addWidget(lbl_head1)

        # Row 1: Active account selector & quick management actions
        select_row = QHBoxLayout()
        select_row.setSpacing(8)

        self.combo_accounts = QComboBox()
        self.combo_accounts.setMinimumWidth(260)
        self.combo_accounts.currentIndexChanged.connect(self.on_account_changed)
        select_row.addWidget(self.combo_accounts, stretch=1)

        self.btn_edit_acc = QPushButton("✏️ Düzenle")
        self.btn_edit_acc.setToolTip("Seçili çevrimdışı oyuncunun adını değiştir")
        self.btn_edit_acc.setProperty("class", "outlineBtn")
        self.btn_edit_acc.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_edit_acc.clicked.connect(self.on_rename_selected_account)
        select_row.addWidget(self.btn_edit_acc)

        self.btn_del_acc = QPushButton("🗑️ Sil")
        self.btn_del_acc.setToolTip("Seçili hesabı sil")
        self.btn_del_acc.setProperty("class", "outlineBtn")
        self.btn_del_acc.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_del_acc.clicked.connect(self.on_remove_selected_account)
        select_row.addWidget(self.btn_del_acc)

        btn_manage_acc = QPushButton("👥 Oyuncuları Yönet")
        btn_manage_acc.setToolTip("Tüm oyuncuları görüntüle, ekle, düzenle ve sil")
        btn_manage_acc.setProperty("class", "actionBtn")
        btn_manage_acc.setCursor(Qt.CursorShape.PointingHandCursor)
        btn_manage_acc.clicked.connect(self.on_open_account_manager)
        select_row.addWidget(btn_manage_acc)

        ca_layout.addLayout(select_row)

        # Row 2: Quick add offline player + Microsoft login
        user_row = QHBoxLayout()
        user_row.setSpacing(8)

        self.input_username = QLineEdit()
        self.input_username.setPlaceholderText("Yeni çevrimdışı oyuncu adı yazın (Enter ile ekle)...")
        self.input_username.returnPressed.connect(self.on_add_offline_account)
        user_row.addWidget(self.input_username, stretch=1)

        btn_add_offline = QPushButton("➕ Ekle")
        btn_add_offline.setProperty("class", "outlineBtn")
        btn_add_offline.setCursor(Qt.CursorShape.PointingHandCursor)
        btn_add_offline.clicked.connect(self.on_add_offline_account)
        user_row.addWidget(btn_add_offline)

        btn_ms_login = QPushButton("🟢 Microsoft ile Giriş Yap")
        btn_ms_login.setStyleSheet("background: #0078d4; color: white; font-weight: bold; padding: 8px 14px; border-radius: 8px;")
        btn_ms_login.setCursor(Qt.CursorShape.PointingHandCursor)
        btn_ms_login.clicked.connect(self.on_microsoft_login_clicked)
        user_row.addWidget(btn_ms_login)

        ca_layout.addLayout(user_row)

        self.lbl_active_player = QLabel()
        self.lbl_active_player.setStyleSheet("color: #38bdf8; font-size: 12px; font-weight: 700;")
        ca_layout.addWidget(self.lbl_active_player)

        lbl_user_tip = QLabel("✨ Seçtiğiniz oyuncu otomatik kaydedilir; launcher'ı yeniden açtığınızda son seçili oyuncuyla devam edersiniz.")
        lbl_user_tip.setProperty("class", "mutedText")
        ca_layout.addWidget(lbl_user_tip)
        layout.addWidget(card_acc)

        # Card: Version
        card_ver = QFrame()
        card_ver.setProperty("class", "glassCard")
        cv_layout = QVBoxLayout(card_ver)
        cv_layout.setContentsMargins(22, 18, 22, 18)
        cv_layout.setSpacing(12)

        lbl_head2 = QLabel("⚡ SÜRÜM & MOD MOTORU SEÇİMİ")
        lbl_head2.setProperty("class", "sectionHeading")
        cv_layout.addWidget(lbl_head2)

        self.combo_presets = QComboBox()
        for p in VERSIONS_PRESETS:
            self.combo_presets.addItem(p["name"], p["id"])
        self.combo_presets.currentIndexChanged.connect(self.on_preset_changed)
        cv_layout.addWidget(self.combo_presets)

        self.lbl_preset_info = QLabel()
        self.lbl_preset_info.setStyleSheet("color: #94a3b8; font-size: 12px; font-weight: 500;")
        cv_layout.addWidget(self.lbl_preset_info)

        layout.addWidget(card_ver)
        layout.addStretch()
        return page

    # --- Page 2: Modrinth Store ---
    def build_store_page(self):
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(14)

        header_box = QVBoxLayout()
        title = QLabel("🛒 Modrinth Ücretsiz İçerik Mağazası")
        title.setProperty("class", "sectionHeading")
        sub_info = QLabel("Mod, Shader ve Texture Pack aratın ve seçili sürümünüze tek tıkla kurun.")
        sub_info.setProperty("class", "mutedText")
        header_box.addWidget(title)
        header_box.addWidget(sub_info)
        layout.addLayout(header_box)

        # Search & Filter Row
        filter_card = QFrame()
        filter_card.setProperty("class", "glassCard")
        fc_layout = QHBoxLayout(filter_card)
        fc_layout.setContentsMargins(14, 10, 14, 10)
        fc_layout.setSpacing(10)

        self.input_store_search = QLineEdit()
        self.input_store_search.setPlaceholderText("Mod veya Shader ara (örn: Sodium, Iris, Complementary, JEI)...")
        self.input_store_search.returnPressed.connect(self.on_search_modrinth)
        fc_layout.addWidget(self.input_store_search, stretch=1)

        self.combo_store_type = QComboBox()
        self.combo_store_type.addItem("⚡ Modlar", "mod")
        self.combo_store_type.addItem("📦 Modpackler", "modpack")
        self.combo_store_type.addItem("✨ Shaderlar", "shader")
        self.combo_store_type.addItem("🎨 Doku Paketleri", "resourcepack")
        self.combo_store_type.currentIndexChanged.connect(self.on_search_modrinth)
        fc_layout.addWidget(self.combo_store_type)

        btn_search = QPushButton("🔍 Ara")
        btn_search.setProperty("class", "actionBtn")
        btn_search.setCursor(Qt.CursorShape.PointingHandCursor)
        btn_search.clicked.connect(self.on_search_modrinth)
        fc_layout.addWidget(btn_search)

        layout.addWidget(filter_card)

        # Results Scroll Area
        self.store_scroll = QScrollArea()
        self.store_scroll.setWidgetResizable(True)
        self.store_scroll.setStyleSheet("QScrollArea { border: none; background: transparent; }")

        self.store_results_widget = QWidget()
        self.store_results_layout = QVBoxLayout(self.store_results_widget)
        self.store_results_layout.setContentsMargins(0, 0, 0, 0)
        self.store_results_layout.setSpacing(8)
        self.store_scroll.setWidget(self.store_results_widget)

        layout.addWidget(self.store_scroll, stretch=1)
        return page

    def on_search_modrinth(self):
        query = self.input_store_search.text().strip()
        p_type = self.combo_store_type.currentData()
        preset_id = self.combo_presets.currentData()
        preset = next((p for p in VERSIONS_PRESETS if p["id"] == preset_id), None)
        loader = preset["loader"] if preset else "fabric"
        mc_ver = preset["mc_version"] if preset else "1.21.11"

        # Clear existing
        while self.store_results_layout.count():
            item = self.store_results_layout.takeAt(0)
            if item.widget():
                item.widget().deleteLater()

        if loader == "horizon" and p_type in ("mod", "modpack"):
            lbl_h = QLabel(
                "Horizon 26.3 (Rust Native) kendi yerel .hmod modlarını kullanır; "
                "Modrinth Java modları Fabric / NeoForge / Forge sürümleri içindir.\n"
                "Horizon için Doku Paketi (Resource Pack) arayabilir veya Java modları için Fabric 26.3 profilini seçebilirsiniz."
            )
            lbl_h.setWordWrap(True)
            lbl_h.setStyleSheet("color: #94a3b8; padding: 20px; line-height: 1.5;")
            self.store_results_layout.addWidget(lbl_h)
            return

        lbl_loading = QLabel("Modrinth üzerinde aranıyor...")
        lbl_loading.setStyleSheet("color: #38bdf8; font-weight: bold; padding: 20px;")
        self.store_results_layout.addWidget(lbl_loading)
        QApplication.processEvents()

        hits = search_modrinth(query=query, project_type=p_type, loader=loader, mc_version=mc_ver, limit=20)

        # User convenience: If searching for "iris" under shaders, include Iris Shaders mod!
        if p_type == "shader" and "iris" in query.lower():
            mod_hits = search_modrinth(query="iris", project_type="mod", loader=loader, mc_version=mc_ver, limit=3)
            # Prepend or append Iris mod hit
            for mh in mod_hits:
                if mh.get("slug") == "iris" or "iris" in mh.get("title", "").lower():
                    # Check if already in list
                    if not any(h.get("project_id") == mh.get("project_id") for h in hits):
                        mh["is_mod_engine"] = True
                        hits.insert(0, mh)
                    break

        lbl_loading.deleteLater()

        if not hits:
            lbl_none = QLabel("Sonuç bulunamadı. Lütfen arama terimini değiştirin.")
            lbl_none.setStyleSheet("color: #64748b; padding: 20px;")
            self.store_results_layout.addWidget(lbl_none)
            return

        for hit in hits:
            actual_type = hit.get("project_type", p_type)
            card = self.create_store_card(hit, actual_type, loader, mc_ver)
            self.store_results_layout.addWidget(card)
        self.store_results_layout.addStretch()

    def create_store_card(self, hit: dict, project_type: str, loader: str, mc_ver: str):
        card = QFrame()
        card.setProperty("class", "storeCard")
        layout = QHBoxLayout(card)
        layout.setContentsMargins(14, 12, 14, 12)
        layout.setSpacing(14)

        info_col = QVBoxLayout()
        type_badge = ""
        if hit.get("is_mod_engine"):
            type_badge = " <span style='background:#7c3aed; color:white; border-radius:4px; padding:2px 6px; font-size:10px;'>Shader Motoru Modu</span>"
        title = QLabel(f"<b>{hit.get('title', 'İsimsiz')}</b>{type_badge} <span style='color:#64748b;'>by {hit.get('author', '')}</span>")
        title.setStyleSheet("font-size: 14px; color: #f8fafc;")
        desc = QLabel(hit.get("description", ""))
        desc.setStyleSheet("color: #94a3b8; font-size: 12px;")
        desc.setWordWrap(True)

        meta = QLabel(f"⬇️ {hit.get('downloads', 0):,} indirme  •  Sürümler: {', '.join(hit.get('display_categories', [])[:4])}")
        meta.setStyleSheet("color: #475569; font-size: 11px;")

        info_col.addWidget(title)
        info_col.addWidget(desc)
        info_col.addWidget(meta)
        layout.addLayout(info_col, stretch=1)

        btn_install = QPushButton("⬇️ Hemen Kur")
        btn_install.setProperty("class", "actionBtn")
        btn_install.setCursor(Qt.CursorShape.PointingHandCursor)
        btn_install.clicked.connect(lambda _, p_id=hit.get("project_id"), pt=project_type, l=loader, mv=mc_ver, btn=btn_install: self.install_from_store(p_id, pt, l, mv, btn))
        layout.addWidget(btn_install)

        return card

    def install_from_store(self, project_id, project_type, loader, mc_version, btn: QPushButton):
        btn.setEnabled(False)
        btn.setText("İndiriliyor...")
        QApplication.processEvents()

        file_info = get_project_download_file(project_id, loader, mc_version, project_type=project_type)
        if not file_info:
            btn.setText("Uygun Sürüm Yok")
            QMessageBox.warning(self, "Hata", f"Bu içerik için {loader.capitalize()} {mc_version} uyumlu dosya bulunamadı!")
            btn.setEnabled(True)
            return

        if project_type == "modpack":
            try:
                import tempfile
                self.lbl_status.setText(f"Modpack indiriliyor: {file_info['filename']}...")
                with tempfile.TemporaryDirectory() as tmp_dir:
                    tmp_mrpack = Path(tmp_dir) / file_info["filename"]
                    download_modrinth_file(
                        download_url=file_info["url"],
                        target_dir=Path(tmp_dir),
                        filename=file_info["filename"],
                        progress_callback=lambda p: self.progress_bar.setValue(int(p * 0.3))
                    )
                    inst_dir = self.get_current_mods_dir().parent
                    self.lbl_status.setText("Modpack içerikleri ve modlar indiriliyor...")
                    pack_meta = install_modpack_mrpack(
                        mrpack_path=tmp_mrpack,
                        instance_dir=inst_dir,
                        status_cb=lambda s: self.lbl_status.setText(s),
                        prog_cb=lambda p: self.progress_bar.setValue(int(30 + p * 0.7))
                    )
                btn.setText("✓ Kuruldu")
                btn.setStyleSheet("background-color: #059669; color: white;")
                self.lbl_status.setText(f"{pack_meta.get('name', 'Modpack')} başarıyla yüklendi!")
                self.refresh_all_content_lists()
                QMessageBox.information(
                    self, "Modpack Kuruldu",
                    f"'{pack_meta.get('name')}' modpack'i başarıyla kuruldu!\n\n"
                    f"Tüm modlar ve ayarlar seçili profilinize aktarıldı. Şimdi 'Oyna' sekmesinden başlatabilirsiniz."
                )
            except Exception as e:
                btn.setText("Hata")
                btn.setEnabled(True)
                QMessageBox.critical(self, "Modpack Hatası", f"Modpack kurulamadı: {e}")
            return

        if project_type == "mod":
            target_dir = self.get_current_mods_dir()
        elif project_type == "shader":
            target_dir = self.get_current_sp_dir()
        else:
            target_dir = self.get_current_rp_dir()

        try:
            download_modrinth_file(
                download_url=file_info["url"],
                target_dir=target_dir,
                filename=file_info["filename"],
                progress_callback=lambda p: self.progress_bar.setValue(p)
            )
            # Register mod/shader/rp for auto-sync across versions
            register_installed_mod(target_dir, project_id, file_info, project_type)

            # If user installed a shader on Fabric/Forge, ensure shader loader (Iris / Oculus) is installed!
            if project_type == "shader":
                mods_dir = self.get_current_mods_dir()
                existing_mods = [f.name.lower() for f in mods_dir.glob("*.jar")] if mods_dir.exists() else []
                has_shader_engine = any("iris" in m or "oculus" in m or "optifine" in m for m in existing_mods)
                if not has_shader_engine:
                    shader_engine_slug = "iris" if loader in ["fabric", "neoforge", "quilt"] else "oculus"
                    engine_info = get_project_download_file(shader_engine_slug, loader, mc_version, project_type="mod")
                    if engine_info:
                        try:
                            self.lbl_status.setText(f"Shader için {shader_engine_slug.capitalize()} motoru kuruluyor...")
                            download_modrinth_file(engine_info["url"], mods_dir, engine_info["filename"])
                            register_installed_mod(mods_dir, engine_info["project_id"], engine_info, "mod")
                        except Exception as eng_err:
                            print(f"Could not auto-install {shader_engine_slug}: {eng_err}")

            btn.setText("✓ Yüklendi")
            btn.setStyleSheet("background-color: #059669; color: white;")
            self.lbl_status.setText(f"{file_info['filename']} kuruldu!")
            self.refresh_all_content_lists()
        except Exception as e:
            btn.setText("Hata")
            btn.setEnabled(True)
            QMessageBox.critical(self, "İndirme Hatası", f"Dosya indirilemedi: {e}")

    # --- Page 3: Local Content Manager ---
    def build_content_page(self):
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(14)

        header_box = QVBoxLayout()
        title = QLabel("📦 Bilgisayarımdaki İçerikler (Mod, Doku, Shader)")
        title.setProperty("class", "sectionHeading")
        sub_info = QLabel("İndirdiğin .jar ve .zip dosyalarını doğrudan listelere sürükleyip bırakabilirsin.")
        sub_info.setProperty("class", "mutedText")
        header_box.addWidget(title)
        header_box.addWidget(sub_info)
        layout.addLayout(header_box)

        self.content_tabs = QTabWidget()

        # Tab 1: Mods
        tab_mods = QWidget()
        self.build_mods_subtab(tab_mods)
        self.content_tabs.addTab(tab_mods, "⚡ Modlar (.jar)")

        # Tab 2: Resource Packs
        tab_rp = QWidget()
        self.build_rp_subtab(tab_rp)
        self.content_tabs.addTab(tab_rp, "🎨 Resource Pack / Doku (.zip)")

        # Tab 3: Shader Packs
        tab_sp = QWidget()
        self.build_sp_subtab(tab_sp)
        self.content_tabs.addTab(tab_sp, "✨ Shader Pack (.zip)")

        layout.addWidget(self.content_tabs, stretch=1)
        return page

    def build_mods_subtab(self, parent_widget):
        layout = QVBoxLayout(parent_widget)
        layout.setContentsMargins(16, 16, 16, 16)
        layout.setSpacing(12)

        top_row = QHBoxLayout()
        self.lbl_mods_path = QLabel()
        self.lbl_mods_path.setProperty("class", "mutedText")
        top_row.addWidget(self.lbl_mods_path)
        top_row.addStretch()

        btn_open = QPushButton("📂 Mod Klasörünü Aç")
        btn_open.setProperty("class", "actionBtn")
        btn_open.clicked.connect(lambda: self.open_folder(self.get_current_mods_dir()))
        top_row.addWidget(btn_open)

        btn_add = QPushButton("➕ .JAR Mod Ekle")
        btn_add.setProperty("class", "outlineBtn")
        btn_add.clicked.connect(self.add_mod_file)
        top_row.addWidget(btn_add)

        btn_import_pack = QPushButton("📦 Modpack Yükle (.mrpack/.zip)")
        btn_import_pack.setProperty("class", "outlineBtn")
        btn_import_pack.clicked.connect(self.import_local_modpack)
        top_row.addWidget(btn_import_pack)

        btn_export_pack = QPushButton("📤 Modpack Oluştur / Dışa Aktar")
        btn_export_pack.setProperty("class", "actionBtn")
        btn_export_pack.setStyleSheet("background-color: #7c3aed; color: white;")
        btn_export_pack.clicked.connect(self.export_current_modpack)
        top_row.addWidget(btn_export_pack)
        layout.addLayout(top_row)

        self.list_mods = GenericDropZone(valid_extensions=(".jar",))
        self.list_mods.files_dropped_signal.connect(self.handle_dropped_mods)
        layout.addWidget(self.list_mods, stretch=1)

        bot_row = QHBoxLayout()
        btn_toggle = QPushButton("Etkinleştir / Durdur")
        btn_toggle.setProperty("class", "outlineBtn")
        btn_toggle.clicked.connect(lambda: self.toggle_item(self.list_mods, self.refresh_mods_list))
        bot_row.addWidget(btn_toggle)

        btn_del = QPushButton("🗑️ Seçileni Sil")
        btn_del.setProperty("class", "dangerBtn")
        btn_del.clicked.connect(lambda: self.delete_item(self.list_mods, "Mod", self.refresh_mods_list))
        bot_row.addWidget(btn_del)

        btn_ref = QPushButton("🔄 Yenile")
        btn_ref.setProperty("class", "outlineBtn")
        btn_ref.clicked.connect(self.refresh_mods_list)
        bot_row.addWidget(btn_ref)

        bot_row.addStretch()
        self.lbl_mod_stat = QLabel("0 mod")
        self.lbl_mod_stat.setStyleSheet("font-weight: 700; color: #38bdf8;")
        bot_row.addWidget(self.lbl_mod_stat)
        layout.addLayout(bot_row)

    def build_rp_subtab(self, parent_widget):
        layout = QVBoxLayout(parent_widget)
        layout.setContentsMargins(16, 16, 16, 16)
        layout.setSpacing(12)

        top_row = QHBoxLayout()
        self.lbl_rp_path = QLabel()
        self.lbl_rp_path.setProperty("class", "mutedText")
        top_row.addWidget(self.lbl_rp_path)
        top_row.addStretch()

        btn_open = QPushButton("📂 Resourcepacks Klasörünü Aç")
        btn_open.setProperty("class", "actionBtn")
        btn_open.clicked.connect(lambda: self.open_folder(self.get_current_rp_dir()))
        top_row.addWidget(btn_open)

        btn_add = QPushButton("➕ .ZIP Doku Paketi Ekle")
        btn_add.setProperty("class", "outlineBtn")
        btn_add.clicked.connect(self.add_rp_file)
        top_row.addWidget(btn_add)
        layout.addLayout(top_row)

        self.list_rp = GenericDropZone(valid_extensions=(".zip",))
        self.list_rp.files_dropped_signal.connect(self.handle_dropped_rp)
        layout.addWidget(self.list_rp, stretch=1)

        bot_row = QHBoxLayout()
        btn_del = QPushButton("🗑️ Seçileni Sil")
        btn_del.setProperty("class", "dangerBtn")
        btn_del.clicked.connect(lambda: self.delete_item(self.list_rp, "Resource Pack", self.refresh_rp_list))
        bot_row.addWidget(btn_del)

        btn_ref = QPushButton("🔄 Yenile")
        btn_ref.setProperty("class", "outlineBtn")
        btn_ref.clicked.connect(self.refresh_rp_list)
        bot_row.addWidget(btn_ref)

        bot_row.addStretch()
        self.lbl_rp_stat = QLabel("0 doku paketi")
        self.lbl_rp_stat.setStyleSheet("font-weight: 700; color: #38bdf8;")
        bot_row.addWidget(self.lbl_rp_stat)
        layout.addLayout(bot_row)

    def build_sp_subtab(self, parent_widget):
        layout = QVBoxLayout(parent_widget)
        layout.setContentsMargins(16, 16, 16, 16)
        layout.setSpacing(12)

        top_row = QHBoxLayout()
        self.lbl_sp_path = QLabel()
        self.lbl_sp_path.setProperty("class", "mutedText")
        top_row.addWidget(self.lbl_sp_path)
        top_row.addStretch()

        btn_open = QPushButton("📂 Shaderpacks Klasörünü Aç")
        btn_open.setProperty("class", "actionBtn")
        btn_open.clicked.connect(lambda: self.open_folder(self.get_current_sp_dir()))
        top_row.addWidget(btn_open)

        btn_add = QPushButton("➕ .ZIP Shader Ekle")
        btn_add.setProperty("class", "outlineBtn")
        btn_add.clicked.connect(self.add_sp_file)
        top_row.addWidget(btn_add)
        layout.addLayout(top_row)

        self.list_sp = GenericDropZone(valid_extensions=(".zip",))
        self.list_sp.files_dropped_signal.connect(self.handle_dropped_sp)
        layout.addWidget(self.list_sp, stretch=1)

        bot_row = QHBoxLayout()
        btn_del = QPushButton("🗑️ Seçileni Sil")
        btn_del.setProperty("class", "dangerBtn")
        btn_del.clicked.connect(lambda: self.delete_item(self.list_sp, "Shader Pack", self.refresh_sp_list))
        bot_row.addWidget(btn_del)

        btn_ref = QPushButton("🔄 Yenile")
        btn_ref.setProperty("class", "outlineBtn")
        btn_ref.clicked.connect(self.refresh_sp_list)
        bot_row.addWidget(btn_ref)

        bot_row.addStretch()
        self.lbl_sp_stat = QLabel("0 shader paketi")
        self.lbl_sp_stat.setStyleSheet("font-weight: 700; color: #38bdf8;")
        bot_row.addWidget(self.lbl_sp_stat)
        layout.addLayout(bot_row)

    # --- Page 4: Skin & Cape Customization ---
    def build_skin_page(self):
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(16)

        # Header Title
        head_box = QVBoxLayout()
        head_title = QLabel("🎭 Karakter Skin & Pelerin Özelleştirme")
        head_title.setProperty("class", "sectionHeading")
        head_desc = QLabel("Kendi karakter skinini (.png) veya pelerinini yükle, ya da herhangi bir oyuncunun kullanıcı adından tek tıkla çek.")
        head_desc.setProperty("class", "mutedText")
        head_box.addWidget(head_title)
        head_box.addWidget(head_desc)
        layout.addLayout(head_box)

        # Split Layout: Left Preview Cards, Right Controls
        content_row = QHBoxLayout()
        content_row.setSpacing(20)

        # 1. Left: Live 2D Previews
        preview_card = QFrame()
        preview_card.setProperty("class", "glassCard")
        prev_layout = QVBoxLayout(preview_card)
        prev_layout.setContentsMargins(20, 20, 20, 20)
        prev_layout.setSpacing(14)

        prev_title = QLabel("CANLI ÖNİZLEME")
        prev_title.setStyleSheet("font-size: 13px; font-weight: 800; color: #38bdf8;")
        prev_layout.addWidget(prev_title, alignment=Qt.AlignmentFlag.AlignCenter)

        previews_h = QHBoxLayout()
        previews_h.setSpacing(24)

        # Skin Preview Column
        col_skin_prev = QVBoxLayout()
        self.lbl_skin_preview = QLabel()
        self.lbl_skin_preview.setFixedSize(160, 280)
        self.lbl_skin_preview.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.lbl_skin_preview.setStyleSheet("background-color: #080d1a; border: 1.5px dashed #233554; border-radius: 12px;")
        col_skin_prev.addWidget(self.lbl_skin_preview, alignment=Qt.AlignmentFlag.AlignCenter)
        col_skin_prev.addWidget(QLabel("Karakter (Ön Görünüm)"), alignment=Qt.AlignmentFlag.AlignCenter)
        previews_h.addLayout(col_skin_prev)

        # Cape Preview Column
        col_cape_prev = QVBoxLayout()
        self.lbl_cape_preview = QLabel()
        self.lbl_cape_preview.setFixedSize(120, 200)
        self.lbl_cape_preview.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.lbl_cape_preview.setStyleSheet("background-color: #080d1a; border: 1.5px dashed #233554; border-radius: 12px;")
        col_cape_prev.addWidget(self.lbl_cape_preview, alignment=Qt.AlignmentFlag.AlignCenter)
        col_cape_prev.addWidget(QLabel("Pelerin"), alignment=Qt.AlignmentFlag.AlignCenter)
        previews_h.addLayout(col_cape_prev)

        prev_layout.addLayout(previews_h)
        prev_layout.addStretch()

        info_lbl = QLabel("✨ Çevrimdışı/Cracked oyunlarda ve sunucularda skin & pelerin otomatik olarak CustomSkinLoader ile yüklenir.")
        info_lbl.setWordWrap(True)
        info_lbl.setStyleSheet("color: #64748b; font-size: 11px; text-align: center;")
        prev_layout.addWidget(info_lbl)

        content_row.addWidget(preview_card, stretch=1)

        # 2. Right: Controls & Options
        controls_card = QFrame()
        controls_card.setProperty("class", "glassCard")
        ctrl_layout = QVBoxLayout(controls_card)
        ctrl_layout.setContentsMargins(22, 20, 22, 20)
        ctrl_layout.setSpacing(14)

        # Section A: Skin File
        lbl_sec_skin = QLabel("🖼️ KARAKTER SKİNİ (.PNG)")
        lbl_sec_skin.setStyleSheet("font-weight: 800; color: #38bdf8; font-size: 13px;")
        ctrl_layout.addWidget(lbl_sec_skin)

        skin_btn_row = QHBoxLayout()
        btn_pick_skin = QPushButton("📁 Bilgisayardan Seç (.png)")
        btn_pick_skin.setProperty("class", "actionBtn")
        btn_pick_skin.clicked.connect(self.choose_skin_file)
        skin_btn_row.addWidget(btn_pick_skin)

        btn_clr_skin = QPushButton("Kaldır")
        btn_clr_skin.setProperty("class", "outlineBtn")
        btn_clr_skin.clicked.connect(self.clear_skin)
        skin_btn_row.addWidget(btn_clr_skin)
        ctrl_layout.addLayout(skin_btn_row)

        self.lbl_skin_filename = QLabel("Henüz özel skin seçilmedi (Varsayılan)")
        self.lbl_skin_filename.setProperty("class", "mutedText")
        ctrl_layout.addWidget(self.lbl_skin_filename)

        # Model Type (Classic vs Slim)
        model_row = QHBoxLayout()
        lbl_model = QLabel("Model Tipi:")
        lbl_model.setStyleSheet("font-weight: 700; color: #cbd5e1;")
        model_row.addWidget(lbl_model)

        self.rb_classic = QRadioButton("Klasik (Steve - 4px)")
        self.rb_slim = QRadioButton("İnce Kol (Alex - 3px)")
        self.rb_classic.setChecked(True)
        self.rb_classic.toggled.connect(self.on_skin_model_changed)
        model_row.addWidget(self.rb_classic)
        model_row.addWidget(self.rb_slim)
        model_row.addStretch()
        ctrl_layout.addLayout(model_row)

        # Section B: Fetch from Username
        ctrl_layout.addSpacing(8)
        lbl_sec_fetch = QLabel("🌐 KULLANICI ADINDAN SKİN ÇEK")
        lbl_sec_fetch.setStyleSheet("font-weight: 800; color: #38bdf8; font-size: 13px;")
        ctrl_layout.addWidget(lbl_sec_fetch)

        fetch_row = QHBoxLayout()
        self.input_fetch_user = QLineEdit()
        self.input_fetch_user.setPlaceholderText("Herhangi bir oyuncu (örn: Dream, Techno, vb.)")
        fetch_row.addWidget(self.input_fetch_user, stretch=1)

        btn_fetch = QPushButton("İndir & Uygula")
        btn_fetch.setProperty("class", "outlineBtn")
        btn_fetch.clicked.connect(self.fetch_skin_from_username)
        fetch_row.addWidget(btn_fetch)
        ctrl_layout.addLayout(fetch_row)

        # Section C: Cape File
        ctrl_layout.addSpacing(8)
        lbl_sec_cape = QLabel("✨ PELERİN (.PNG)")
        lbl_sec_cape.setStyleSheet("font-weight: 800; color: #38bdf8; font-size: 13px;")
        ctrl_layout.addWidget(lbl_sec_cape)

        cape_btn_row = QHBoxLayout()
        btn_pick_cape = QPushButton("📁 Pelerin Seç (.png)")
        btn_pick_cape.setProperty("class", "actionBtn")
        btn_pick_cape.clicked.connect(self.choose_cape_file)
        cape_btn_row.addWidget(btn_pick_cape)

        btn_clr_cape = QPushButton("Kaldır")
        btn_clr_cape.setProperty("class", "outlineBtn")
        btn_clr_cape.clicked.connect(self.clear_cape)
        cape_btn_row.addWidget(btn_clr_cape)
        ctrl_layout.addLayout(cape_btn_row)

        self.lbl_cape_filename = QLabel("Pelerin seçilmedi")
        self.lbl_cape_filename.setProperty("class", "mutedText")
        ctrl_layout.addWidget(self.lbl_cape_filename)

        ctrl_layout.addStretch()
        content_row.addWidget(controls_card, stretch=1)

        layout.addLayout(content_row)
        return page

    def choose_skin_file(self):
        file_path, _ = QFileDialog.getOpenFileName(
            self, "Minecraft Karakter Skini Seç", "", "Minecraft Skin (*.png)"
        )
        if file_path:
            self.apply_new_skin(file_path)

    def apply_new_skin(self, file_path: str):
        # Save to ~/.doruklauncher/skins/custom_skin.png to keep persistent copy
        skin_store_dir = Path.home() / ".doruklauncher" / "skins"
        skin_store_dir.mkdir(parents=True, exist_ok=True)
        dest = skin_store_dir / f"skin_{Path(file_path).name}"
        try:
            shutil.copy2(file_path, dest)
            saved_path = str(dest)
        except Exception:
            saved_path = file_path

        self.config.set("custom_skin", saved_path)
        self.lbl_skin_filename.setText(f"Seçili: {Path(saved_path).name}")
        self.update_skin_preview()
        QMessageBox.information(self, "Skin Yüklendi", "Karakter skini başarıyla uygulandı!\nOyuna girdiğinizde otomatik olarak yüklenecektir.")

    def clear_skin(self):
        self.config.set("custom_skin", "")
        self.lbl_skin_filename.setText("Henüz özel skin seçilmedi (Varsayılan)")
        self.update_skin_preview()

    def choose_cape_file(self):
        file_path, _ = QFileDialog.getOpenFileName(
            self, "Minecraft Pelerini Seç", "", "Minecraft Cape (*.png)"
        )
        if file_path:
            cape_store_dir = Path.home() / ".doruklauncher" / "capes"
            cape_store_dir.mkdir(parents=True, exist_ok=True)
            dest = cape_store_dir / f"cape_{Path(file_path).name}"
            try:
                shutil.copy2(file_path, dest)
                saved_path = str(dest)
            except Exception:
                saved_path = file_path

            self.config.set("custom_cape", saved_path)
            self.lbl_cape_filename.setText(f"Seçili: {Path(saved_path).name}")
            self.update_cape_preview()
            QMessageBox.information(self, "Pelerin Yüklendi", "Pelerin başarıyla uygulandı!\nOyuna girdiğinizde otomatik olarak yüklenecektir.")

    def clear_cape(self):
        self.config.set("custom_cape", "")
        self.lbl_cape_filename.setText("Pelerin seçilmedi")
        self.update_cape_preview()

    def on_skin_model_changed(self):
        model = "slim" if self.rb_slim.isChecked() else "classic"
        self.config.set("skin_model", model)
        self.update_skin_preview()

    def fetch_skin_from_username(self):
        user = self.input_fetch_user.text().strip()
        if not user:
            QMessageBox.warning(self, "Uyarı", "Lütfen bir Minecraft kullanıcı adı yazın!")
            return

        skin_store_dir = Path.home() / ".doruklauncher" / "skins"
        skin_store_dir.mkdir(parents=True, exist_ok=True)
        dest = str(skin_store_dir / f"{user}_skin.png")

        ok = fetch_skin_by_username(user, dest)
        if ok and os.path.exists(dest):
            self.apply_new_skin(dest)
        else:
            QMessageBox.warning(self, "Hata", f"'{user}' kullanıcısının skini indirilemedi.\nİsim doğruluğunu veya internet bağlantınızı kontrol edin.")

    def update_skin_preview(self):
        skin_path = self.config.get("custom_skin", "")
        model = self.config.get("skin_model", "classic")
        if skin_path and os.path.exists(skin_path):
            rendered_bytes = render_skin_preview(skin_path, model=model, scale=8)
            if rendered_bytes:
                pix = QPixmap()
                pix.loadFromData(rendered_bytes)
                self.lbl_skin_preview.setPixmap(pix)
                return

        # Default placeholder preview
        self.lbl_skin_preview.clear()
        self.lbl_skin_preview.setText("🎭\nVarsayılan\nSteve / Alex")

    def update_cape_preview(self):
        cape_path = self.config.get("custom_cape", "")
        if cape_path and os.path.exists(cape_path):
            rendered_bytes = render_cape_preview(cape_path, scale=10)
            if rendered_bytes:
                pix = QPixmap()
                pix.loadFromData(rendered_bytes)
                self.lbl_cape_preview.setPixmap(pix)
                return

        self.lbl_cape_preview.clear()
        self.lbl_cape_preview.setText("✨\nPelerin Yok")

    # --- Page 5: Settings ---
    def build_settings_page(self):
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(20)

        # RAM card
        card_ram = QFrame()
        card_ram.setProperty("class", "glassCard")
        cr_layout = QVBoxLayout(card_ram)
        cr_layout.setContentsMargins(22, 18, 22, 18)
        cr_layout.setSpacing(14)

        head_ram = QLabel("🧠 RAM TAHSİSİ (BELLEK)")
        head_ram.setProperty("class", "sectionHeading")
        cr_layout.addWidget(head_ram)

        ram_indicator = QHBoxLayout()
        ram_lbl = QLabel("Minecraft Maksimum RAM:")
        self.lbl_ram_num = QLabel("4 GB")
        self.lbl_ram_num.setStyleSheet("font-size: 18px; font-weight: 800; color: #38bdf8;")
        ram_indicator.addWidget(ram_lbl)
        ram_indicator.addStretch()
        ram_indicator.addWidget(self.lbl_ram_num)
        cr_layout.addLayout(ram_indicator)

        self.slider_ram = QSlider(Qt.Orientation.Horizontal)
        self.slider_ram.setMinimum(2)
        self.slider_ram.setMaximum(16)
        self.slider_ram.setValue(4)
        self.slider_ram.valueChanged.connect(self.on_ram_changed)
        cr_layout.addWidget(self.slider_ram)

        tip_ram = QLabel("💡 Mod ve shader kullanımı için en az 6 GB - 8 GB RAM önerilir.")
        tip_ram.setProperty("class", "mutedText")
        cr_layout.addWidget(tip_ram)

        # JVM Presets Card
        head_jvm = QLabel("🚀 PERFORMANS & JVM ARGÜMAN OPTİMİZASYONLARI")
        head_jvm.setProperty("class", "sectionHeading")
        cr_layout.addWidget(head_jvm)

        self.combo_jvm_presets = QComboBox()
        for preset_name in JVM_OPTIMIZATION_PRESETS.keys():
            self.combo_jvm_presets.addItem(preset_name)
        self.combo_jvm_presets.currentIndexChanged.connect(self.on_jvm_preset_changed)
        cr_layout.addWidget(self.combo_jvm_presets)

        lbl_jvm_tip = QLabel("✨ Aikar's Flags veya Shenandoah/ZGC seçerek FPS düşüşlerini (lag spike) önleyin.")
        lbl_jvm_tip.setProperty("class", "mutedText")
        cr_layout.addWidget(lbl_jvm_tip)

        layout.addWidget(card_ram)

        # Java card
        card_java = QFrame()
        card_java.setProperty("class", "glassCard")
        cj_layout = QVBoxLayout(card_java)
        cj_layout.setContentsMargins(22, 18, 22, 18)
        cj_layout.setSpacing(14)

        head_java = QLabel("☕ JAVA MOTORU & GÜNCELLEME")
        head_java.setProperty("class", "sectionHeading")
        cj_layout.addWidget(head_java)

        self.combo_java = QComboBox()
        self.refresh_java_combo()
        self.combo_java.currentIndexChanged.connect(self.on_java_changed)
        cj_layout.addWidget(self.combo_java)

        # Java Update / Download Buttons Row
        java_btn_row = QHBoxLayout()
        java_btn_row.setSpacing(10)

        btn_dl_java25 = QPushButton("⬇️ Resmi Java 25 İndir / Güncelle")
        btn_dl_java25.setProperty("class", "actionBtn")
        btn_dl_java25.setCursor(Qt.CursorShape.PointingHandCursor)
        btn_dl_java25.clicked.connect(self.download_adoptium_java25)
        java_btn_row.addWidget(btn_dl_java25)

        btn_dl_java21 = QPushButton("⬇️ Resmi Java 21 İndir")
        btn_dl_java21.setProperty("class", "outlineBtn")
        btn_dl_java21.setCursor(Qt.CursorShape.PointingHandCursor)
        btn_dl_java21.clicked.connect(lambda: self.download_mojang_java("java-runtime-delta", "Java 21"))
        java_btn_row.addWidget(btn_dl_java21)

        btn_dl_java17 = QPushButton("⬇️ Resmi Java 17 İndir")
        btn_dl_java17.setProperty("class", "outlineBtn")
        btn_dl_java17.setCursor(Qt.CursorShape.PointingHandCursor)
        btn_dl_java17.clicked.connect(lambda: self.download_mojang_java("java-runtime-gamma", "Java 17"))
        java_btn_row.addWidget(btn_dl_java17)

        btn_scan_java = QPushButton("🔄 Java Tara")
        btn_scan_java.setProperty("class", "outlineBtn")
        btn_scan_java.clicked.connect(self.refresh_java_combo)
        java_btn_row.addWidget(btn_scan_java)

        cj_layout.addLayout(java_btn_row)

        self.lbl_java_status = QLabel("💡 Sisteminizdeki ve launcher klasöründeki Java sürümleri otomatik yönetilir.")
        self.lbl_java_status.setProperty("class", "mutedText")
        cj_layout.addWidget(self.lbl_java_status)

        layout.addWidget(card_java)

        # JVM Args
        card_jvm = QFrame()
        card_jvm.setProperty("class", "glassCard")
        cm_layout = QVBoxLayout(card_jvm)
        cm_layout.setContentsMargins(22, 18, 22, 18)
        cm_layout.setSpacing(10)

        head_jvm = QLabel("⚡ GELİŞMİŞ JVM BAYRAKLARI")
        head_jvm.setProperty("class", "sectionHeading")
        cm_layout.addWidget(head_jvm)

        self.input_jvm = QLineEdit()
        self.input_jvm.textChanged.connect(lambda t: self.config.set("jvm_arguments", t))
        cm_layout.addWidget(self.input_jvm)

        layout.addWidget(card_jvm)
        layout.addStretch()
        return page

    # --- Page 5: Console ---
    def build_console_page(self):
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(12)

        top = QHBoxLayout()
        head = QLabel("📜 CANLI OYUN & İNDİRME KONSOLU")
        head.setProperty("class", "sectionHeading")
        top.addWidget(head)
        top.addStretch()

        btn_analyze = QPushButton("🔍 Çökme & Hata Analiz Et")
        btn_analyze.setStyleSheet("background: #e11d48; color: white; font-weight: bold; padding: 6px 12px; border-radius: 6px;")
        btn_analyze.clicked.connect(self.on_analyze_console)
        top.addWidget(btn_analyze)

        btn_clr = QPushButton("Konsolu Temizle")
        btn_clr.setProperty("class", "outlineBtn")
        btn_clr.clicked.connect(lambda: self.console.clear())
        top.addWidget(btn_clr)
        layout.addLayout(top)

        self.console = QTextEdit()
        self.console.setObjectName("consoleBox")
        self.console.setReadOnly(True)
        layout.addWidget(self.console, stretch=1)
        return page

    # --- Settings Binding ---
    def load_settings(self):
        self.refresh_accounts_combo(sync_config=True)
        self.input_username.clear()

        saved_preset = self.config.get("selected_preset", "fabric-1.21.11")
        idx = self.combo_presets.findData(saved_preset)
        if idx >= 0:
            self.combo_presets.setCurrentIndex(idx)
        else:
            self.combo_presets.setCurrentIndex(0)
        self.update_preset_details()

        saved_ram = self.config.get("ram_gb", 4)
        self.slider_ram.setValue(int(saved_ram))
        self.lbl_ram_num.setText(f"{saved_ram} GB")

        self.input_jvm.setText(self.config.get("jvm_arguments", ""))

        saved_java = self.config.get("custom_java", "")
        if saved_java:
            j_idx = self.combo_java.findData(saved_java)
            if j_idx >= 0:
                self.combo_java.setCurrentIndex(j_idx)

        # Load Skin & Cape Settings
        saved_skin = self.config.get("custom_skin", "")
        if saved_skin and os.path.exists(saved_skin):
            self.lbl_skin_filename.setText(f"Seçili: {Path(saved_skin).name}")
        else:
            self.lbl_skin_filename.setText("Henüz özel skin seçilmedi (Varsayılan)")

        saved_cape = self.config.get("custom_cape", "")
        if saved_cape and os.path.exists(saved_cape):
            self.lbl_cape_filename.setText(f"Seçili: {Path(saved_cape).name}")
        else:
            self.lbl_cape_filename.setText("Pelerin seçilmedi")

        saved_model = self.config.get("skin_model", "classic")
        if saved_model == "slim":
            self.rb_slim.setChecked(True)
        else:
            self.rb_classic.setChecked(True)

        self.update_skin_preview()
        self.update_cape_preview()

    def refresh_java_combo(self):
        curr_val = self.combo_java.currentData() if hasattr(self, 'combo_java') and self.combo_java else self.config.get("custom_java", "")
        self.combo_java.blockSignals(True)
        self.combo_java.clear()
        self.combo_java.addItem("Akıllı Otomatik Seç (Java 25 / 21 / 17 Otomatik)", "")
        jpaths = detect_java_paths()
        for jp in jpaths:
            self.combo_java.addItem(jp, jp)

        # Restore previous selection or config
        idx = self.combo_java.findData(curr_val)
        if idx >= 0:
            self.combo_java.setCurrentIndex(idx)
        else:
            self.combo_java.setCurrentIndex(0)
        self.combo_java.blockSignals(False)

    def download_adoptium_java25(self):
        self.lbl_java_status.setText("Resmi Eclipse Adoptium Temurin Java 25 taranıyor...")
        self.append_log("\n[Java 25] Eclipse Adoptium Temurin JDK 25 indiriliyor...")
        self.progress_bar.setValue(10)

        def _run_dl():
            import urllib.request
            import json
            import tarfile
            import zipfile
            import platform

            # Detect OS & architecture
            os_name = "linux"
            if sys.platform == "darwin":
                os_name = "mac"
            elif sys.platform == "win32":
                os_name = "windows"

            machine = platform.machine().lower()
            arch = "x64"
            if "arm" in machine or "aarch64" in machine:
                arch = "aarch64"

            self.append_log(f"[Java 25] Platform tespit edildi: {os_name} ({arch})")

            try:
                # Query Adoptium API
                api_url = "https://api.adoptium.net/v3/assets/latest/25/hotspot"
                req = urllib.request.Request(api_url, headers={"User-Agent": "DorukLauncher/2.5.0"})
                dl_link = None
                with urllib.request.urlopen(req, timeout=15) as resp:
                    data = json.loads(resp.read().decode())
                    for item in data:
                        b = item.get("binary", {})
                        if b.get("os") == os_name and b.get("architecture") == arch and b.get("image_type") == "jdk":
                            dl_link = b.get("package", {}).get("link")
                            break

                if not dl_link:
                    # Fallback URL
                    if os_name == "linux":
                        dl_link = "https://github.com/adoptium/temurin25-binaries/releases/download/jdk-25.0.4.1%2B1/OpenJDK25U-jdk_x64_linux_hotspot_25.0.4.1_1.tar.gz"
                    elif os_name == "windows":
                        dl_link = "https://github.com/adoptium/temurin25-binaries/releases/download/jdk-25.0.4.1%2B1/OpenJDK25U-jdk_x64_windows_hotspot_25.0.4.1_1.zip"
                    elif os_name == "mac":
                        dl_link = "https://github.com/adoptium/temurin25-binaries/releases/download/jdk-25.0.4.1%2B1/OpenJDK25U-jdk_x64_mac_hotspot_25.0.4.1_1.tar.gz"

                self.append_log(f"[Java 25] İndirme adresi: {dl_link}")
                self.lbl_java_status.setText("Java 25 arşiv paketi indiriliyor...")
                self.progress_bar.setValue(25)

                target_dir = DATA_DIR / "runtimes" / "java-25"
                if target_dir.exists():
                    shutil.rmtree(target_dir, ignore_errors=True)
                target_dir.mkdir(parents=True, exist_ok=True)

                temp_archive = DATA_DIR / "runtimes" / f"temurin-25.{'zip' if os_name == 'windows' else 'tar.gz'}"

                def reporthook(blocknum, blocksize, totalsize):
                    if totalsize > 0:
                        percent = min(85, int(25 + (blocknum * blocksize / totalsize) * 60))
                        self.progress_bar.setValue(percent)

                urllib.request.urlretrieve(dl_link, str(temp_archive), reporthook=reporthook)

                self.append_log("[Java 25] İndirme tamamlandı! Dosyalar çıkartılıyor...")
                self.lbl_java_status.setText("Java 25 paketi açılıyor...")
                self.progress_bar.setValue(90)

                # Extract archive
                extract_temp = DATA_DIR / "runtimes" / "temp_extract_25"
                if extract_temp.exists():
                    shutil.rmtree(extract_temp, ignore_errors=True)
                extract_temp.mkdir(parents=True, exist_ok=True)

                if str(temp_archive).endswith(".zip"):
                    with zipfile.ZipFile(temp_archive, 'r') as zf:
                        zf.extractall(extract_temp)
                else:
                    with tarfile.open(temp_archive, 'r:*') as tf:
                        tf.extractall(extract_temp)

                # Locate root extracted dir (e.g. jdk-25.0.4.1+1)
                subdirs = [p for p in extract_temp.iterdir() if p.is_dir()]
                if subdirs:
                    root_dir = subdirs[0]
                    # On macOS, check if Home is inside Contents
                    if (root_dir / "Contents" / "Home").exists():
                        root_dir = root_dir / "Contents" / "Home"
                    for item in root_dir.iterdir():
                        dest = target_dir / item.name
                        if item.is_dir():
                            shutil.copytree(item, dest, dirs_exist_ok=True)
                        else:
                            shutil.copy2(item, dest)
                shutil.rmtree(extract_temp, ignore_errors=True)
                if temp_archive.exists():
                    temp_archive.unlink()

                # Find java executable
                exe_name = "java.exe" if os_name == "windows" else "java"
                java_bin = target_dir / "bin" / exe_name
                if java_bin.exists():
                    try:
                        os.chmod(java_bin, 0o755)
                    except Exception:
                        pass
                    exe_path = str(java_bin)
                    self.append_log(f"[Java 25] ✓ Resmi Java 25 başarıyla kuruldu!\nKonum: {exe_path}")
                    self.lbl_java_status.setText("✓ Resmi Java 25 başarıyla kuruldu ve seçildi!")
                    self.progress_bar.setValue(100)
                    self.refresh_java_combo()
                    idx = self.combo_java.findData(exe_path)
                    if idx >= 0:
                        self.combo_java.setCurrentIndex(idx)
                        self.config.set("custom_java", exe_path)
                else:
                    self.append_log(f"[Java 25 Uyarı] Java 25 dosyaları çıkartıldı ancak bin/{exe_name} bulunamadı.")
                    self.lbl_java_status.setText("Java 25 kuruldu fakat çalıştırıcı tespit edilemedi.")
            except Exception as e:
                self.append_log(f"[Java 25 Hata] İndirme/Kurulum hatası: {e}")
                self.lbl_java_status.setText(f"Java 25 Hatası: {e}")

        threading.Thread(target=_run_dl, daemon=True).start()

    def download_mojang_java(self, runtime_name: str, display_name: str):
        self.lbl_java_status.setText(f"{display_name} indiriliyor / güncelleniyor, lütfen bekleyin...")
        self.append_log(f"\n[Java Güncelleme] Mojang Resmi {display_name} ({runtime_name}) indiriliyor...")
        self.progress_bar.setValue(10)

        def _run_dl():
            import minecraft_launcher_lib as mll
            from launcher_core import MINECRAFT_DIR

            def set_status(s):
                self.append_log(f"[Java Durum] {s}")
            def set_prog(p):
                self.progress_bar.setValue(p)

            cb = {
                "setStatus": set_status,
                "setProgress": set_prog,
                "setMax": lambda m: None
            }

            try:
                mll.runtime.install_jvm_runtime(runtime_name, str(MINECRAFT_DIR), callback=cb)
                exe_path = mll.runtime.get_executable_path(runtime_name, str(MINECRAFT_DIR))
                self.append_log(f"[Java Güncelleme] ✓ {display_name} başarıyla kuruldu ve güncellendi!\nKonum: {exe_path}")
                self.lbl_java_status.setText(f"✓ {display_name} başarıyla kuruldu!")
                self.progress_bar.setValue(100)
                # Refresh java combobox on main thread
                self.refresh_java_combo()
                # Automatically select newly downloaded runtime
                idx = self.combo_java.findData(exe_path)
                if idx >= 0:
                    self.combo_java.setCurrentIndex(idx)
                    self.config.set("custom_java", exe_path)
            except Exception as e:
                self.append_log(f"[Java Hata] {display_name} indirilemedi: {e}")
                self.lbl_java_status.setText(f"Hata: {e}")

        threading.Thread(target=_run_dl, daemon=True).start()

    def on_ram_changed(self, val):
        self.lbl_ram_num.setText(f"{val} GB")
        self.config.set("ram_gb", val)

    def on_java_changed(self):
        path = self.combo_java.currentData()
        self.config.set("custom_java", path)

    def on_preset_changed(self):
        preset_id = self.combo_presets.currentData()
        self.config.set("selected_preset", preset_id)
        self.update_preset_details()
        self.refresh_all_content_lists()

    def update_preset_details(self):
        preset_id = self.combo_presets.currentData()
        preset = next((p for p in VERSIONS_PRESETS if p["id"] == preset_id), None)
        if preset:
            if preset.get("loader") == "horizon":
                _root, _bin, _res, is_ready = find_horizon_installation(preset)
                h_state = "Kurulu ✓" if is_ready else "İlk Başlatmada Otomatik İndirilir"
                self.lbl_preset_info.setText(
                    f"Sürüm: Minecraft {preset['mc_version']}  |  Motor: HORIZON (Rust Native)  |  Durum: {h_state}"
                )
            else:
                java_summary = get_local_java_summary(preset["mc_version"])
                self.lbl_preset_info.setText(
                    f"Sürüm: Minecraft {preset['mc_version']}  |  Mod Motoru: {preset['loader'].upper()}  |  "
                    f"Java Uyumu: {java_summary}"
                )

    # --- Content Directories ---
    def get_current_mods_dir(self) -> Path:
        return get_preset_mods_dir(self.combo_presets.currentData())

    def get_current_rp_dir(self) -> Path:
        return get_preset_resourcepacks_dir(self.combo_presets.currentData())

    def get_current_sp_dir(self) -> Path:
        return get_preset_shaderpacks_dir(self.combo_presets.currentData())

    def refresh_all_content_lists(self):
        self.refresh_mods_list()
        self.refresh_rp_list()
        self.refresh_sp_list()

    def open_folder(self, folder: Path):
        folder.mkdir(parents=True, exist_ok=True)
        try:
            if sys.platform == "win32":
                os.startfile(str(folder))
            elif sys.platform == "darwin":
                subprocess.Popen(["open", str(folder)])
            else:
                subprocess.Popen(["xdg-open", str(folder)])
        except Exception as e:
            QMessageBox.warning(self, "Hata", f"Klasör açılamadı: {e}")

    # --- Mods Handling ---
    def refresh_mods_list(self):
        self.list_mods.clear()
        mods_dir = self.get_current_mods_dir()
        self.lbl_mods_path.setText(f"Hedef Klasör: {mods_dir}")

        if not mods_dir.exists():
            self.lbl_mod_stat.setText("0 mod")
            return

        entries = sorted(list(mods_dir.glob("*.jar")) + list(mods_dir.glob("*.jar.disabled")))
        active = 0
        for entry in entries:
            is_dis = entry.name.endswith(".disabled")
            item = QListWidgetItem()
            if is_dis:
                item.setText(f"⏸️ [Devre Dışı] {entry.name[:-9]}")
                item.setForeground(QColor("#64748b"))
            else:
                active += 1
                item.setText(f"⚡ {entry.name}")
                item.setForeground(QColor("#f8fafc"))
            item.setData(Qt.ItemDataRole.UserRole, str(entry))
            self.list_mods.addItem(item)
        self.lbl_mod_stat.setText(f"{active} aktif mod (Toplam {len(entries)})")

    def add_mod_file(self):
        files, _ = QFileDialog.getOpenFileNames(self, "Mod Dosyası Seç (.jar)", "", "Minecraft Modları (*.jar)")
        if files:
            self.handle_dropped_mods(files)

    def handle_dropped_mods(self, paths):
        dest_dir = self.get_current_mods_dir()
        self._copy_files(paths, dest_dir, (".jar",), "Mod")
        self.refresh_mods_list()

    def import_local_modpack(self):
        file_path, _ = QFileDialog.getOpenFileName(
            self, "Modpack Dosyası Seç (.mrpack veya .zip)", "",
            "Modpack Paketleri (*.mrpack *.zip)"
        )
        if not file_path:
            return

        inst_dir = self.get_current_mods_dir().parent
        try:
            self.lbl_status.setText("Modpack yükleniyor...")
            QApplication.processEvents()

            if file_path.endswith(".mrpack"):
                meta = install_modpack_mrpack(
                    mrpack_path=Path(file_path),
                    instance_dir=inst_dir,
                    status_cb=lambda s: self.lbl_status.setText(s),
                    prog_cb=lambda p: self.progress_bar.setValue(p)
                )
                pack_name = meta.get("name", "Modpack")
            else:
                # Standard ZIP modpack
                import zipfile
                with zipfile.ZipFile(file_path, "r") as z:
                    z.extractall(inst_dir)
                pack_name = Path(file_path).stem

            self.lbl_status.setText(f"✓ {pack_name} başarıyla içe aktarıldı!")
            self.progress_bar.setValue(100)
            self.refresh_all_content_lists()
            QMessageBox.information(
                self, "Modpack Başarılı",
                f"'{pack_name}' başarıyla seçili profilinize aktarıldı!"
            )
        except Exception as e:
            QMessageBox.critical(self, "Modpack Hatası", f"Modpack yüklenirken hata oluştu: {e}")

    def export_current_modpack(self):
        preset_id = self.combo_presets.currentData()
        preset = next((p for p in VERSIONS_PRESETS if p["id"] == preset_id), None)
        loader = preset["loader"] if preset else "fabric"
        mc_ver = preset["mc_version"] if preset else "1.21.11"
        inst_dir = self.get_current_mods_dir().parent

        default_name = f"DorukLauncher_Modpack_{loader}_{mc_ver}.zip"
        save_path, _ = QFileDialog.getSaveFileName(
            self, "Modpack Olarak Dışa Aktar",
            str(Path.home() / "Masaüstü" / default_name),
            "ZIP Modpack Paketi (*.zip)"
        )
        if not save_path:
            return

        try:
            self.lbl_status.setText("Modpack oluşturuluyor...")
            QApplication.processEvents()

            output_file = export_profile_as_modpack(
                instance_dir=inst_dir,
                output_zip_path=Path(save_path),
                pack_name=Path(save_path).stem,
                loader=loader,
                mc_version=mc_ver
            )

            self.lbl_status.setText("✓ Modpack başarıyla oluşturuldu!")
            QMessageBox.information(
                self, "Modpack Hazır",
                f"Modpack'iniz başarıyla oluşturuldu ve kaydedildi:\n\n{output_file}\n\n"
                f"Bu dosyayı arkadaşlarınızla paylaşabilir, DorukLauncher veya diğer launcherlar ile tek tıkla çalıştırabilirsiniz!"
            )
        except Exception as e:
            QMessageBox.critical(self, "Hata", f"Modpack dışa aktarılamadı: {e}")

    # --- Resource Packs Handling ---
    def refresh_rp_list(self):
        self.list_rp.clear()
        rp_dir = self.get_current_rp_dir()
        self.lbl_rp_path.setText(f"Hedef Klasör: {rp_dir}")

        if not rp_dir.exists():
            self.lbl_rp_stat.setText("0 paket")
            return

        entries = sorted(list(rp_dir.glob("*.zip")) + [p for p in rp_dir.iterdir() if p.is_dir()])
        for entry in entries:
            item = QListWidgetItem()
            item.setText(f"🎨 {entry.name}")
            item.setForeground(QColor("#f8fafc"))
            item.setData(Qt.ItemDataRole.UserRole, str(entry))
            self.list_rp.addItem(item)
        self.lbl_rp_stat.setText(f"{len(entries)} doku paketi")

    def add_rp_file(self):
        files, _ = QFileDialog.getOpenFileNames(self, "Resource Pack Seç (.zip)", "", "Doku Paketleri (*.zip)")
        if files:
            self.handle_dropped_rp(files)

    def handle_dropped_rp(self, paths):
        dest_dir = self.get_current_rp_dir()
        self._copy_files(paths, dest_dir, (".zip",), "Resource Pack")
        self.refresh_rp_list()

    # --- Shader Packs Handling ---
    def refresh_sp_list(self):
        self.list_sp.clear()
        sp_dir = self.get_current_sp_dir()
        self.lbl_sp_path.setText(f"Hedef Klasör: {sp_dir}")

        if not sp_dir.exists():
            self.lbl_sp_stat.setText("0 shader")
            return

        entries = sorted(list(sp_dir.glob("*.zip")) + [p for p in sp_dir.iterdir() if p.is_dir()])
        for entry in entries:
            item = QListWidgetItem()
            item.setText(f"✨ {entry.name}")
            item.setForeground(QColor("#f8fafc"))
            item.setData(Qt.ItemDataRole.UserRole, str(entry))
            self.list_sp.addItem(item)
        self.lbl_sp_stat.setText(f"{len(entries)} shader paketi")

    def add_sp_file(self):
        files, _ = QFileDialog.getOpenFileNames(self, "Shader Pack Seç (.zip)", "", "Shader Paketleri (*.zip)")
        if files:
            self.handle_dropped_sp(files)

    def handle_dropped_sp(self, paths):
        dest_dir = self.get_current_sp_dir()
        self._copy_files(paths, dest_dir, (".zip",), "Shader Pack")
        self.refresh_sp_list()

    def _copy_files(self, paths, dest_dir: Path, valid_exts, content_name):
        dest_dir.mkdir(parents=True, exist_ok=True)
        added = 0
        for p in paths:
            src = Path(p)
            if src.is_file() and any(src.name.endswith(ext) or src.name.endswith(f"{ext}.disabled") for ext in valid_exts):
                dest = dest_dir / src.name
                shutil.copy2(src, dest)
                added += 1
            elif src.is_dir():
                dest = dest_dir / src.name
                if dest.exists():
                    shutil.rmtree(dest)
                shutil.copytree(src, dest)
                added += 1

        if added > 0:
            self.append_log(f"[{content_name}] {added} adet dosya başarıyla eklendi.")

    def toggle_item(self, list_widget: QListWidget, refresh_cb):
        current_item = list_widget.currentItem()
        if not current_item:
            return
        file_path = Path(current_item.data(Qt.ItemDataRole.UserRole))
        if not file_path.exists():
            refresh_cb()
            return

        if file_path.name.endswith(".disabled"):
            new_path = file_path.with_name(file_path.name[:-9])
        else:
            new_path = file_path.with_name(f"{file_path.name}.disabled")

        file_path.rename(new_path)
        refresh_cb()

    def delete_item(self, list_widget: QListWidget, name_prefix: str, refresh_cb):
        current_item = list_widget.currentItem()
        if not current_item:
            return
        file_path = Path(current_item.data(Qt.ItemDataRole.UserRole))
        reply = QMessageBox.question(
            self, f"{name_prefix} Sil",
            f"'{file_path.name}' öğesini silmek istediğinizden emin misiniz?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
        )
        if reply == QMessageBox.StandardButton.Yes:
            try:
                if file_path.is_file():
                    file_path.unlink()
                elif file_path.is_dir():
                    shutil.rmtree(file_path)
                refresh_cb()
            except Exception as e:
                QMessageBox.warning(self, "Hata", f"Silinemedi: {e}")

    # --- Launching ---
    def append_log(self, text):
        if hasattr(self, 'console') and self.console:
            self.console.append(text)
            cursor = self.console.textCursor()
            cursor.movePosition(cursor.MoveOperation.End)
            self.console.setTextCursor(cursor)
        else:
            print(f"[Log] {text}")

    def on_launch_clicked(self):
        # 1. If user typed a new username in the quick input, add & activate it directly
        typed_name = self.input_username.text().strip()
        if typed_name:
            ok, msg, acc, _created = AccountManager.add_offline_account(typed_name)
            if not ok:
                QMessageBox.warning(self, "Geçersiz Kullanıcı Adı", msg)
                self.input_username.setFocus()
                return
            username = acc["username"]
            self.input_username.clear()
            self.refresh_accounts_combo(sync_config=True)
        else:
            # 2. Pick selected account from dropdown or active account
            username = self.combo_accounts.currentData()
            if not username:
                username = AccountManager.get_active_username()

        if not username:
            QMessageBox.warning(
                self, "Oyuncu Gerekli",
                "Lütfen önce bir oyuncu seçin veya kullanıcı adınızı yazıp ekleyin!"
            )
            self.input_username.setFocus()
            return

        # Ensure active account and config are synchronized
        username = AccountManager.set_active_account(username)
        self.config.set("username", username)
        self.refresh_accounts_combo(sync_config=False)
        active_acc = AccountManager.get_active_account() or {}
        acc_type_str = "Microsoft Online" if active_acc.get("type") == "microsoft" else "Çevrimdışı / Offline"

        preset_id = self.combo_presets.currentData()
        preset = next((p for p in VERSIONS_PRESETS if p["id"] == preset_id), None)
        if not preset:
            return

        self.btn_launch.setEnabled(False)
        self.btn_launch.setText("BAŞLATILIYOR...")
        self.progress_bar.setValue(5)
        self.lbl_status.setText(f"{preset['name']} hazırlanıyor...")

        self.nav_console.setChecked(True)
        self.stack.setCurrentIndex(5)

        self.append_log(f"\n=======================================================")
        self.append_log(f"   DORUK LAUNCHER BAŞLATILIYOR")
        self.append_log(f"   Seçili Sürüm : {preset['name']} ({preset['mc_version']})")
        self.append_log(f"   Kullanıcı Adı : {username} ({acc_type_str})")
        self.append_log(f"=======================================================\n")

        DiscordRPCManager.update_playing(preset["name"], username)

        self.worker = WorkerThread(
            preset=preset,
            username=username,
            ram_gb=self.config.get("ram_gb", 4),
            jvm_args=self.config.get("jvm_arguments", ""),
            custom_java=self.config.get("custom_java", "")
        )
        self.worker.progress_signal.connect(self.progress_bar.setValue)
        self.worker.status_signal.connect(self.lbl_status.setText)
        self.worker.log_signal.connect(self.append_log)
        self.worker.error_signal.connect(lambda err: QMessageBox.critical(self, "Hata", err))
        self.worker.finished_signal.connect(self.on_launch_finished)
        self.worker.start()

    def on_launch_finished(self):
        self.btn_launch.setEnabled(True)
        self.btn_launch.setText("HEMEN OYNA")
        self.lbl_status.setText("Hazır")
        self.progress_bar.setValue(0)
        DiscordRPCManager.update_idle()

    # --- Advanced Features: Accounts ---
    def _update_active_player_ui(self, active_acc):
        if active_acc and active_acc.get("username"):
            uname = active_acc["username"]
            is_ms = active_acc.get("type") == "microsoft"
            kind = "Microsoft Online Hesap" if is_ms else "Çevrimdışı Hesap"
            self.lbl_active_player.setStyleSheet("color: #34d399; font-size: 12px; font-weight: 700;")
            self.lbl_active_player.setText(f"✅ Aktif Oyuncu: {uname}  •  {kind}")
            self.btn_del_acc.setEnabled(True)
            self.btn_edit_acc.setEnabled(not is_ms)
        else:
            self.lbl_active_player.setStyleSheet("color: #fbbf24; font-size: 12px; font-weight: 700;")
            self.lbl_active_player.setText("⚠️ Henüz oyuncu eklenmedi — aşağıya kullanıcı adını yazıp 'Ekle' veya 'HEMEN OYNA'ya tıkla.")
            self.btn_del_acc.setEnabled(False)
            self.btn_edit_acc.setEnabled(False)

    def refresh_accounts_combo(self, sync_config: bool = True):
        self.combo_accounts.blockSignals(True)
        self.combo_accounts.clear()
        data = AccountManager.load_accounts()
        accounts = data.get("accounts", [])
        active = data.get("active", "")
        active_acc = None

        if not accounts:
            self.combo_accounts.addItem("⚠️ Kayıtlı oyuncu yok (aşağıdan ekleyin)", None)
            self.combo_accounts.setCurrentIndex(0)
        else:
            select_idx = 0
            for i, acc in enumerate(accounts):
                icon = "🟢 MS: " if acc.get("type") == "microsoft" else "👤 "
                uname = acc.get("username", "")
                disp = f"{icon}{uname}"
                self.combo_accounts.addItem(disp, uname)
                if uname == active:
                    select_idx = i
                    active_acc = acc
            if active_acc is None:
                active_acc = accounts[select_idx]
                active = active_acc.get("username", "")
            self.combo_accounts.setCurrentIndex(select_idx)

        self.combo_accounts.blockSignals(False)
        self._update_active_player_ui(active_acc)

        if sync_config:
            current_cfg_user = self.config.get("username", "")
            if current_cfg_user != active:
                self.config.set("username", active)

    def on_account_changed(self, idx):
        uname = self.combo_accounts.currentData()
        if uname:
            active = AccountManager.set_active_account(uname)
            self.config.set("username", active)
            self._update_active_player_ui(AccountManager.get_active_account())

    def on_add_offline_account(self):
        uname = self.input_username.text().strip()
        if not uname:
            QMessageBox.warning(self, "Uyarı", "Lütfen bir kullanıcı adı girin.")
            self.input_username.setFocus()
            return
        ok, msg, acc, created_new = AccountManager.add_offline_account(uname)
        if not ok:
            QMessageBox.warning(self, "Geçersiz Kullanıcı Adı", msg)
            return
        self.input_username.clear()
        self.refresh_accounts_combo(sync_config=True)
        title = "Oyuncu Eklendi" if created_new else "Oyuncu Seçildi"
        QMessageBox.information(self, title, msg)

    def on_rename_selected_account(self):
        uname = self.combo_accounts.currentData()
        if not uname:
            return
        acc = AccountManager.get_account(uname)
        if acc and acc.get("type") == "microsoft":
            QMessageBox.information(self, "Bilgi", "Microsoft hesaplarının kullanıcı adı buradan değiştirilemez.")
            return
        new_name, ok_dlg = QInputDialog.getText(
            self, "Oyuncu Adını Düzenle",
            f"'{uname}' için yeni kullanıcı adı:",
            text=uname
        )
        if not ok_dlg:
            return
        ok, msg, _updated = AccountManager.rename_offline_account(uname, new_name)
        if not ok:
            QMessageBox.warning(self, "Uyarı", msg)
            return
        self.refresh_accounts_combo(sync_config=True)

    def on_remove_selected_account(self):
        uname = self.combo_accounts.currentData()
        if not uname:
            return
        res = QMessageBox.question(
            self, "Hesap Sil",
            f"'{uname}' hesabını listeden kaldırmak istiyor musunuz?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
        )
        if res == QMessageBox.StandardButton.Yes:
            AccountManager.remove_account(uname)
            self.refresh_accounts_combo(sync_config=True)

    def on_open_account_manager(self):
        dlg = AccountManagerDialog(
            self,
            on_changed_cb=lambda: self.refresh_accounts_combo(sync_config=True),
            on_ms_login_cb=self.on_microsoft_login_clicked
        )
        dlg.exec()
        self.refresh_accounts_combo(sync_config=True)

    def on_microsoft_login_clicked(self):
        dlg = QDialog(self)
        dlg.setWindowTitle("Microsoft Hesabı ile Giriş Yap")
        dlg.setMinimumWidth(460)
        dlg.setStyleSheet(PREMIUM_STYLE)
        d_layout = QVBoxLayout(dlg)
        d_layout.setSpacing(14)

        lbl_info = QLabel("Microsoft Girişi Başlatılıyor...")
        lbl_info.setStyleSheet("font-size: 14px; font-weight: bold; color: #38bdf8;")
        d_layout.addWidget(lbl_info)

        lbl_code = QLabel()
        lbl_code.setStyleSheet("font-size: 22px; font-weight: 900; color: #10b981; background: #0f172a; padding: 12px; border-radius: 8px;")
        lbl_code.setAlignment(Qt.AlignmentFlag.AlignCenter)
        lbl_code.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        d_layout.addWidget(lbl_code)

        lbl_inst = QLabel()
        lbl_inst.setWordWrap(True)
        lbl_inst.setStyleSheet("color: #cbd5e1; font-size: 13px; line-height: 1.4;")
        d_layout.addWidget(lbl_inst)

        btn_copy = QPushButton("📋 Kodu Kopyala ve Tarayıcıyı Aç")
        btn_copy.setStyleSheet("background: #0078d4; color: white; font-weight: bold; padding: 10px; border-radius: 6px;")
        d_layout.addWidget(btn_copy)

        lbl_status = QLabel("Oturum açmanız bekleniyor...")
        lbl_status.setStyleSheet("color: #94a3b8; font-style: italic;")
        d_layout.addWidget(lbl_status)

        try:
            code_data = AccountManager.start_microsoft_device_code(lambda _s: None)
            user_code = code_data["user_code"]
            verify_url = code_data["verification_uri"]
            lbl_info.setText("Microsoft Cihaz Kodu Hazır")
            lbl_code.setText(user_code)
            lbl_inst.setText(f"1. Tarayıcınızda <b>{verify_url}</b> sayfasını açın.<br>2. Yukarıdaki kodu yapıştırın ve Microsoft hesabınızla oturum açın.")

            def _open_url():
                import webbrowser
                QApplication.clipboard().setText(user_code)
                webbrowser.open(verify_url)

            btn_copy.clicked.connect(_open_url)

            auth_worker = MicrosoftAuthWorker(
                code_data["device_code"],
                code_data.get("interval", 5),
                code_data.get("expires_in", 900),
                parent=dlg
            )

            def _on_status(msg):
                lbl_status.setText(msg)

            def _on_done(success, res):
                if success:
                    uname = res.get("username", "") if isinstance(res, dict) else ""
                    self.refresh_accounts_combo(sync_config=True)
                    QMessageBox.information(dlg, "Başarılı", f"Microsoft Hesabı Doğrulandı! Hoş geldin, {uname}!")
                    dlg.accept()
                else:
                    QMessageBox.warning(dlg, "Hata", f"Giriş Başarısız: {res}")
                    dlg.reject()

            auth_worker.status_signal.connect(_on_status)
            auth_worker.done_signal.connect(_on_done)
            dlg.finished.connect(lambda _code: auth_worker.cancel())
            auth_worker.start()

            dlg.exec()
            auth_worker.cancel()
            auth_worker.wait(1500)
        except Exception as e:
            QMessageBox.critical(self, "Hata", f"Cihaz kodu başlatılamadı: {e}")

    # --- Advanced Features: JVM Presets ---
    def on_jvm_preset_changed(self, idx):
        preset_name = self.combo_jvm_presets.currentText()
        flags = JVM_OPTIMIZATION_PRESETS.get(preset_name, "")
        self.input_jvm.setText(flags)
        self.config.set("jvm_arguments", flags)

    # --- Advanced Features: Crash Analyzer ---
    def on_analyze_console(self):
        log_text = self.console.toPlainText()
        if not log_text.strip():
            QMessageBox.information(self, "Bilgi", "Konsolda analiz edilecek log bulunamadı.")
            return
        analysis = CrashAnalyzer.analyze_log(log_text)
        QMessageBox.information(self, "🔍 Akıllı Hata & Çökme Analizi", analysis)

    # --- Advanced Features: Page 7 - Servers & Ping ---
    def build_servers_page(self):
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(16)

        head = QLabel("🌐 MINECRAFT SUNUCULARI & ANLIK DURUM / PING")
        head.setProperty("class", "sectionHeading")
        layout.addWidget(head)

        # Server input row
        row = QHBoxLayout()
        self.input_srv_host = QLineEdit()
        self.input_srv_host.setPlaceholderText("Sunucu adresi (Örn: play.hypixel.net veya localhost)")
        row.addWidget(self.input_srv_host, stretch=1)

        btn_ping = QPushButton("⚡ Durumu Kontrol Et")
        btn_ping.setProperty("class", "outlineBtn")
        row.addWidget(btn_ping)
        layout.addLayout(row)

        self.lbl_srv_result = QLabel("Bir sunucu adresi yazıp 'Durumu Kontrol Et' butonuna tıklayın.")
        self.lbl_srv_result.setStyleSheet("background: #0f172a; padding: 18px; border-radius: 10px; color: #bae6fd; font-size: 14px; line-height: 1.6;")
        self.lbl_srv_result.setWordWrap(True)
        layout.addWidget(self.lbl_srv_result)

        def _do_ping():
            host = self.input_srv_host.text().strip()
            if not host:
                return
            self.lbl_srv_result.setText(f"Bağlanılıyor: {host}...")
            def _th():
                res = ping_minecraft_server(host)
                if res.get("online"):
                    txt = (
                        f"✅ <b>{host}</b> Çevrimiçi!<br>"
                        f"📡 <b>Gecikme (Ping):</b> {res['latency_ms']} ms<br>"
                        f"👥 <b>Oyuncular:</b> {res['players_online']} / {res['players_max']}<br>"
                        f"⚙️ <b>Sürüm:</b> {res['version']}<br>"
                        f"📜 <b>MOTD:</b> {res.get('motd', '')}"
                    )
                else:
                    txt = f"❌ <b>{host}</b> Çevrimdışı veya ulaşılamıyor.<br>Hata: {res.get('error')}"
                self.lbl_srv_result.setText(txt)
            threading.Thread(target=_th, daemon=True).start()

        btn_ping.clicked.connect(_do_ping)

        # Popular Servers Quick Buttons
        pop_head = QLabel("Popüler Sunucular:")
        pop_head.setStyleSheet("font-weight: bold; color: #94a3b8; margin-top: 10px;")
        layout.addWidget(pop_head)

        pop_row = QHBoxLayout()
        for srv in ["mc.hypixel.net", "eu.shotbow.net", "donutfmp.net"]:
            b = QPushButton(srv)
            b.setProperty("class", "outlineBtn")
            b.clicked.connect(lambda _, s=srv: (self.input_srv_host.setText(s), _do_ping()))
            pop_row.addWidget(b)
        layout.addLayout(pop_row)

        layout.addStretch()
        return page

    # --- Advanced Features: Page 8 - Tools & Horizon ---
    def build_tools_page(self):
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(16)

        head = QLabel("🛠️ ARAÇLAR, YEDEKLER & HORIZON SUNUCU YÖNETİCİSİ")
        head.setProperty("class", "sectionHeading")
        layout.addWidget(head)

        # Horizon Local Server Card
        c_srv = QFrame()
        c_srv.setProperty("class", "glassCard")
        cs_layout = QVBoxLayout(c_srv)
        cs_layout.setContentsMargins(18, 14, 18, 14)
        cs_layout.setSpacing(10)
        
        lbl_hs = QLabel("⚡ HORIZON RUST YEREL SUNUCU (LOCAL SERVER)")
        lbl_hs.setProperty("class", "sectionHeading")
        cs_layout.addWidget(lbl_hs)

        lbl_hs_desc = QLabel("Arkadaşlarınızla oynamak için ultra performanslı native Horizon sunucusunu tek tıkla arka planda başlatın.")
        lbl_hs_desc.setProperty("class", "mutedText")
        cs_layout.addWidget(lbl_hs_desc)

        btn_start_hserver = QPushButton("▶️ Horizon Sunucusunu Başlat (Port: 25565)")
        btn_start_hserver.setStyleSheet("background: #10b981; color: white; font-weight: bold; padding: 10px; border-radius: 6px;")
        
        def _start_hs():
            ok, msg = HorizonManager.start_local_server()
            if ok:
                QMessageBox.information(self, "Horizon Sunucu", msg)
            else:
                QMessageBox.warning(self, "Hata", msg)

        btn_start_hserver.clicked.connect(_start_hs)
        cs_layout.addWidget(btn_start_hserver)
        layout.addWidget(c_srv)

        # World Backup & Screenshot Manager Card
        c_tools = QFrame()
        c_tools.setProperty("class", "glassCard")
        ct_layout = QVBoxLayout(c_tools)
        ct_layout.setContentsMargins(18, 14, 18, 14)
        ct_layout.setSpacing(10)

        lbl_w = QLabel("💾 DÜNYA YEDEKLEME (.ZIP) & EKRAN GÖRÜNTÜLERİ")
        lbl_w.setProperty("class", "sectionHeading")
        ct_layout.addWidget(lbl_w)

        row_w = QHBoxLayout()
        btn_backup = QPushButton("📦 Dünyayı Yedekle (.zip)")
        btn_backup.setProperty("class", "outlineBtn")
        
        def _backup_world():
            preset_id = self.combo_presets.currentData()
            preset = next((p for p in VERSIONS_PRESETS if p["id"] == preset_id), None)
            if not preset:
                return
            inst_dir = DATA_DIR / "instances" / preset["instance_name"]
            saves_dir = inst_dir / "saves"
            if not saves_dir.exists() or not list(saves_dir.iterdir()):
                QMessageBox.information(self, "Bilgi", "Bu sürümde henüz oluşturulmuş bir dünya (save) yok.")
                return
            worlds = [d.name for d in saves_dir.iterdir() if d.is_dir()]
            wname, ok = QInputDialog.getItem(self, "Dünya Seç", "Yedeklenecek Dünyayı Seçin:", worlds, 0, False)
            if ok and wname:
                out_dir = Path.home() / "Masaüstü"
                if not out_dir.exists():
                    out_dir = Path.home()
                zip_path = WorldAndMediaManager.backup_world(saves_dir / wname, out_dir)
                QMessageBox.information(self, "Başarılı", f"Dünya yedeklendi! {zip_path}")

        btn_backup.clicked.connect(_backup_world)
        row_w.addWidget(btn_backup)

        btn_open_shots = QPushButton("📸 Ekran Görüntülerini Aç")
        btn_open_shots.setProperty("class", "outlineBtn")
        def _open_screenshots():
            preset_id = self.combo_presets.currentData()
            preset = next((p for p in VERSIONS_PRESETS if p["id"] == preset_id), None)
            if not preset:
                return
            inst_dir = DATA_DIR / "instances" / preset["instance_name"]
            shots_dir = inst_dir / "screenshots"
            shots_dir.mkdir(parents=True, exist_ok=True)
            import webbrowser
            webbrowser.open(shots_dir.as_uri())

        btn_open_shots.clicked.connect(_open_screenshots)
        row_w.addWidget(btn_open_shots)

        ct_layout.addLayout(row_w)
        layout.addWidget(c_tools)

        layout.addStretch()
        return page

def main():
    app = QApplication(sys.argv)
    window = DorukLauncherApp()
    window.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
